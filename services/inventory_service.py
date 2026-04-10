"""
Inventory Service - Handles product inventory management.
Manages stock levels, product lookup, and low-stock alerts.
"""

import sqlite3
from typing import List, Optional, Dict, Any, Tuple
from contextlib import contextmanager
from models.product import Product


class InventoryService:
    """Service for managing product inventory."""
    
    def __init__(self, db_connection: sqlite3.Connection):
        """Initialize inventory service with database connection."""
        self.db = db_connection
        self.db.row_factory = sqlite3.Row
    
    @contextmanager
    def _transaction(self):
        """Context manager for database transactions."""
        try:
            yield self.db
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
    
    def get_product_by_barcode(self, barcode: str) -> Optional[Product]:
        """Look up product by barcode."""
        cursor = self.db.cursor()
        cursor.execute(
            "SELECT * FROM products WHERE barcode = ? AND active = 1",
            (barcode,)
        )
        row = cursor.fetchone()
        if row:
            return Product.from_dict(dict(row))
        return None
    
    def get_product_by_code(self, code: str) -> Optional[Product]:
        """Look up product by product code."""
        cursor = self.db.cursor()
        cursor.execute(
            "SELECT * FROM products WHERE code = ? AND active = 1",
            (code,)
        )
        row = cursor.fetchone()
        if row:
            return Product.from_dict(dict(row))
        return None
    
    def get_product_by_id(self, product_id: int) -> Optional[Product]:
        """Look up product by ID."""
        cursor = self.db.cursor()
        cursor.execute(
            "SELECT * FROM products WHERE id = ?",
            (product_id,)
        )
        row = cursor.fetchone()
        if row:
            return Product.from_dict(dict(row))
        return None
    
    def get_all_products(self, active_only: bool = True) -> List[Product]:
        """Get all products."""
        cursor = self.db.cursor()
        if active_only:
            cursor.execute("SELECT * FROM products WHERE active = 1 ORDER BY name")
        else:
            cursor.execute("SELECT * FROM products ORDER BY name")
        return [Product.from_dict(dict(row)) for row in cursor.fetchall()]
    
    def search_products(self, query: str, limit: int = 20) -> List[Product]:
        """Search products by name, barcode, or code."""
        cursor = self.db.cursor()
        search_term = f"%{query}%"
        cursor.execute(
            """SELECT * FROM products 
               WHERE active = 1 AND (name LIKE ? OR barcode LIKE ? OR code LIKE ?)
               ORDER BY name LIMIT ?""",
            (search_term, search_term, search_term, limit)
        )
        return [Product.from_dict(dict(row)) for row in cursor.fetchall()]
    
    def check_stock(self, product_id: int, quantity: int) -> Tuple[bool, int]:
        """Check if sufficient stock is available."""
        product = self.get_product_by_id(product_id)
        if not product:
            return False, 0
        return product.stock_quantity >= quantity, product.stock_quantity
    
    def update_stock(self, product_id: int, quantity_change: int, 
                     reason: str = "sale") -> bool:
        """Update stock quantity (negative for sales, positive for restocking)."""
        with self._transaction():
            cursor = self.db.cursor()
            cursor.execute(
                """UPDATE products 
                   SET stock_quantity = stock_quantity + ?,
                       updated_at = CURRENT_TIMESTAMP
                   WHERE id = ?""",
                (quantity_change, product_id)
            )
            return cursor.rowcount > 0
    
    def reserve_stock(self, product_id: int, quantity: int) -> bool:
        """Reserve stock for a transaction (decrease available quantity)."""
        has_stock, current_stock = self.check_stock(product_id, quantity)
        if not has_stock:
            return False
        return self.update_stock(product_id, -quantity, "sale")
    
    def release_stock(self, product_id: int, quantity: int) -> bool:
        """Release reserved stock (for cancelled transactions)."""
        return self.update_stock(product_id, quantity, "return")
    
    def get_low_stock_products(self, threshold: Optional[int] = None) -> List[Product]:
        """Get products that are at or below their low stock threshold."""
        cursor = self.db.cursor()
        if threshold is not None:
            cursor.execute(
                """SELECT * FROM products 
                   WHERE active = 1 AND stock_quantity <= ?
                   ORDER BY stock_quantity ASC""",
                (threshold,)
            )
        else:
            cursor.execute(
                """SELECT * FROM products 
                   WHERE active = 1 AND stock_quantity <= low_stock_threshold
                   ORDER BY stock_quantity ASC"""
            )
        return [Product.from_dict(dict(row)) for row in cursor.fetchall()]
    
    def get_low_stock_report(self) -> Dict[str, Any]:
        """Generate low stock report."""
        low_stock = self.get_low_stock_products()
        total_items = len(self.get_all_products())
        
        return {
            'report_date': str(sqlite3.Timestamp),
            'total_products': total_items,
            'low_stock_count': len(low_stock),
            'low_stock_threshold': low_stock[0].low_stock_threshold if low_stock else None,
            'products': [p.to_dict() for p in low_stock]
        }
    
    def add_product(self, product: Product) -> Optional[int]:
        """Add a new product to inventory."""
        with self._transaction():
            cursor = self.db.cursor()
            cursor.execute(
                """INSERT INTO products (barcode, code, name, price, cost, 
                                        stock_quantity, low_stock_threshold, category)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (product.barcode, product.code, product.name, product.price,
                 product.cost, product.stock_quantity, product.low_stock_threshold,
                 product.category)
            )
            return cursor.lastrowid
    
    def update_product(self, product: Product) -> bool:
        """Update an existing product."""
        with self._transaction():
            cursor = self.db.cursor()
            cursor.execute(
                """UPDATE products 
                   SET barcode = ?, code = ?, name = ?, price = ?, cost = ?,
                       stock_quantity = ?, low_stock_threshold = ?, category = ?,
                       updated_at = CURRENT_TIMESTAMP
                   WHERE id = ?""",
                (product.barcode, product.code, product.name, product.price,
                 product.cost, product.stock_quantity, product.low_stock_threshold,
                 product.category, product.id)
            )
            return cursor.rowcount > 0
    
    def deactivate_product(self, product_id: int) -> bool:
        """Deactivate a product (soft delete)."""
        with self._transaction():
            cursor = self.db.cursor()
            cursor.execute(
                "UPDATE products SET active = 0 WHERE id = ?",
                (product_id,)
            )
            return cursor.rowcount > 0
    
    def get_categories(self) -> List[str]:
        """Get list of unique product categories."""
        cursor = self.db.cursor()
        cursor.execute(
            "SELECT DISTINCT category FROM products WHERE active = 1 AND category != '' ORDER BY category"
        )
        return [row['category'] for row in cursor.fetchall()]
    
    def get_products_by_category(self, category: str) -> List[Product]:
        """Get all products in a specific category."""
        cursor = self.db.cursor()
        cursor.execute(
            "SELECT * FROM products WHERE category = ? AND active = 1 ORDER BY name",
            (category,)
        )
        return [Product.from_dict(dict(row)) for row in cursor.fetchall()]
    
    def bulk_update_stock(self, updates: List[Dict[str, Any]]) -> int:
        """Bulk update stock quantities. updates = [{'product_id': int, 'quantity_change': int}]"""
        count = 0
        with self._transaction():
            cursor = self.db.cursor()
            for update in updates:
                cursor.execute(
                    """UPDATE products 
                       SET stock_quantity = stock_quantity + ?,
                           updated_at = CURRENT_TIMESTAMP
                       WHERE id = ?""",
                    (update['quantity_change'], update['product_id'])
                )
                count += cursor.rowcount
        return count
