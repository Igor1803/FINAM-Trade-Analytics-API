#!/usr/bin/env python3
"""
Генерация демонстрационных отчётов FINAM Analytics API
"""

import json
from datetime import datetime, timedelta
from app.models import Trade, Order, Transaction, OrderSide, OrderStatus
from app.analytics import AnalyticsService
from app.report_generator import ReportGenerator, ReportFormat


def create_demo_data():
    """Создание демонстрационных данных"""
    
    # Демо сделки
    trades = [
        Trade(
            id="trade_1",
            order_id="order_1",
            symbol="SBER@MOEX",
            side=OrderSide.BUY,
            quantity=100,
            price=250.50,
            commission=12.53,
            timestamp=datetime.now() - timedelta(days=5)
        ),
        Trade(
            id="trade_2",
            order_id="order_2",
            symbol="SBER@MOEX",
            side=OrderSide.SELL,
            quantity=50,
            price=255.75,
            commission=6.39,
            timestamp=datetime.now() - timedelta(days=3)
        )
    ]
    
    # Демо поручения
    orders = [
        Order(
            id="order_1",
            symbol="SBER@MOEX",
            side=OrderSide.BUY,
            quantity=100,
            price=250.50,
            filled_quantity=100,
            status=OrderStatus.FILLED,
            created_at=datetime.now() - timedelta(days=5),
            updated_at=datetime.now() - timedelta(days=5),
            commission=12.53
        )
    ]
    
    # Демо транзакции
    transactions = [
        Transaction(
            id="tx_1",
            type="deposit",
            amount=100000.00,
            currency="RUB",
            description="Пополнение счёта",
            timestamp=datetime.now() - timedelta(days=7)
        )
    ]
    
    return trades, orders, transactions


def main():
    """Генерация демонстрационных отчётов"""
    
    print("📊 Генерация демонстрационных отчётов...")
    
    # Создание демо данных
    trades, orders, transactions = create_demo_data()
    
    # Генерация аналитического отчёта
    start_date = datetime.now() - timedelta(days=7)
    end_date = datetime.now()
    
    report = AnalyticsService.generate_analytics_report(
        trades=trades,
        orders=orders,
        transactions=transactions,
        start_date=start_date,
        end_date=end_date,
        account_id="DEMO_ACCOUNT"
    )
    
    print(f"✅ Отчёт сгенерирован:")
    print(f"   • Всего сделок: {report.trading_stats.total_trades}")
    print(f"   • Общий объём: {report.trading_stats.total_volume:.2f} RUB")
    print(f"   • Прибыль/убыток: {report.trading_stats.profit_loss:.2f} RUB")
    
    # Генерация отчётов в разных форматах
    formats = [ReportFormat.JSON, ReportFormat.HTML]
    
    for format_type in formats:
        try:
            report_bytes = ReportGenerator.generate_report(report, format_type)
            extension = ReportGenerator.get_file_extension(format_type)
            filename = f"examples/demo_report{extension}"
            
            with open(filename, "wb") as f:
                f.write(report_bytes)
            
            print(f"✅ {format_type.value.upper()}: {filename}")
            
        except Exception as e:
            print(f"❌ {format_type.value.upper()}: Ошибка - {e}")
    
    print("🎉 Демонстрационные отчёты созданы!")


if __name__ == "__main__":
    main()