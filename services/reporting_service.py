"""
Reporting Service - Generate sales reports and analytics.
"""

import sqlite3
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass
from collections import defaultdict


@dataclass
class SalesSummary:
    """Summary of sales data."""
    date: str
    total_sales: float
    total_tax: float
    total_discount: float
    transaction_count: int
    item_count: int


@dataclass
class ProductSales:
    """Sales data for a single product."""
    product_id: int
    product_name: str
    quantity_sold: int
    revenue: float


class ReportingService:
    """Service for generating reports."""
    
    def __init__(self, db_connection: sqlite3.Connection):
        """Initialize reporting service."""
        self.db = db_connection
        self.db.row_factory = sqlite3.Row
    
    def get_daily_sales_report(self, date: Optional[str] = None) -> Dict[str, Any]:
        """Generate daily sales report."""
        if date is None:
            date = datetime.now().strftime("%Y-%m-%d")
        
        cursor = self.db.cursor()
        
        cursor.execute(
            """SELECT 
                   COUNT(*) as transaction_count,
                   COALESCE(SUM(subtotal), 0) as subtotal,
                   COALESCE(SUM(tax_amount), 0) as tax_amount,
                   COALESCE(SUM(discount_amount), 0) as discount_amount,
                   COALESCE(SUM(total), 0) as total
               FROM transactions
               WHERE DATE(created_at) = ? AND status = 'completed'""",
            (date,)
        )
        summary = dict(cursor.fetchone())
        
        cursor.execute(
            """SELECT payment_method, COUNT(*) as count, SUM(total) as total
               FROM transactions
               WHERE DATE(created_at) = ? AND status = 'completed'
               GROUP BY payment_method""",
            (date,)
        )
        payment_breakdown = [dict(row) for row in cursor.fetchall()]
        
        cursor.execute(
            """SELECT COUNT(*) as item_count
               FROM transaction_items ti
               JOIN transactions t ON ti.transaction_id = t.transaction_id
               WHERE DATE(t.created_at) = ? AND t.status = 'completed'""",
            (date,)
        )
        item_count = cursor.fetchone()['item_count']
        
        return {
            'report_type': 'daily_sales',
            'date': date,
            'summary': {
                'transaction_count': summary['transaction_count'],
                'subtotal': summary['subtotal'],
                'tax_amount': summary['tax_amount'],
                'discount_amount': summary['discount_amount'],
                'total_sales': summary['total'],
                'item_count': item_count,
                'average_transaction': (summary['total'] / summary['transaction_count'] 
                                        if summary['transaction_count'] > 0 else 0)
            },
            'payment_breakdown': payment_breakdown,
            'generated_at': datetime.now().isoformat()
        }
    
    def get_sales_by_product(self, start_date: Optional[str] = None,
                            end_date: Optional[str] = None,
                            limit: int = 20) -> List[ProductSales]:
        """Get top selling products."""
        if end_date is None:
            end_date = datetime.now().strftime("%Y-%m-%d")
        if start_date is None:
            start_date = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
        
        cursor = self.db.cursor()
        cursor.execute(
            """SELECT 
                   ti.product_id,
                   ti.product_name,
                   SUM(ti.quantity) as quantity_sold,
                   SUM(ti.line_total) as revenue
               FROM transaction_items ti
               JOIN transactions t ON ti.transaction_id = t.transaction_id
               WHERE t.status = 'completed'
                     AND DATE(t.created_at) BETWEEN ? AND ?
               GROUP BY ti.product_id
               ORDER BY quantity_sold DESC
               LIMIT ?""",
            (start_date, end_date, limit)
        )
        
        return [ProductSales(
            product_id=row['product_id'],
            product_name=row['product_name'],
            quantity_sold=row['quantity_sold'],
            revenue=row['revenue']
        ) for row in cursor.fetchall()]
    
    def get_hourly_sales(self, date: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get hourly sales breakdown for a day."""
        if date is None:
            date = datetime.now().strftime("%Y-%m-%d")
        
        cursor = self.db.cursor()
        cursor.execute(
            """SELECT 
                   CAST(strftime('%H', created_at) AS INTEGER) as hour,
                   COUNT(*) as transaction_count,
                   SUM(total) as hourly_total
               FROM transactions
               WHERE DATE(created_at) = ? AND status = 'completed'
               GROUP BY hour
               ORDER BY hour""",
            (date,)
        )
        
        return [dict(row) for row in cursor.fetchall()]
    
    def get_tax_report(self, start_date: Optional[str] = None,
                       end_date: Optional[str] = None) -> Dict[str, Any]:
        """Get tax collection report."""
        if end_date is None:
            end_date = datetime.now().strftime("%Y-%m-%d")
        if start_date is None:
            start_date = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
        
        cursor = self.db.cursor()
        cursor.execute(
            """SELECT 
                   SUM(tax_amount) as total_tax,
                   SUM(subtotal) as total_sales,
                   SUM(total) as total_collected
               FROM transactions
               WHERE DATE(created_at) BETWEEN ? AND ? AND status = 'completed'""",
            (start_date, end_date)
        )
        
        summary = dict(cursor.fetchone())
        
        return {
            'report_type': 'tax',
            'start_date': start_date,
            'end_date': end_date,
            'total_sales': summary['total_sales'] or 0,
            'total_tax_collected': summary['total_tax'] or 0,
            'total_collected': summary['total_collected'] or 0,
            'effective_tax_rate': ((summary['total_tax'] or 0) / (summary['total_sales'] or 1)) * 100
        }
    
    def get_low_stock_report(self) -> Dict[str, Any]:
        """Generate low stock alert report."""
        cursor = self.db.cursor()
        cursor.execute(
            """SELECT 
                   id, barcode, code, name, price, stock_quantity,
                   low_stock_threshold, category
               FROM products
               WHERE active = 1 AND stock_quantity <= low_stock_threshold
               ORDER BY stock_quantity ASC"""
        )
        
        products = [dict(row) for row in cursor.fetchall()]
        
        return {
            'report_type': 'low_stock',
            'report_date': datetime.now().isoformat(),
            'alert_count': len(products),
            'products': products
        }
    
    def get_inventory_valuation(self) -> Dict[str, Any]:
        """Get inventory valuation report."""
        cursor = self.db.cursor()
        cursor.execute(
            """SELECT 
                   COUNT(*) as total_products,
                   SUM(stock_quantity * price) as retail_value,
                   SUM(stock_quantity * cost) as cost_value,
                   SUM(stock_quantity) as total_units
               FROM products
               WHERE active = 1"""
        )
        
        summary = dict(cursor.fetchone())
        
        cursor.execute(
            """SELECT category, COUNT(*) as product_count, 
                      SUM(stock_quantity) as units, SUM(stock_quantity * price) as value
               FROM products
               WHERE active = 1 AND category != ''
               GROUP BY category
               ORDER BY value DESC"""
        )
        
        by_category = [dict(row) for row in cursor.fetchall()]
        
        return {
            'report_type': 'inventory_valuation',
            'report_date': datetime.now().isoformat(),
            'total_products': summary['total_products'] or 0,
            'total_units': summary['total_units'] or 0,
            'retail_value': summary['retail_value'] or 0,
            'cost_value': summary['cost_value'] or 0,
            'potential_profit': (summary['retail_value'] or 0) - (summary['cost_value'] or 0),
            'by_category': by_category
        }
    
    def get_transaction_details(self, transaction_id: str) -> Optional[Dict[str, Any]]:
        """Get detailed information about a specific transaction."""
        cursor = self.db.cursor()
        
        cursor.execute(
            """SELECT t.*, e.name as employee_name
               FROM transactions t
               LEFT JOIN employees e ON t.employee_id = e.id
               WHERE t.transaction_id = ?""",
            (transaction_id,)
        )
        transaction = cursor.fetchone()
        
        if not transaction:
            return None
        
        cursor.execute(
            """SELECT * FROM transaction_items WHERE transaction_id = ?""",
            (transaction_id,)
        )
        items = [dict(row) for row in cursor.fetchall()]
        
        result = dict(transaction)
        result['items'] = items
        
        return result
    
    def export_to_csv(self, report_data: Dict[str, Any], report_type: str) -> str:
        """Export report data to CSV format."""
        csv_lines = []
        
        if report_type == 'daily_sales':
            csv_lines.append("Daily Sales Report")
            csv_lines.append(f"Date,{report_data['date']}")
            csv_lines.append("")
            csv_lines.append("Metric,Value")
            for key, value in report_data['summary'].items():
                csv_lines.append(f"{key},{value}")
            
        elif report_type == 'product_sales':
            csv_lines.append("Product Sales Report")
            csv_lines.append("Product ID,Product Name,Quantity Sold,Revenue")
            for product in report_data.get('products', []):
                csv_lines.append(f"{product['product_id']},{product['product_name']},"
                               f"{product['quantity_sold']},{product['revenue']:.2f}")
        
        elif report_type == 'low_stock':
            csv_lines.append("Low Stock Alert Report")
            csv_lines.append(f"Report Date,{report_data['report_date']}")
            csv_lines.append("")
            csv_lines.append("Barcode,Code,Name,Stock Qty,Threshold,Category")
            for product in report_data.get('products', []):
                csv_lines.append(f"{product['barcode']},{product['code']},{product['name']},"
                               f"{product['stock_quantity']},{product['low_stock_threshold']},"
                               f"{product['category']}")
        
        return "\n".join(csv_lines)
    
    def format_report_text(self, report_data: Dict[str, Any]) -> str:
        """Format report for console/text output."""
        lines = []
        
        if report_data['report_type'] == 'daily_sales':
            lines.append("=" * 50)
            lines.append(f"DAILY SALES REPORT - {report_data['date']}")
            lines.append("=" * 50)
            summary = report_data['summary']
            lines.append(f"Total Transactions: {summary['transaction_count']}")
            lines.append(f"Total Items Sold: {summary['item_count']}")
            lines.append(f"Subtotal: ${summary['subtotal']:.2f}")
            lines.append(f"Discounts: ${summary['discount_amount']:.2f}")
            lines.append(f"Tax Collected: ${summary['tax_amount']:.2f}")
            lines.append(f"Total Sales: ${summary['total_sales']:.2f}")
            lines.append(f"Average Transaction: ${summary['average_transaction']:.2f}")
            lines.append("")
            lines.append("Payment Methods:")
            for pm in report_data['payment_breakdown']:
                lines.append(f"  {pm['payment_method'].title()}: "
                           f"{pm['count']} txns, ${pm['total']:.2f}")
        
        elif report_data['report_type'] == 'low_stock':
            lines.append("=" * 50)
            lines.append("LOW STOCK ALERT REPORT")
            lines.append("=" * 50)
            lines.append(f"Report Date: {report_data['report_date']}")
            lines.append(f"Products Below Threshold: {report_data['alert_count']}")
            lines.append("")
            lines.append(f"{'Product':<30} {'Stock':<10} {'Threshold':<10}")
            lines.append("-" * 50)
            for p in report_data['products']:
                lines.append(f"{p['name']:<30} {p['stock_quantity']:<10} {p['low_stock_threshold']:<10}")
        
        return "\n".join(lines)
