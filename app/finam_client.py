import httpx
import asyncio
from datetime import datetime, timedelta, timezone
from typing import List, Optional, Dict, Any
import json
import time
from app.config import settings
from app.models import Trade, Order, Transaction, OrderStatus, OrderSide
import logging

logger = logging.getLogger(__name__)


class FinamAPIClient:
    def __init__(self):
        self.base_url = settings.finam_api_base_url
        self.secret_key = settings.finam_secret_key
        self.account_id = settings.finam_account_id
        self.jwt_token: Optional[str] = None
        self.jwt_expires_at: Optional[datetime] = None
        self.client = httpx.AsyncClient(timeout=30.0)
        self._rate_limiter = asyncio.Semaphore(settings.max_requests_per_minute)
        self._last_request_time = 0
        
    async def __aenter__(self):
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.client.aclose()
    
    def _is_maintenance_window(self) -> bool:
        """Check if current time is within FINAM maintenance window (05:00-06:15 MSK)"""
        now = datetime.now(timezone.utc)
        # Convert to Moscow time (UTC+3)
        moscow_time = now + timedelta(hours=3)
        
        start_time = moscow_time.replace(
            hour=settings.maintenance_start_hour, 
            minute=0, 
            second=0, 
            microsecond=0
        )
        end_time = moscow_time.replace(
            hour=settings.maintenance_end_hour, 
            minute=settings.maintenance_end_minute, 
            second=0, 
            microsecond=0
        )
        
        return start_time <= moscow_time <= end_time
    
    async def _rate_limit(self):
        """Simple rate limiting to respect API limits"""
        async with self._rate_limiter:
            current_time = time.time()
            time_since_last = current_time - self._last_request_time
            min_interval = 60 / settings.max_requests_per_minute
            
            if time_since_last < min_interval:
                await asyncio.sleep(min_interval - time_since_last)
            
            self._last_request_time = time.time()
    
    async def _get_jwt_token(self) -> str:
        """Get or refresh JWT token"""
        if (self.jwt_token and self.jwt_expires_at and 
            datetime.now() < self.jwt_expires_at - timedelta(seconds=settings.jwt_refresh_threshold_seconds)):
            return self.jwt_token
        
        await self._rate_limit()
        
        response = await self.client.post(
            f"{self.base_url}/v1/auth/token",
            json={"secret_key": self.secret_key}
        )
        
        if response.status_code == 200:
            data = response.json()
            self.jwt_token = data["access_token"]
            # JWT typically expires in 15 minutes
            self.jwt_expires_at = datetime.now() + timedelta(minutes=15)
            logger.info("JWT token refreshed successfully")
            return self.jwt_token
        else:
            raise Exception(f"Failed to get JWT token: {response.status_code} - {response.text}")
    
    async def _make_request(self, method: str, endpoint: str, **kwargs) -> Dict[Any, Any]:
        """Make authenticated request with retry logic"""
        if self._is_maintenance_window():
            raise Exception("FINAM API is in maintenance window (05:00-06:15 MSK)")
        
        await self._rate_limit()
        
        token = await self._get_jwt_token()
        headers = kwargs.get("headers", {})
        headers["Authorization"] = f"Bearer {token}"
        kwargs["headers"] = headers
        
        max_retries = 3
        for attempt in range(max_retries):
            try:
                response = await self.client.request(method, f"{self.base_url}{endpoint}", **kwargs)
                
                if response.status_code == 401:
                    # Token expired, refresh and retry
                    logger.warning("JWT token expired, refreshing...")
                    self.jwt_token = None
                    token = await self._get_jwt_token()
                    headers["Authorization"] = f"Bearer {token}"
                    response = await self.client.request(method, f"{self.base_url}{endpoint}", **kwargs)
                
                if response.status_code == 429:
                    # Rate limited, wait and retry
                    wait_time = 2 ** attempt
                    logger.warning(f"Rate limited, waiting {wait_time} seconds...")
                    await asyncio.sleep(wait_time)
                    continue
                
                if response.status_code == 503:
                    # Service unavailable, wait and retry
                    wait_time = 5 * (attempt + 1)
                    logger.warning(f"Service unavailable, waiting {wait_time} seconds...")
                    await asyncio.sleep(wait_time)
                    continue
                
                response.raise_for_status()
                return response.json()
                
            except httpx.HTTPStatusError as e:
                if attempt == max_retries - 1:
                    raise Exception(f"API request failed: {e.response.status_code} - {e.response.text}")
                await asyncio.sleep(2 ** attempt)
            except Exception as e:
                if attempt == max_retries - 1:
                    raise Exception(f"Request failed: {str(e)}")
                await asyncio.sleep(2 ** attempt)
        
        raise Exception("Max retries exceeded")
    
    async def get_trades(self, start_date: datetime, end_date: datetime, symbols: Optional[List[str]] = None) -> List[Trade]:
        """Get trades for the specified period"""
        start_timestamp = int(start_date.timestamp())
        end_timestamp = int(end_date.timestamp())
        
        params = {
            "from": start_timestamp,
            "to": end_timestamp
        }
        
        if symbols:
            params["symbols"] = ",".join(symbols)
        
        data = await self._make_request("GET", f"/v1/accounts/{self.account_id}/trades", params=params)
        
        trades = []
        for trade_data in data.get("trades", []):
            trades.append(Trade(
                id=trade_data["id"],
                order_id=trade_data["order_id"],
                symbol=trade_data["symbol"],
                side=OrderSide(trade_data["side"]),
                quantity=float(trade_data["quantity"]),
                price=float(trade_data["price"]),
                commission=float(trade_data.get("commission", 0)),
                timestamp=datetime.fromtimestamp(trade_data["timestamp"]),
                currency=trade_data.get("currency", "RUB")
            ))
        
        return trades
    
    async def get_orders(self, start_date: datetime, end_date: datetime, symbols: Optional[List[str]] = None) -> List[Order]:
        """Get orders for the specified period"""
        start_timestamp = int(start_date.timestamp())
        end_timestamp = int(end_date.timestamp())
        
        params = {
            "from": start_timestamp,
            "to": end_timestamp
        }
        
        if symbols:
            params["symbols"] = ",".join(symbols)
        
        data = await self._make_request("GET", f"/v1/accounts/{self.account_id}/orders", params=params)
        
        orders = []
        for order_data in data.get("orders", []):
            orders.append(Order(
                id=order_data["id"],
                symbol=order_data["symbol"],
                side=OrderSide(order_data["side"]),
                quantity=float(order_data["quantity"]),
                price=float(order_data.get("price", 0)) if order_data.get("price") else None,
                filled_quantity=float(order_data.get("filled_quantity", 0)),
                status=OrderStatus(order_data["status"]),
                created_at=datetime.fromtimestamp(order_data["created_at"]),
                updated_at=datetime.fromtimestamp(order_data["updated_at"]) if order_data.get("updated_at") else None,
                commission=float(order_data.get("commission", 0))
            ))
        
        return orders
    
    async def get_transactions(self, start_date: datetime, end_date: datetime) -> List[Transaction]:
        """Get transactions for the specified period"""
        start_timestamp = int(start_date.timestamp())
        end_timestamp = int(end_date.timestamp())
        
        params = {
            "from": start_timestamp,
            "to": end_timestamp
        }
        
        data = await self._make_request("GET", f"/v1/accounts/{self.account_id}/transactions", params=params)
        
        transactions = []
        for tx_data in data.get("transactions", []):
            transactions.append(Transaction(
                id=tx_data["id"],
                type=tx_data["type"],
                amount=float(tx_data["amount"]),
                currency=tx_data.get("currency", "RUB"),
                description=tx_data.get("description", ""),
                timestamp=datetime.fromtimestamp(tx_data["timestamp"])
            ))
        
        return transactions