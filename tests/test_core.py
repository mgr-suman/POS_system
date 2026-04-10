"""
Unit Tests for POS System
Tests for core functionality including tax calculation, inventory, and cart operations.
"""

import pytest
import sqlite3
import os
import tempfile
from decimal import Decimal

from models.product import Product
from models.transaction import Transaction, TransactionItem
from models.employee import Employee
from services.cart_service import CartService
from services.inventory_service import InventoryService
from services.payment_service import PaymentService, PaymentMethod
from config import Config


@pytest.fixture
def test_db():
    """Create a temporary test database."""
    fd, path = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    
    conn.execute("""
        CREATE TABLE products (
            id INTEGER PRIMARY KEY,
            barcode TEXT UNIQUE,
            code TEXT UNIQUE,
            name TEXT,
            price REAL,
            cost REAL DEFAULT 0,
            stock_quantity INTEGER DEFAULT 0,
            low_stock_threshold INTEGER DEFAULT 10,
            category TEXT,
            active INTEGER DEFAULT 1,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    conn.execute("""
        CREATE TABLE transactions (
            id INTEGER PRIMARY KEY,
            transaction_id TEXT UNIQUE,
            subtotal REAL,
            tax_amount REAL,
            total REAL,
            payment_method TEXT,
            status TEXT DEFAULT 'completed'
        )
    """)
    
    conn.execute("""
        CREATE TABLE transaction_items (
            id INTEGER PRIMARY KEY,
            transaction_id TEXT,
            product_id INTEGER,
            product_name TEXT,
            quantity INTEGER,
            unit_price REAL,
            line_total REAL
        )
    """)
    
    conn.commit()
    yield conn
    conn.close()
    os.unlink(path)


@pytest.fixture
def sample_products():
    """Create sample products for testing."""
    return [
        Product(id=1, barcode='123', code='A001', name='Milk', price=4.99, stock_quantity=50),
        Product(id=2, barcode='456', code='B001', name='Bread', price=3.49, stock_quantity=30),
        Product(id=3, barcode='789', code='C001', name='Eggs', price=5.99, stock_quantity=10),
    ]


@pytest.fixture
def cart_service():
    """Create a cart service with default tax rate."""
    return CartService(tax_rate=0.0825)


class TestProduct:
    """Tests for Product model."""
    
    def test_product_creation(self):
        """Test product object creation."""
        product = Product(
            barcode='123456789',
            code='TEST001',
            name='Test Product',
            price=10.00,
            stock_quantity=100
        )
        
        assert product.barcode == '123456789'
        assert product.code == 'TEST001'
        assert product.name == 'Test Product'
        assert product.price == 10.00
        assert product.stock_quantity == 100
    
    def test_product_validation_negative_price(self):
        """Test that negative prices are rejected."""
        with pytest.raises(ValueError):
            Product(barcode='123', code='TEST', name='Test', price=-5.00)
    
    def test_product_validation_negative_stock(self):
        """Test that negative stock is rejected."""
        with pytest.raises(ValueError):
            Product(barcode='123', code='TEST', name='Test', price=5.00, stock_quantity=-5)
    
    def test_product_low_stock_check(self):
        """Test low stock detection."""
        product = Product(id=1, barcode='123', code='TEST', name='Test', 
                        price=5.00, stock_quantity=5, low_stock_threshold=10)
        assert product.is_low_stock is True
        
        product.stock_quantity = 15
        assert product.is_low_stock is False
    
    def test_product_margin_calculation(self):
        """Test profit margin calculation."""
        product = Product(id=1, barcode='123', code='TEST', name='Test',
                         price=100.00, cost=50.00)
        assert product.margin == 50.0


class TestTransaction:
    """Tests for Transaction model."""
    
    def test_transaction_item_calculation(self):
        """Test transaction item total calculation."""
        item = TransactionItem(
            product_id=1,
            product_name='Test Item',
            barcode='123',
            quantity=3,
            unit_price=10.00,
            discount_percent=10.0
        )
        
        assert item.subtotal == 30.00
        assert item.line_total == 27.00
    
    def test_transaction_item_fixed_discount(self):
        """Test item with fixed amount discount."""
        item = TransactionItem(
            product_id=1,
            product_name='Test Item',
            barcode='123',
            quantity=2,
            unit_price=25.00,
            discount_amount=5.00
        )
        
        assert item.subtotal == 50.00
        assert item.line_total == 45.00
    
    def test_transaction_totals(self, sample_products):
        """Test transaction total calculations."""
        transaction = Transaction()
        
        for product in sample_products:
            item = TransactionItem(
                product_id=product.id,
                product_name=product.name,
                barcode=product.barcode,
                quantity=1,
                unit_price=product.price
            )
            transaction.add_item(item)
        
        subtotal = transaction.subtotal
        assert abs(subtotal - 14.47) < 0.01
    
    def test_transaction_with_cart_discount(self, sample_products):
        """Test transaction with cart-level discount."""
        transaction = Transaction()
        transaction.cart_discount_percent = 10.0
        
        for product in sample_products:
            item = TransactionItem(
                product_id=product.id,
                product_name=product.name,
                barcode=product.barcode,
                quantity=1,
                unit_price=product.price
            )
            transaction.add_item(item)
        
        subtotal = transaction.subtotal
        assert abs(subtotal - 14.47) < 0.01
        
        discount = transaction.discount_amount
        assert abs(discount - 1.447) < 0.01


class TestCartService:
    """Tests for Cart Service."""
    
    def test_add_item_to_cart(self, cart_service, sample_products):
        """Test adding items to cart."""
        cart_service.add_item(sample_products[0], 2)
        
        assert cart_service.item_count == 2
        assert cart_service.unique_item_count == 1
    
    def test_add_multiple_items(self, cart_service, sample_products):
        """Test adding multiple different items."""
        cart_service.add_item(sample_products[0], 1)
        cart_service.add_item(sample_products[1], 1)
        cart_service.add_item(sample_products[2], 1)
        
        assert cart_service.item_count == 3
        assert cart_service.unique_item_count == 3
    
    def test_remove_item(self, cart_service, sample_products):
        """Test removing item from cart."""
        cart_service.add_item(sample_products[0], 2)
        cart_service.remove_item(sample_products[0].id)
        
        assert cart_service.item_count == 0
    
    def test_update_quantity(self, cart_service, sample_products):
        """Test updating item quantity."""
        cart_service.add_item(sample_products[0], 2)
        cart_service.update_quantity(sample_products[0].id, 5)
        
        assert cart_service.item_count == 5
    
    def test_clear_cart(self, cart_service, sample_products):
        """Test clearing cart."""
        cart_service.add_item(sample_products[0], 2)
        cart_service.add_item(sample_products[1], 3)
        cart_service.clear()
        
        assert cart_service.item_count == 0
    
    def test_subtotal_calculation(self, cart_service, sample_products):
        """Test subtotal calculation."""
        cart_service.add_item(sample_products[0], 2)  # 2 x 4.99 = 9.98
        cart_service.add_item(sample_products[1], 1)  # 1 x 3.49 = 3.49
        cart_service.add_item(sample_products[2], 1)  # 1 x 5.99 = 5.99
        
        subtotal = cart_service.calculate_subtotal()
        assert abs(subtotal - 19.46) < 0.01
    
    def test_tax_calculation(self, cart_service, sample_products):
        """Test tax calculation."""
        cart_service.add_item(sample_products[0], 1)  # 4.99
        tax = cart_service.calculate_tax()
        
        expected_tax = 4.99 * 0.0825
        assert abs(tax - expected_tax) < 0.01
    
    def test_item_discount(self, cart_service, sample_products):
        """Test item-level discount."""
        cart_service.add_item(sample_products[0], 1)
        cart_service.set_item_discount(sample_products[0].id, 20.0)  # 20% off
        
        summary = cart_service.get_cart_summary()
        assert summary['discount_amount'] == pytest.approx(0.998, rel=0.01)
    
    def test_cart_discount_percent(self, cart_service, sample_products):
        """Test cart-level percentage discount."""
        cart_service.add_item(sample_products[0], 1)
        cart_service.set_cart_discount_percent(10.0)
        
        summary = cart_service.get_cart_summary()
        assert summary['discount_amount'] == pytest.approx(0.499, rel=0.01)
    
    def test_cart_discount_fixed(self, cart_service, sample_products):
        """Test cart-level fixed discount."""
        cart_service.add_item(sample_products[0], 1)
        cart_service.set_cart_discount_amount(1.00)
        
        summary = cart_service.get_cart_summary()
        assert summary['discount_amount'] == 1.00
    
    def test_total_calculation(self, cart_service, sample_products):
        """Test total calculation with tax."""
        cart_service.add_item(sample_products[0], 1)  # 4.99
        
        total = cart_service.calculate_total()
        expected = 4.99 * 1.0825  # Price + 8.25% tax
        
        assert abs(total - expected) < 0.01
    
    def test_cart_validation(self, cart_service, sample_products):
        """Test cart validation."""
        is_valid, errors = cart_service.validate()
        assert is_valid is False
        assert "Cart is empty" in errors[0]
    
    def test_cart_validation_insufficient_stock(self, cart_service, sample_products):
        """Test validation with insufficient stock."""
        low_stock_product = Product(id=99, barcode='999', code='LOW', name='Low Stock',
                                   price=5.00, stock_quantity=2)
        cart_service.add_item(low_stock_product, 5)
        
        is_valid, errors = cart_service.validate()
        assert is_valid is False
        assert any("Insufficient stock" in e for e in errors)


class TestInventoryService:
    """Tests for Inventory Service."""
    
    def test_get_product_by_barcode(self, test_db, sample_products):
        """Test product lookup by barcode."""
        inventory = InventoryService(test_db)
        
        cursor = test_db.cursor()
        cursor.execute(
            "INSERT INTO products (barcode, code, name, price) VALUES (?, ?, ?, ?)",
            (sample_products[0].barcode, sample_products[0].code,
             sample_products[0].name, sample_products[0].price)
        )
        test_db.commit()
        
        product = inventory.get_product_by_barcode('123')
        assert product is not None
        assert product.name == 'Milk'
    
    def test_check_stock_sufficient(self, test_db):
        """Test stock check with sufficient quantity."""
        inventory = InventoryService(test_db)
        
        cursor = test_db.cursor()
        cursor.execute(
            "INSERT INTO products (id, barcode, code, name, price, stock_quantity) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (1, '123', 'TEST', 'Test', 10.00, 50)
        )
        test_db.commit()
        
        has_stock, current = inventory.check_stock(1, 10)
        assert has_stock is True
        assert current == 50
    
    def test_check_stock_insufficient(self, test_db):
        """Test stock check with insufficient quantity."""
        inventory = InventoryService(test_db)
        
        cursor = test_db.cursor()
        cursor.execute(
            "INSERT INTO products (id, barcode, code, name, price, stock_quantity) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (1, '123', 'TEST', 'Test', 10.00, 5)
        )
        test_db.commit()
        
        has_stock, current = inventory.check_stock(1, 10)
        assert has_stock is False
        assert current == 5
    
    def test_update_stock(self, test_db):
        """Test stock update."""
        inventory = InventoryService(test_db)
        
        cursor = test_db.cursor()
        cursor.execute(
            "INSERT INTO products (id, barcode, code, name, price, stock_quantity) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (1, '123', 'TEST', 'Test', 10.00, 50)
        )
        test_db.commit()
        
        inventory.update_stock(1, -10)
        
        product = inventory.get_product_by_id(1)
        assert product.stock_quantity == 40


class TestPaymentService:
    """Tests for Payment Service."""
    
    def test_cash_payment_exact(self):
        """Test cash payment with exact amount."""
        payment = PaymentService()
        
        result = payment.process_cash_payment(10.00, 10.00)
        
        assert result.success is True
        assert result.amount == 10.00
        assert result.change_given == 0.0
    
    def test_cash_payment_with_change(self):
        """Test cash payment with change."""
        payment = PaymentService()
        
        result = payment.process_cash_payment(10.00, 20.00)
        
        assert result.success is True
        assert result.amount == 10.00
        assert result.change_given == 10.00
    
    def test_cash_payment_insufficient(self):
        """Test cash payment with insufficient amount."""
        payment = PaymentService()
        
        result = payment.process_cash_payment(10.00, 5.00)
        
        assert result.success is False
    
    def test_card_payment(self):
        """Test card payment."""
        payment = PaymentService()
        
        result = payment.process_card_payment(25.00, card_type='credit')
        
        assert result.success is True
        assert result.method == 'credit'
        assert result.amount == 25.00
    
    def test_gift_card_valid(self):
        """Test gift card validation."""
        payment = PaymentService()
        card = payment.create_gift_card(50.00)
        
        is_valid, balance = payment.validate_gift_card(card.card_number)
        
        assert is_valid is True
        assert balance == 50.00
    
    def test_gift_card_payment(self):
        """Test gift card payment."""
        payment = PaymentService()
        card = payment.create_gift_card(50.00)
        
        result = payment.process_gift_card_payment(30.00, card.card_number)
        
        assert result.success is True
        assert result.amount == 30.00
    
    def test_gift_card_insufficient_balance(self):
        """Test gift card with insufficient balance."""
        payment = PaymentService()
        card = payment.create_gift_card(10.00)
        
        result = payment.process_gift_card_payment(30.00, card.card_number)
        
        assert result.success is False


class TestEmployee:
    """Tests for Employee model."""
    
    def test_employee_creation(self):
        """Test employee object creation."""
        employee = Employee(
            username='testuser',
            password='password',
            name='Test User',
            role='cashier'
        )
        
        assert employee.username == 'testuser'
        assert employee.name == 'Test User'
        assert employee.role == 'cashier'
    
    def test_password_verification(self):
        """Test password verification."""
        employee = Employee(username='test', password='secret', name='Test')
        
        assert employee.verify_password('secret') is True
        assert employee.verify_password('wrong') is False
    
    def test_manager_permissions(self):
        """Test manager role detection."""
        manager = Employee(username='mgr', password='123', name='Manager', role='manager')
        cashier = Employee(username='cash', password='123', name='Cashier', role='cashier')
        
        assert manager.is_manager is True
        assert cashier.is_manager is False
    
    def test_manager_actions(self):
        """Test manager-specific actions."""
        manager = Employee(username='mgr', password='123', name='Manager', role='manager')
        
        assert manager.can_process_refund() is True
        assert manager.can_generate_reports() is True
        assert manager.can_modify_products() is True


class TestTaxCalculation:
    """Tests for tax calculation accuracy."""
    
    def test_tax_rate_various_amounts(self):
        """Test tax calculation with various amounts."""
        cart = CartService(tax_rate=0.0825)
        
        test_amounts = [1.00, 5.99, 10.00, 99.99, 1000.00]
        
        for amount in test_amounts:
            product = Product(id=1, barcode='1', code='T', name='Test', price=amount)
            cart.add_item(product, 1)
            
            expected_tax = round(amount * 0.0825, 2)
            actual_tax = cart.calculate_tax()
            
            assert abs(actual_tax - expected_tax) < 0.01
            
            cart.clear()
    
    def test_zero_amount_tax(self):
        """Test tax on zero amount."""
        cart = CartService(tax_rate=0.0825)
        
        assert cart.calculate_tax() == 0.0
    
    def test_tax_rounding(self):
        """Test tax rounding to 2 decimal places."""
        cart = CartService(tax_rate=0.0825)
        
        product = Product(id=1, barcode='1', code='T', name='Test', price=3.33)
        cart.add_item(product, 1)
        
        tax = cart.calculate_tax()
        total = cart.calculate_total()
        
        assert round(tax, 2) == tax
        assert round(total, 2) == total


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
