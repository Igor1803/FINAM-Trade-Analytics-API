from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any, Union
from datetime import datetime
from enum import Enum


class OrderStatus(str, Enum):
    NEW = "new"
    PARTIALLY_FILLED = "partially_filled"
    FILLED = "filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"


class OrderSide(str, Enum):
    BUY = "buy"
    SELL = "sell"


class ReportFormat(str, Enum):
    JSON = "json"
    CSV = "csv"
    EXCEL = "excel"
    HTML = "html"
    PDF = "pdf"


class Trade(BaseModel):
    id: str
    order_id: str
    symbol: str
    side: OrderSide
    quantity: float
    price: float
    commission: float
    timestamp: datetime
    currency: str = "RUB"


class Order(BaseModel):
    id: str
    symbol: str
    side: OrderSide
    quantity: float
    price: Optional[float] = None
    filled_quantity: float = 0
    status: OrderStatus
    created_at: datetime
    updated_at: Optional[datetime] = None
    commission: float = 0


class Transaction(BaseModel):
    id: str
    type: str
    amount: float
    currency: str
    description: str
    timestamp: datetime


class AnalyticsRequest(BaseModel):
    start_date: datetime
    end_date: datetime
    symbols: Optional[List[str]] = None
    include_commissions: bool = True


class TradingStatistics(BaseModel):
    total_trades: int
    total_volume: float
    total_commission: float
    buy_trades: int
    sell_trades: int
    buy_volume: float
    sell_volume: float
    profit_loss: float
    most_traded_symbol: Optional[str] = None


class OrderStatistics(BaseModel):
    total_orders: int
    filled_orders: int
    cancelled_orders: int
    fill_rate: float
    average_fill_time_minutes: Optional[float] = None


class AnalyticsReport(BaseModel):
    period_start: datetime
    period_end: datetime
    account_id: str
    trading_stats: TradingStatistics
    order_stats: OrderStatistics
    trades: List[Trade]
    orders: List[Order]
    transactions: List[Transaction]
    generated_at: datetime = Field(default_factory=datetime.now)


class ErrorResponse(BaseModel):
    error: str
    message: str
    timestamp: datetime = Field(default_factory=datetime.now)