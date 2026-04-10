-- POS System Database Schema
-- SQLite3 Database

-- Products table: stores all product information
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

-- Employees table: staff management
CREATE TABLE IF NOT EXISTS employees (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL,
    name TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'cashier',
    active INTEGER DEFAULT 1,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

-- Transactions table: main transaction records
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

-- Transaction items table: line items for each transaction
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

-- Daily summary table: aggregated daily data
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

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_products_barcode ON products(barcode);
CREATE INDEX IF NOT EXISTS idx_products_code ON products(code);
CREATE INDEX IF NOT EXISTS idx_transactions_date ON transactions(created_at);
CREATE INDEX IF NOT EXISTS idx_transaction_items_transaction ON transaction_items(transaction_id);

-- Seed data: Sample products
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
('012345678910', 'D001', 'Dish Soap 750ml', 4.49, 2.00, 20, 5, 'Household'),
('012345678911', 'D002', 'Paper Towels 2pk', 5.99, 3.00, 30, 8, 'Household'),
('012345678912', 'E001', 'Toothpaste 150g', 3.99, 1.75, 25, 6, 'Personal Care'),
('012345678913', 'E002', 'Shampoo 500ml', 6.99, 3.50, 20, 5, 'Personal Care');

-- Seed data: Sample employees
INSERT OR IGNORE INTO employees (username, password, name, role) VALUES
('manager', '1234', 'Store Manager', 'manager'),
('cashier1', '0000', 'John Smith', 'cashier'),
('cashier2', '0000', 'Jane Doe', 'cashier');
