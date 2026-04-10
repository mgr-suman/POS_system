# Point of Sale (POS) System

A modular, production-ready POS system for retail stores. Built with Python, SQLite, and optional Tkinter GUI.

## Features

- **Transaction Engine**: Add/remove items, apply discounts, calculate totals
- **Inventory Management**: Real-time stock tracking, low-stock alerts
- **Payment Processing**: Cash, credit/debit, gift cards
- **Receipt Generation**: Formatted receipts for printing/saving
- **Reporting**: Daily sales, product analytics, inventory valuation
- **Employee Management**: Role-based access (manager/cashier)
- **Data Persistence**: SQLite database for offline-first operation

## Requirements

- Python 3.8+
- Standard Library: `sqlite3`, `tkinter` (optional for GUI)
- Optional: `pytest` for running tests

## Quick Start

### 1. Clone and Setup

```bash
cd pos_system
```

### 2. Initialize Database

```bash
python main.py --init
```

This creates `pos.db` with the database schema and sample products.

### 3. Run the Application

**CLI Interface:**
```bash
python main.py
```

**GUI Interface:**
```bash
python gui.py
```

## Configuration

Edit `config.ini` to customize:

```ini
[store]
name = My Retail Store
address = 123 Main Street, City, State 12345
phone = (555) 123-4567

[tax]
rate = 0.0825  ; 8.25% sales tax

[inventory]
low_stock_threshold = 10

[security]
require_login = false
manager_pin = 1234
cashier_pin = 0000
```

## Usage

### CLI Interface

```
=== MAIN MENU ===
  [1] New Sale
  [2] Search Products
  [3] View Cart
  [4] Checkout
  [5] Reports
  [6] Inventory Management
  [7] Employee Login/Logout
  [8] Gift Cards
  [0] Exit
```

**Example: Process a Sale**

```
> Select [1] New Sale
> Enter barcode or search: 012345678901
> Found: Organic Milk 1L - $4.99 [Stock: 50]
> Quantity: 2
> Added 2x Organic Milk 1L to cart
> Select [4] Checkout
> Choose payment: [1] Cash
> Cash received: $20.00
> Transaction complete!
```

### GUI Interface

1. **Product Search**: Type in search box or scan barcode
2. **Add to Cart**: Select product → Enter quantity → Click "Add to Cart"
3. **Checkout**: Choose payment method (Cash/Card/Gift Card)

## Database Schema

```
products          - Product catalog
employees         - Staff accounts
transactions      - Completed sales
transaction_items - Line items per transaction
daily_summaries   - Aggregated daily data
gift_cards        - Gift card balances
refunds           - Refund records
```

## Sample Products (Seeded)

| Code | Product | Price | Stock |
|------|---------|-------|-------|
| A001 | Organic Milk 1L | $4.99 | 50 |
| A002 | Whole Wheat Bread | $3.49 | 30 |
| A003 | Free Range Eggs 12pk | $5.99 | 40 |
| A004 | Banana Bundle | $1.99 | 100 |
| B001 | Cola 2L | $2.49 | 60 |
| C001 | Potato Chips | $3.29 | 35 |

## Default Logins

| Username | Password | Role |
|----------|----------|------|
| manager | 1234 | Manager |
| cashier1 | 0000 | Cashier |

## Running Tests

```bash
pip install pytest
pytest tests/ -v
```

## Sample Output

### Receipt
```
========================================
           My Retail Store           
     123 Main Street, City, State       
           (555) 123-4567              
========================================

Transaction #: TXN-A1B2C3D4
Date: 04/10/2026
Time: 14:30:22
Cashier: John Smith

----------------------------------------
Item                        Qty     Amount
----------------------------------------
Organic Milk 1L               2x     $9.98
Banana Bundle                 3x     $5.97
----------------------------------------

Subtotal:                    $15.95
Tax (8.25%):                  $1.32
TOTAL:                      $17.27

----------------------------------------
Payment Method:              CASH
Amount Tendered:            $20.00
Change:                      $2.73
========================================

Thank you for shopping with us!
Returns accepted within 30 days.

****************************************
```

### Daily Report
```
==================================================
DAILY SALES REPORT - 2026-04-10
==================================================
Total Transactions: 47
Total Items Sold: 156
Subtotal: $1,234.56
Discounts: $45.23
Tax Collected: $98.12
Total Sales: $1,287.45
Average Transaction: $27.39

Payment Methods:
  Cash: 32 txns, $856.78
  Credit: 10 txns, $345.67
  Gift Card: 5 txns, $85.00
```

### Low Stock Alert
```
==================================================
LOW STOCK ALERT REPORT
==================================================
Report Date: 2026-04-10
Products Below Threshold: 3

Product                     Stock      Threshold
--------------------------------------------------
Cheddar Cheese 200g         8          10
Dish Soap 750ml             5          8
Toothpaste 150g             6          6
```

## File Structure

```
pos_system/
├── config.ini           # Configuration
├── schema.sql            # Database schema
├── main.py              # CLI application
├── gui.py               # GUI application
├── database.py          # Database management
├── config.py            # Configuration loader
├── receipt.py           # Receipt generator
├── models/              # Data models
│   ├── product.py
│   ├── transaction.py
│   └── employee.py
├── services/            # Business logic
│   ├── inventory_service.py
│   ├── cart_service.py
│   ├── payment_service.py
│   └── reporting_service.py
├── tests/               # Unit tests
│   └── test_core.py
└── receipts/            # Generated receipts
```

## License

MIT License - Free for commercial and personal use.
