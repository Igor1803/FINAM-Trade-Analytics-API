from fastapi import FastAPI, HTTPException, BackgroundTasks, Response, Query
from fastapi.responses import StreamingResponse
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from typing import List, Optional
import asyncio
import logging
from io import BytesIO

from app.config import settings
from app.models import (
    AnalyticsRequest, AnalyticsReport, ReportFormat, 
    ErrorResponse, Trade, Order, Transaction
)
from app.finam_client import FinamAPIClient
from app.analytics import AnalyticsService
from app.report_generator import ReportGenerator
from app.cache import cache, cache_key_for_request, cached_api_call

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    # Startup
    logger.info(f"Starting {settings.app_title} v{settings.app_version}")
    
    # Start background task for cache cleanup
    cleanup_task = asyncio.create_task(periodic_cache_cleanup())
    
    yield
    
    # Shutdown
    cleanup_task.cancel()
    try:
        await cleanup_task
    except asyncio.CancelledError:
        pass
    logger.info("Application shutdown complete")


# Create FastAPI app
app = FastAPI(
    title=settings.app_title,
    version=settings.app_version,
    description="Аналитический сервис для работы с Trade API FINAM",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)


async def periodic_cache_cleanup():
    """Periodically clean up expired cache entries"""
    while True:
        try:
            await cache.cleanup_expired()
            await asyncio.sleep(300)  # Clean up every 5 minutes
        except Exception as e:
            logger.error(f"Cache cleanup error: {e}")
            await asyncio.sleep(60)


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler"""
    logger.error(f"Unhandled exception: {exc}")
    return {"error": "Internal Server Error", "message": str(exc), "timestamp": datetime.now()}


@app.get("/", summary="Health Check")
async def root():
    """Health check endpoint"""
    return {
        "service": settings.app_title,
        "version": settings.app_version,
        "status": "healthy",
        "timestamp": datetime.now()
    }


@app.get("/health", summary="Detailed Health Check")
async def health_check():
    """Detailed health check with system status"""
    try:
        # Test FINAM API connection
        async with FinamAPIClient() as client:
            await client._get_jwt_token()
        
        api_status = "healthy"
    except Exception as e:
        api_status = f"error: {str(e)}"
    
    return {
        "service": settings.app_title,
        "version": settings.app_version,
        "status": "healthy" if api_status == "healthy" else "degraded",
        "finam_api": api_status,
        "cache_entries": len(cache._cache),
        "timestamp": datetime.now()
    }


@app.get("/analytics/trades", response_model=List[Trade], summary="Get Trades")
async def get_trades(
    start_date: datetime = Query(..., description="Start date (ISO format)"),
    end_date: datetime = Query(..., description="End date (ISO format)"),
    symbols: Optional[str] = Query(None, description="Comma-separated list of symbols")
):
    """Get trades for specified period and symbols"""
    try:
        symbols_list = symbols.split(",") if symbols else None
        
        cache_key = cache_key_for_request(
            "trades", start_date=start_date, end_date=end_date, symbols=symbols_list
        )
        
        async def fetch_trades():
            async with FinamAPIClient() as client:
                return await client.get_trades(start_date, end_date, symbols_list)
        
        trades = await cached_api_call(cache_key, fetch_trades)
        return trades
        
    except Exception as e:
        logger.error(f"Error fetching trades: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/analytics/orders", response_model=List[Order], summary="Get Orders")
async def get_orders(
    start_date: datetime = Query(..., description="Start date (ISO format)"),
    end_date: datetime = Query(..., description="End date (ISO format)"),
    symbols: Optional[str] = Query(None, description="Comma-separated list of symbols")
):
    """Get orders for specified period and symbols"""
    try:
        symbols_list = symbols.split(",") if symbols else None
        
        cache_key = cache_key_for_request(
            "orders", start_date=start_date, end_date=end_date, symbols=symbols_list
        )
        
        async def fetch_orders():
            async with FinamAPIClient() as client:
                return await client.get_orders(start_date, end_date, symbols_list)
        
        orders = await cached_api_call(cache_key, fetch_orders)
        return orders
        
    except Exception as e:
        logger.error(f"Error fetching orders: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/analytics/transactions", response_model=List[Transaction], summary="Get Transactions")
async def get_transactions(
    start_date: datetime = Query(..., description="Start date (ISO format)"),
    end_date: datetime = Query(..., description="End date (ISO format)")
):
    """Get transactions for specified period"""
    try:
        cache_key = cache_key_for_request(
            "transactions", start_date=start_date, end_date=end_date
        )
        
        async def fetch_transactions():
            async with FinamAPIClient() as client:
                return await client.get_transactions(start_date, end_date)
        
        transactions = await cached_api_call(cache_key, fetch_transactions)
        return transactions
        
    except Exception as e:
        logger.error(f"Error fetching transactions: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/analytics/report", response_model=AnalyticsReport, summary="Generate Analytics Report")
async def generate_analytics_report(request: AnalyticsRequest):
    """Generate comprehensive analytics report"""
    try:
        # Validate date range
        if request.end_date <= request.start_date:
            raise HTTPException(status_code=400, detail="End date must be after start date")
        
        # Check if date range is too large (more than 1 year)
        if (request.end_date - request.start_date).days > 365:
            raise HTTPException(status_code=400, detail="Date range cannot exceed 1 year")
        
        async with FinamAPIClient() as client:
            # Fetch all data concurrently
            trades_task = client.get_trades(request.start_date, request.end_date, request.symbols)
            orders_task = client.get_orders(request.start_date, request.end_date, request.symbols)
            transactions_task = client.get_transactions(request.start_date, request.end_date)
            
            trades, orders, transactions = await asyncio.gather(
                trades_task, orders_task, transactions_task
            )
            
            # Generate analytics report
            report = AnalyticsService.generate_analytics_report(
                trades=trades,
                orders=orders,
                transactions=transactions,
                start_date=request.start_date,
                end_date=request.end_date,
                account_id=settings.finam_account_id
            )
            
            return report
            
    except Exception as e:
        logger.error(f"Error generating analytics report: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/analytics/report/download", summary="Download Analytics Report")
async def download_analytics_report(
    request: AnalyticsRequest,
    format: ReportFormat = Query(ReportFormat.JSON, description="Report format"),
    background_tasks: BackgroundTasks = None
):
    """Download analytics report in specified format"""
    try:
        # Generate analytics report
        async with FinamAPIClient() as client:
            trades_task = client.get_trades(request.start_date, request.end_date, request.symbols)
            orders_task = client.get_orders(request.start_date, request.end_date, request.symbols)
            transactions_task = client.get_transactions(request.start_date, request.end_date)
            
            trades, orders, transactions = await asyncio.gather(
                trades_task, orders_task, transactions_task
            )
            
            report = AnalyticsService.generate_analytics_report(
                trades=trades,
                orders=orders,
                transactions=transactions,
                start_date=request.start_date,
                end_date=request.end_date,
                account_id=settings.finam_account_id
            )
        
        # Generate report in requested format
        report_bytes = ReportGenerator.generate_report(report, format)
        
        # Prepare response
        content_type = ReportGenerator.get_content_type(format)
        file_extension = ReportGenerator.get_file_extension(format)
        filename = f"finam_analytics_{request.start_date.strftime('%Y%m%d')}_{request.end_date.strftime('%Y%m%d')}{file_extension}"
        
        return StreamingResponse(
            BytesIO(report_bytes),
            media_type=content_type,
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
        
    except Exception as e:
        logger.error(f"Error downloading report: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/analytics/activity", summary="Get Trading Activity Analysis")
async def get_trading_activity(
    start_date: datetime = Query(..., description="Start date (ISO format)"),
    end_date: datetime = Query(..., description="End date (ISO format)"),
    symbols: Optional[str] = Query(None, description="Comma-separated list of symbols")
):
    """Get trading activity analysis for specified period"""
    try:
        symbols_list = symbols.split(",") if symbols else None
        
        async with FinamAPIClient() as client:
            trades = await client.get_trades(start_date, end_date, symbols_list)
        
        # Analyze activity periods
        activity_periods = AnalyticsService.get_activity_periods(trades)
        
        # Analyze symbol performance
        symbol_performance = AnalyticsService.get_symbol_performance(trades)
        
        return {
            "period": {
                "start": start_date,
                "end": end_date
            },
            "activity_periods": activity_periods,
            "symbol_performance": symbol_performance,
            "total_trades": len(trades)
        }
        
    except Exception as e:
        logger.error(f"Error analyzing trading activity: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/cache", summary="Clear Cache")
async def clear_cache():
    """Clear all cached data"""
    try:
        await cache.clear()
        return {"message": "Cache cleared successfully"}
    except Exception as e:
        logger.error(f"Error clearing cache: {e}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug
    )