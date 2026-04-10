"""
Database module for POS System.
Handles database initialization, connection, and migrations.
"""

import sqlite3
import os
from typing import Optional
from contextlib import contextmanager
from pathlib import Path


class Database:
    """Database manager for POS System."""
    
    def __init__(self, db_path: str = "pos.db"):
        """Initialize database connection."""
        self.db_path = db_path
        self.connection: Optional[sqlite3.Connection] = None
    
    def connect(self) -> sqlite3.Connection:
        """Establish database connection."""
        if self.connection is None:
            self.connection = sqlite3.connect(
                self.db_path,
                detect_types=sqlite3.PARSE_DECLTYPES | sqlite3.PARSE_COLNAMES
            )
            self.connection.row_factory = sqlite3.Row
            self.connection.execute("PRAGMA foreign_keys = ON")
        return self.connection
    
    def close(self) -> None:
        """Close database connection."""
        if self.connection:
            self.connection.close()
            self.connection = None
    
    @contextmanager
    def transaction(self):
        """Context manager for database transactions."""
        conn = self.connect()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
    
    def initialize(self, schema_path: Optional[str] = None) -> None:
        """Initialize database schema."""
        if schema_path and os.path.exists(schema_path):
            with open(schema_path, 'r') as f:
                schema = f.read()
        else:
            schema = self._get_default_schema()
        
        conn = self.connect()
        conn.executescript(schema)
        conn.commit()
    
    def backup(self, backup_path: Optional[str] = None) -> str:
        """Create database backup."""
        if backup_path is None:
            timestamp = sqlite3.Timestamp
            backup_path = f"pos_backup_{sqlite3.Timestamp}.db"
        
        conn = self.connect()
        backup_conn = sqlite3.connect(backup_path)
        conn.backup(backup_conn)
        backup_conn.close()
        
        return backup_path
    
    def get_version(self) -> str:
        """Get database schema version."""
        conn = self.connect()
        try:
            cursor = conn.execute("SELECT version FROM schema_version LIMIT 1")
            result = cursor.fetchone()
            return result[0] if result else "unknown"
        except sqlite3.OperationalError:
            return "uninitialized"
    
    def _get_default_schema(self) -> str:
        """Get default database schema."""
        return """
-- Products table
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    barcode TEXT UNIQUE NOT NULL,
    code TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    price REAL NOT NULL,
    cost REAL DEFAULT 0,
    stock_quantity INTEGER NOT NULL DEFAULT 0,
    low_stock_threshold INTEGER DEFAULT 10,
    category TEXT,
    active INTEGER DEFAULT 1,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);

-- Employees table
CREATE TABLE IF NOT EXISTS employees (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL,
    name TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'cashier',
    active INTEGER DEFAULT 1,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

-- Transactions table
CREATE TABLE IF NOT EXISTS transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    transaction_id TEXT UNIQUE NOT NULL,
    employee_id INTEGER,
    subtotal REAL NOT NULL,
    tax_amount REAL NOT NULL,
    discount_amount REAL NOT NULL DEFAULT 0,
    total REAL NOT NULL,
    payment_method TEXT NOT NULL,
    payment_reference TEXT,
    status TEXT DEFAULT 'completed',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (employee_id) REFERENCES employees(id)
);

-- Transaction items table
CREATE TABLE IF NOT EXISTS transaction_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    transaction_id TEXT NOT NULL,
    product_id INTEGER NOT NULL,
    barcode TEXT,
    product_name TEXT NOT NULL,
    quantity INTEGER NOT NULL,
    unit_price REAL NOT NULL,
    discount_percent REAL DEFAULT 0,
    discount_amount REAL DEFAULT 0,
    line_total REAL NOT NULL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (transaction_id) REFERENCES transactions(transaction_id),
    FOREIGN KEY (product_id) REFERENCES products(id)
);

-- Daily summaries table
CREATE TABLE IF NOT EXISTS daily_summaries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT UNIQUE NOT NULL,
    total_sales REAL NOT NULL DEFAULT 0,
    total_tax REAL NOT NULL DEFAULT 0,
    total_discount REAL NOT NULL DEFAULT 0,
    transaction_count INTEGER NOT NULL DEFAULT 0,
    cash_total REAL NOT NULL DEFAULT 0,
    credit_total REAL NOT NULL DEFAULT 0,
    debit_total REAL NOT NULL DEFAULT 0,
    gift_card_total REAL NOT NULL DEFAULT 0,
    other_total REAL NOT NULL DEFAULT 0,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

-- Gift cards table
CREATE TABLE IF NOT EXISTS gift_cards (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    card_number TEXT UNIQUE NOT NULL,
    balance REAL NOT NULL,
    original_amount REAL NOT NULL,
    is_active INTEGER DEFAULT 1,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

-- Refunds table
CREATE TABLE IF NOT EXISTS refunds (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    refund_id TEXT UNIQUE NOT NULL,
    original_transaction_id TEXT NOT NULL,
    employee_id INTEGER,
    amount REAL NOT NULL,
    reason TEXT,
    refund_method TEXT NOT NULL,
    status TEXT DEFAULT 'completed',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (original_transaction_id) REFERENCES transactions(transaction_id)
);

-- Schema version
CREATE TABLE IF NOT EXISTS schema_version (
    version TEXT NOT NULL,
    applied_at TEXT DEFAULT CURRENT_TIMESTAMP
);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_products_barcode ON products(barcode);
CREATE INDEX IF NOT EXISTS idx_products_code ON products(code);
CREATE INDEX IF NOT EXISTS idx_transactions_date ON transactions(created_at);
CREATE INDEX IF NOT EXISTS idx_transaction_items_transaction ON transaction_items(transaction_id);
CREATE INDEX IF NOT EXISTS idx_refunds_original ON refunds(original_transaction_id);

-- Seed products
INSERT OR IGNORE INTO products (barcode, code, name, price, cost, stock_quantity, low_stock_threshold, category) VALUES
('012345678901', 'A001', 'Organic Milk 1L', 4.99, 2.50, 50, 10, 'Dairy'),
('012345678902', 'A002', 'Whole Wheat Bread', 3.49, 1.50, 30, 8, 'Bakery'),
('012345678903', 'A003', 'Free Range Eggs 12pk', 5.99, 3.00, 40, 10, 'Dairy'),
('012345678904', 'A004', 'Banana Bundle', 1.99, 0.50, 100, 15, 'Produce'),
('012345678905', 'A005', 'Cheddar Cheese 200g', 6.49, 3.25, 25, 8, 'Dairy'),
('012345678906', 'B001', 'Cola 2L', 2.49, 1.00, 60, 15, 'Beverages'),
('012345678907', 'B002', 'Bottled Water 6pk', 4.99, 2.00, 45, 12, 'Beverages'),
('012345678908', 'C001', 'Potato Chips', 3.29, 1.50, 35, 10, 'Snacks'),
('012345678909', 'C002', 'Dark Chocolate Bar', 2.99, 1.25, 40, 10, 'Snacks'),
('012345678910', 'D001', 'Dish Soap 750ml', 4.49, 2.00, 20, 5, 'Household');

-- Seed employees
INSERT OR IGNORE INTO employees (username, password, name, role) VALUES
('manager', '1234', 'Store Manager', 'manager'),
('cashier1', '0000', 'John Smith', 'cashier');

-- Schema version
INSERT OR IGNORE INTO schema_version (version) VALUES ('1.0.0');
"""


def get_database(db_path: str = "pos.db", schema_path: Optional[str] = None) -> Database:
    """Factory function to create and initialize database."""
    db = Database(db_path)
    db.initialize(schema_path)
    return db
