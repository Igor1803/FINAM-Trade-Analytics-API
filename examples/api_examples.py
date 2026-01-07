#!/usr/bin/env python3
"""
Пример использования FINAM Analytics API
"""

import requests
from datetime import datetime, timedelta


def main():
    """Демонстрация основных возможностей API"""
    
    base_url = "http://localhost:8000"
    
    # Проверка состояния сервиса
    print("🔍 Проверка состояния сервиса...")
    response = requests.get(f"{base_url}/health")
    if response.status_code == 200:
        health = response.json()
        print(f"✅ Сервис работает: {health['status']}")
    else:
        print("❌ Сервис недоступен")
        return
    
    # Период для анализа (последние 30 дней)
    end_date = datetime.now()
    start_date = end_date - timedelta(days=30)
    
    # Получение сделок
    print(f"\n📊 Получение сделок за период {start_date.date()} - {end_date.date()}...")
    trades_response = requests.get(
        f"{base_url}/analytics/trades",
        params={
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat()
        }
    )
    
    if trades_response.status_code == 200:
        trades = trades_response.json()
        print(f"✅ Получено сделок: {len(trades)}")
    else:
        print(f"❌ Ошибка получения сделок: {trades_response.status_code}")
    
    # Генерация отчёта
    print(f"\n📋 Генерация аналитического отчёта...")
    report_response = requests.post(
        f"{base_url}/analytics/report",
        json={
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "include_commissions": True
        }
    )
    
    if report_response.status_code == 200:
        report = report_response.json()
        print(f"✅ Отчёт сгенерирован:")
        print(f"   • Всего сделок: {report['trading_stats']['total_trades']}")
        print(f"   • Общий объём: {report['trading_stats']['total_volume']:.2f} RUB")
        print(f"   • Прибыль/убыток: {report['trading_stats']['profit_loss']:.2f} RUB")
    else:
        print(f"❌ Ошибка генерации отчёта: {report_response.status_code}")


if __name__ == "__main__":
    main()