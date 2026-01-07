import json
import csv
import pandas as pd
from io import StringIO, BytesIO
from datetime import datetime
from typing import Dict, Any
import tempfile
import os
from jinja2 import Template
import weasyprint
from app.models import AnalyticsReport, ReportFormat


class ReportGenerator:
    
    @staticmethod
    def generate_json_report(report: AnalyticsReport) -> str:
        """Generate JSON format report"""
        return report.model_dump_json(indent=2, default=str)
    
    @staticmethod
    def generate_csv_report(report: AnalyticsReport) -> str:
        """Generate CSV format report"""
        output = StringIO()
        
        # Write summary information
        writer = csv.writer(output)
        writer.writerow(["FINAM Trade Analytics Report"])
        writer.writerow(["Generated:", report.generated_at.strftime("%Y-%m-%d %H:%M:%S")])
        writer.writerow(["Period:", f"{report.period_start.strftime('%Y-%m-%d')} - {report.period_end.strftime('%Y-%m-%d')}"])
        writer.writerow(["Account ID:", report.account_id])
        writer.writerow([])
        
        # Trading statistics
        writer.writerow(["Trading Statistics"])
        writer.writerow(["Total Trades:", report.trading_stats.total_trades])
        writer.writerow(["Total Volume:", f"{report.trading_stats.total_volume:.2f}"])
        writer.writerow(["Total Commission:", f"{report.trading_stats.total_commission:.2f}"])
        writer.writerow(["Buy Trades:", report.trading_stats.buy_trades])
        writer.writerow(["Sell Trades:", report.trading_stats.sell_trades])
        writer.writerow(["Profit/Loss:", f"{report.trading_stats.profit_loss:.2f}"])
        writer.writerow([])
        
        # Order statistics
        writer.writerow(["Order Statistics"])
        writer.writerow(["Total Orders:", report.order_stats.total_orders])
        writer.writerow(["Filled Orders:", report.order_stats.filled_orders])
        writer.writerow(["Fill Rate:", f"{report.order_stats.fill_rate:.2f}%"])
        writer.writerow([])
        
        # Trades details
        if report.trades:
            writer.writerow(["Trades Details"])
            writer.writerow(["ID", "Symbol", "Side", "Quantity", "Price", "Commission", "Timestamp"])
            for trade in report.trades:
                writer.writerow([
                    trade.id, trade.symbol, trade.side.value, trade.quantity,
                    trade.price, trade.commission, trade.timestamp.strftime("%Y-%m-%d %H:%M:%S")
                ])
        
        return output.getvalue()
    
    @staticmethod
    def generate_excel_report(report: AnalyticsReport) -> bytes:
        """Generate Excel format report"""
        with BytesIO() as output:
            with pd.ExcelWriter(output, engine='openpyxl') as writer:
                
                # Summary sheet
                summary_data = {
                    "Metric": [
                        "Report Generated", "Period Start", "Period End", "Account ID",
                        "Total Trades", "Total Volume", "Total Commission", 
                        "Buy Trades", "Sell Trades", "Profit/Loss",
                        "Total Orders", "Filled Orders", "Fill Rate %"
                    ],
                    "Value": [
                        report.generated_at.strftime("%Y-%m-%d %H:%M:%S"),
                        report.period_start.strftime("%Y-%m-%d"),
                        report.period_end.strftime("%Y-%m-%d"),
                        report.account_id,
                        report.trading_stats.total_trades,
                        f"{report.trading_stats.total_volume:.2f}",
                        f"{report.trading_stats.total_commission:.2f}",
                        report.trading_stats.buy_trades,
                        report.trading_stats.sell_trades,
                        f"{report.trading_stats.profit_loss:.2f}",
                        report.order_stats.total_orders,
                        report.order_stats.filled_orders,
                        f"{report.order_stats.fill_rate:.2f}"
                    ]
                }
                pd.DataFrame(summary_data).to_excel(writer, sheet_name='Summary', index=False)
                
                # Trades sheet
                if report.trades:
                    trades_data = []
                    for trade in report.trades:
                        trades_data.append({
                            "ID": trade.id,
                            "Symbol": trade.symbol,
                            "Side": trade.side.value,
                            "Quantity": trade.quantity,
                            "Price": trade.price,
                            "Commission": trade.commission,
                            "Timestamp": trade.timestamp
                        })
                    pd.DataFrame(trades_data).to_excel(writer, sheet_name='Trades', index=False)
                
                # Orders sheet
                if report.orders:
                    orders_data = []
                    for order in report.orders:
                        orders_data.append({
                            "ID": order.id,
                            "Symbol": order.symbol,
                            "Side": order.side.value,
                            "Quantity": order.quantity,
                            "Price": order.price or 0,
                            "Filled Quantity": order.filled_quantity,
                            "Status": order.status.value,
                            "Created At": order.created_at
                        })
                    pd.DataFrame(orders_data).to_excel(writer, sheet_name='Orders', index=False)
                
                # Transactions sheet
                if report.transactions:
                    transactions_data = []
                    for tx in report.transactions:
                        transactions_data.append({
                            "ID": tx.id,
                            "Type": tx.type,
                            "Amount": tx.amount,
                            "Currency": tx.currency,
                            "Description": tx.description,
                            "Timestamp": tx.timestamp
                        })
                    pd.DataFrame(transactions_data).to_excel(writer, sheet_name='Transactions', index=False)
            
            return output.getvalue()
    
    @staticmethod
    def generate_html_report(report: AnalyticsReport) -> str:
        """Generate HTML format report"""
        html_template = """
        <!DOCTYPE html>
        <html>
        <head>
            <title>FINAM Trade Analytics Report</title>
            <style>
                body { font-family: Arial, sans-serif; margin: 20px; }
                .header { background-color: #f0f0f0; padding: 20px; border-radius: 5px; }
                .section { margin: 20px 0; }
                .stats-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; }
                .stat-card { background-color: #f9f9f9; padding: 15px; border-radius: 5px; border-left: 4px solid #007bff; }
                .stat-value { font-size: 24px; font-weight: bold; color: #007bff; }
                .stat-label { color: #666; margin-top: 5px; }
                table { width: 100%; border-collapse: collapse; margin: 10px 0; }
                th, td { border: 1px solid #ddd; padding: 8px; text-align: left; }
                th { background-color: #f2f2f2; }
                .positive { color: green; }
                .negative { color: red; }
            </style>
        </head>
        <body>
            <div class="header">
                <h1>FINAM Trade Analytics Report</h1>
                <p><strong>Period:</strong> {{ period_start }} - {{ period_end }}</p>
                <p><strong>Account ID:</strong> {{ account_id }}</p>
                <p><strong>Generated:</strong> {{ generated_at }}</p>
            </div>
            
            <div class="section">
                <h2>Trading Statistics</h2>
                <div class="stats-grid">
                    <div class="stat-card">
                        <div class="stat-value">{{ trading_stats.total_trades }}</div>
                        <div class="stat-label">Total Trades</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-value">{{ "%.2f"|format(trading_stats.total_volume) }}</div>
                        <div class="stat-label">Total Volume (RUB)</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-value">{{ "%.2f"|format(trading_stats.total_commission) }}</div>
                        <div class="stat-label">Total Commission</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-value {% if trading_stats.profit_loss >= 0 %}positive{% else %}negative{% endif %}">
                            {{ "%.2f"|format(trading_stats.profit_loss) }}
                        </div>
                        <div class="stat-label">Profit/Loss (RUB)</div>
                    </div>
                </div>
            </div>
            
            <div class="section">
                <h2>Order Statistics</h2>
                <div class="stats-grid">
                    <div class="stat-card">
                        <div class="stat-value">{{ order_stats.total_orders }}</div>
                        <div class="stat-label">Total Orders</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-value">{{ order_stats.filled_orders }}</div>
                        <div class="stat-label">Filled Orders</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-value">{{ "%.1f"|format(order_stats.fill_rate) }}%</div>
                        <div class="stat-label">Fill Rate</div>
                    </div>
                </div>
            </div>
            
            {% if trades %}
            <div class="section">
                <h2>Recent Trades</h2>
                <table>
                    <thead>
                        <tr>
                            <th>Symbol</th>
                            <th>Side</th>
                            <th>Quantity</th>
                            <th>Price</th>
                            <th>Commission</th>
                            <th>Timestamp</th>
                        </tr>
                    </thead>
                    <tbody>
                        {% for trade in trades[:10] %}
                        <tr>
                            <td>{{ trade.symbol }}</td>
                            <td>{{ trade.side.value.upper() }}</td>
                            <td>{{ trade.quantity }}</td>
                            <td>{{ "%.2f"|format(trade.price) }}</td>
                            <td>{{ "%.2f"|format(trade.commission) }}</td>
                            <td>{{ trade.timestamp.strftime("%Y-%m-%d %H:%M") }}</td>
                        </tr>
                        {% endfor %}
                    </tbody>
                </table>
            </div>
            {% endif %}
        </body>
        </html>
        """
        
        template = Template(html_template)
        return template.render(
            period_start=report.period_start.strftime("%Y-%m-%d"),
            period_end=report.period_end.strftime("%Y-%m-%d"),
            account_id=report.account_id,
            generated_at=report.generated_at.strftime("%Y-%m-%d %H:%M:%S"),
            trading_stats=report.trading_stats,
            order_stats=report.order_stats,
            trades=report.trades
        )
    
    @staticmethod
    def generate_pdf_report(report: AnalyticsReport) -> bytes:
        """Generate PDF format report"""
        html_content = ReportGenerator.generate_html_report(report)
        
        # Create PDF from HTML
        pdf_bytes = weasyprint.HTML(string=html_content).write_pdf()
        return pdf_bytes
    
    @staticmethod
    def generate_report(report: AnalyticsReport, format_type: ReportFormat) -> bytes:
        """Generate report in specified format"""
        if format_type == ReportFormat.JSON:
            return ReportGenerator.generate_json_report(report).encode('utf-8')
        elif format_type == ReportFormat.CSV:
            return ReportGenerator.generate_csv_report(report).encode('utf-8')
        elif format_type == ReportFormat.EXCEL:
            return ReportGenerator.generate_excel_report(report)
        elif format_type == ReportFormat.HTML:
            return ReportGenerator.generate_html_report(report).encode('utf-8')
        elif format_type == ReportFormat.PDF:
            return ReportGenerator.generate_pdf_report(report)
        else:
            raise ValueError(f"Unsupported format: {format_type}")
    
    @staticmethod
    def get_content_type(format_type: ReportFormat) -> str:
        """Get appropriate content type for format"""
        content_types = {
            ReportFormat.JSON: "application/json",
            ReportFormat.CSV: "text/csv",
            ReportFormat.EXCEL: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            ReportFormat.HTML: "text/html",
            ReportFormat.PDF: "application/pdf"
        }
        return content_types.get(format_type, "application/octet-stream")
    
    @staticmethod
    def get_file_extension(format_type: ReportFormat) -> str:
        """Get appropriate file extension for format"""
        extensions = {
            ReportFormat.JSON: ".json",
            ReportFormat.CSV: ".csv",
            ReportFormat.EXCEL: ".xlsx",
            ReportFormat.HTML: ".html",
            ReportFormat.PDF: ".pdf"
        }
        return extensions.get(format_type, ".txt")