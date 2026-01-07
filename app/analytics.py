from typing import List, Optional, Dict
from datetime import datetime, timedelta
from collections import Counter
from app.models import (
    Trade, Order, Transaction, AnalyticsReport, 
    TradingStatistics, OrderStatistics, OrderSide, OrderStatus
)


class AnalyticsService:
    
    @staticmethod
    def calculate_trading_statistics(trades: List[Trade]) -> TradingStatistics:
        """Calculate comprehensive trading statistics"""
        if not trades:
            return TradingStatistics(
                total_trades=0,
                total_volume=0,
                total_commission=0,
                buy_trades=0,
                sell_trades=0,
                buy_volume=0,
                sell_volume=0,
                profit_loss=0,
                most_traded_symbol=None
            )
        
        buy_trades = [t for t in trades if t.side == OrderSide.BUY]
        sell_trades = [t for t in trades if t.side == OrderSide.SELL]
        
        total_volume = sum(t.quantity * t.price for t in trades)
        buy_volume = sum(t.quantity * t.price for t in buy_trades)
        sell_volume = sum(t.quantity * t.price for t in sell_trades)
        total_commission = sum(t.commission for t in trades)
        
        # Calculate P&L (simplified - sell volume minus buy volume minus commissions)
        profit_loss = sell_volume - buy_volume - total_commission
        
        # Find most traded symbol
        symbol_counts = Counter(t.symbol for t in trades)
        most_traded_symbol = symbol_counts.most_common(1)[0][0] if symbol_counts else None
        
        return TradingStatistics(
            total_trades=len(trades),
            total_volume=total_volume,
            total_commission=total_commission,
            buy_trades=len(buy_trades),
            sell_trades=len(sell_trades),
            buy_volume=buy_volume,
            sell_volume=sell_volume,
            profit_loss=profit_loss,
            most_traded_symbol=most_traded_symbol
        )
    
    @staticmethod
    def calculate_order_statistics(orders: List[Order]) -> OrderStatistics:
        """Calculate order execution statistics"""
        if not orders:
            return OrderStatistics(
                total_orders=0,
                filled_orders=0,
                cancelled_orders=0,
                fill_rate=0,
                average_fill_time_minutes=None
            )
        
        filled_orders = [o for o in orders if o.status == OrderStatus.FILLED]
        cancelled_orders = [o for o in orders if o.status == OrderStatus.CANCELLED]
        
        fill_rate = len(filled_orders) / len(orders) * 100 if orders else 0
        
        # Calculate average fill time for filled orders
        fill_times = []
        for order in filled_orders:
            if order.updated_at and order.created_at:
                fill_time = (order.updated_at - order.created_at).total_seconds() / 60
                fill_times.append(fill_time)
        
        average_fill_time = sum(fill_times) / len(fill_times) if fill_times else None
        
        return OrderStatistics(
            total_orders=len(orders),
            filled_orders=len(filled_orders),
            cancelled_orders=len(cancelled_orders),
            fill_rate=fill_rate,
            average_fill_time_minutes=average_fill_time
        )
    
    @staticmethod
    def generate_analytics_report(
        trades: List[Trade],
        orders: List[Order],
        transactions: List[Transaction],
        start_date: datetime,
        end_date: datetime,
        account_id: str
    ) -> AnalyticsReport:
        """Generate comprehensive analytics report"""
        
        trading_stats = AnalyticsService.calculate_trading_statistics(trades)
        order_stats = AnalyticsService.calculate_order_statistics(orders)
        
        return AnalyticsReport(
            period_start=start_date,
            period_end=end_date,
            account_id=account_id,
            trading_stats=trading_stats,
            order_stats=order_stats,
            trades=trades,
            orders=orders,
            transactions=transactions
        )
    
    @staticmethod
    def get_activity_periods(trades: List[Trade], hours_threshold: int = 1) -> Dict[str, int]:
        """Identify periods of high/low trading activity"""
        if not trades:
            return {}
        
        # Group trades by hour
        hourly_activity = {}
        for trade in trades:
            hour_key = trade.timestamp.strftime("%Y-%m-%d %H:00")
            hourly_activity[hour_key] = hourly_activity.get(hour_key, 0) + 1
        
        # Calculate average activity
        avg_activity = sum(hourly_activity.values()) / len(hourly_activity)
        
        # Classify periods
        activity_periods = {
            "high_activity": len([count for count in hourly_activity.values() if count > avg_activity * 1.5]),
            "normal_activity": len([count for count in hourly_activity.values() if avg_activity * 0.5 <= count <= avg_activity * 1.5]),
            "low_activity": len([count for count in hourly_activity.values() if count < avg_activity * 0.5])
        }
        
        return activity_periods
    
    @staticmethod
    def get_symbol_performance(trades: List[Trade]) -> Dict[str, Dict[str, float]]:
        """Calculate performance metrics per symbol"""
        symbol_data = {}
        
        for trade in trades:
            if trade.symbol not in symbol_data:
                symbol_data[trade.symbol] = {
                    "total_volume": 0,
                    "total_trades": 0,
                    "buy_volume": 0,
                    "sell_volume": 0,
                    "commission": 0
                }
            
            volume = trade.quantity * trade.price
            symbol_data[trade.symbol]["total_volume"] += volume
            symbol_data[trade.symbol]["total_trades"] += 1
            symbol_data[trade.symbol]["commission"] += trade.commission
            
            if trade.side == OrderSide.BUY:
                symbol_data[trade.symbol]["buy_volume"] += volume
            else:
                symbol_data[trade.symbol]["sell_volume"] += volume
        
        # Calculate P&L per symbol
        for symbol, data in symbol_data.items():
            data["pnl"] = data["sell_volume"] - data["buy_volume"] - data["commission"]
        
        return symbol_data