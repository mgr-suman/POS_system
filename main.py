"""
POS System - Main Entry Point
Command-line interface for Point of Sale operations.
"""

import os
import sys
import sqlite3
from datetime import datetime
from typing import Optional, List, Dict, Any

from database import Database
from config import Config, load_config
from models.product import Product
from models.transaction import Transaction, TransactionItem
from models.employee import Employee
from services.inventory_service import InventoryService
from services.cart_service import CartService
from services.payment_service import PaymentService
from services.reporting_service import ReportingService
from receipt import ReceiptGenerator, DisplayReceipt


class POSCLI:
    """Command-line interface for POS System."""
    
    def __init__(self, config: Config, db: Database):
        """Initialize POS CLI."""
        self.config = config
        self.db = db
        self.conn = db.connect()
        
        self.inventory = InventoryService(self.conn)
        self.cart = CartService(config.tax_rate)
        self.payment = PaymentService(self.conn)
        self.reporting = ReportingService(self.conn)
        self.receipt_gen = ReceiptGenerator(config)
        self.display = DisplayReceipt(config)
        
        self.current_employee: Optional[Employee] = None
        self.running = True
    
    def clear_screen(self) -> None:
        """Clear the console screen."""
        os.system('cls' if os.name == 'nt' else 'clear')
    
    def print_header(self) -> None:
        """Print application header."""
        print("\n" + "=" * 60)
        print(f"  {self.config.store_name} - POS System")
        print("=" * 60)
        if self.current_employee:
            print(f"  Logged in: {self.current_employee.name} ({self.current_employee.role})")
        print()
    
    def print_menu(self) -> None:
        """Print main menu."""
        print("\n--- MAIN MENU ---")
        print("  [1] New Sale")
        print("  [2] Search Products")
        print("  [3] View Cart")
        print("  [4] Checkout")
        print("  [5] Reports")
        print("  [6] Inventory Management")
        print("  [7] Employee Login/Logout")
        print("  [8] Gift Cards")
        print("  [0] Exit")
        print()
    
    def authenticate(self) -> bool:
        """Authenticate employee."""
        username = input("Username: ").strip()
        password = input("Password: ").strip()
        
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT * FROM employees WHERE username = ? AND active = 1",
            (username,)
        )
        row = cursor.fetchone()
        
        if row and row['password'] == password:
            self.current_employee = Employee.from_dict(dict(row))
            print(f"\nWelcome, {self.current_employee.name}!")
            return True
        
        print("\nInvalid username or password.")
        return False
    
    def logout(self) -> None:
        """Logout current employee."""
        self.current_employee = None
        print("\nLogged out successfully.")
    
    def search_products(self) -> Optional[Product]:
        """Search for products."""
        query = input("\nEnter barcode, code, or product name: ").strip()
        
        if not query:
            return None
        
        product = self.inventory.get_product_by_barcode(query)
        if not product:
            product = self.inventory.get_product_by_code(query)
        if not product:
            results = self.inventory.search_products(query)
            if results:
                print("\n--- Search Results ---")
                for i, p in enumerate(results[:10], 1):
                    print(f"  [{i}] {p.name} ({p.code}) - ${p.price:.2f} [Stock: {p.stock_quantity}]")
                
                choice = input("\nSelect product number (0 to cancel): ").strip()
                if choice.isdigit() and 1 <= int(choice) <= len(results):
                    product = results[int(choice) - 1]
        
        if product:
            if product.stock_quantity <= 0:
                print(f"\n*** Sorry, {product.name} is out of stock! ***")
                return None
            print(f"\nFound: {product.name}")
            print(f"  Price: ${product.price:.2f}")
            print(f"  Stock: {product.stock_quantity}")
            return product
        
        print("\nProduct not found.")
        return None
    
    def add_to_cart(self, product: Product) -> None:
        """Add product to cart."""
        try:
            qty = int(input(f"Quantity (1-{product.stock_quantity}): ").strip() or "1")
            
            if qty <= 0:
                print("Quantity must be positive.")
                return
            
            if qty > product.stock_quantity:
                print(f"Insufficient stock. Available: {product.stock_quantity}")
                qty = product.stock_quantity
            
            has_stock, _ = self.inventory.check_stock(product.id, qty)
            if not has_stock:
                print("Insufficient stock available.")
                return
            
            self.cart.add_item(product, qty)
            print(f"Added {qty}x {product.name} to cart.")
        
        except ValueError:
            print("Invalid quantity.")
    
    def view_cart(self) -> None:
        """View current cart contents."""
        if not self.cart:
            print("\n*** Cart is empty ***")
            return
        
        summary = self.cart.get_cart_summary()
        print(self.display.format_cart_display(summary))
    
    def apply_discount(self) -> None:
        """Apply discount to cart or items."""
        if not self.cart:
            print("\n*** Cart is empty ***")
            return
        
        print("\n--- Apply Discount ---")
        print("  [1] Apply % discount to item")
        print("  [2] Apply % discount to entire cart")
        print("  [3] Apply fixed amount discount to cart")
        print("  [0] Cancel")
        
        choice = input("\nChoice: ").strip()
        
        if choice == '1':
            self._apply_item_discount()
        elif choice == '2':
            self._apply_cart_percent_discount()
        elif choice == '3':
            self._apply_cart_fixed_discount()
    
    def _apply_item_discount(self) -> None:
        """Apply percentage discount to specific item."""
        for i, (p, qty) in enumerate(self.cart.items, 1):
            print(f"  [{i}] {p.name} x{qty}")
        
        try:
            idx = int(input("\nSelect item: ").strip()) - 1
            if 0 <= idx < len(self.cart.items):
                discount = float(input("Discount %: ").strip())
                product, _ = self.cart.items[idx]
                self.cart.set_item_discount(product.id, discount)
                print(f"Applied {discount}% discount to {product.name}")
        except ValueError:
            print("Invalid input.")
    
    def _apply_cart_percent_discount(self) -> None:
        """Apply percentage discount to entire cart."""
        try:
            discount = float(input("Cart discount %: ").strip())
            self.cart.set_cart_discount_percent(discount)
            print(f"Applied {discount}% discount to entire cart")
        except ValueError:
            print("Invalid input.")
    
    def _apply_cart_fixed_discount(self) -> None:
        """Apply fixed amount discount to cart."""
        try:
            discount = float(input("Discount amount: $").strip())
            self.cart.set_cart_discount_amount(discount)
            print(f"Applied ${discount:.2f} discount to cart")
        except ValueError:
            print("Invalid input.")
    
    def remove_from_cart(self) -> None:
        """Remove item from cart."""
        if not self.cart:
            print("\n*** Cart is empty ***")
            return
        
        for i, (p, qty) in enumerate(self.cart.items, 1):
            print(f"  [{i}] {p.name} x{qty}")
        
        try:
            idx = int(input("\nSelect item to remove (0 to cancel): ").strip()) - 1
            if idx >= 0:
                product, _ = self.cart.items[idx]
                self.cart.remove_item(product.id)
                print(f"Removed {product.name} from cart")
        except ValueError:
            print("Invalid input.")
    
    def checkout(self) -> bool:
        """Process checkout."""
        if not self.cart:
            print("\n*** Cart is empty ***")
            return False
        
        valid, errors = self.cart.validate()
        if not valid:
            print("\n*** Cart validation failed ***")
            for error in errors:
                print(f"  - {error}")
            return False
        
        summary = self.cart.get_cart_summary()
        print("\n" + self.display.format_cart_display(summary))
        
        print("\n--- Payment Method ---")
        print("  [1] Cash")
        print("  [2] Credit/Debit Card")
        print("  [3] Gift Card")
        print("  [0] Cancel")
        
        choice = input("\nChoice: ").strip()
        
        if choice == '0':
            return False
        
        if choice == '1':
            return self._process_cash_payment(summary)
        elif choice == '2':
            return self._process_card_payment(summary)
        elif choice == '3':
            return self._process_gift_card_payment(summary)
        
        return False
    
    def _process_cash_payment(self, summary: Dict[str, Any]) -> bool:
        """Process cash payment."""
        total = summary['total']
        
        try:
            tendered = float(input(f"\nCash received (Total: ${total:.2f}): $").strip())
        except ValueError:
            print("Invalid amount.")
            return False
        
        result = self.payment.process_cash_payment(total, tendered)
        
        if result.success:
            return self._complete_transaction(summary, result)
        else:
            print(f"\n*** {result.message} ***")
            return False
    
    def _process_card_payment(self, summary: Dict[str, Any]) -> bool:
        """Process card payment."""
        card_type = input("\nCard type [credit/debit]: ").strip().lower() or "credit"
        result = self.payment.process_card_payment(summary['total'], card_type=card_type)
        
        if result.success:
            return self._complete_transaction(summary, result)
        return False
    
    def _process_gift_card_payment(self, summary: Dict[str, Any]) -> bool:
        """Process gift card payment."""
        card_number = input("\nGift card number: ").strip()
        result = self.payment.process_gift_card_payment(summary['total'], card_number)
        
        if result.success:
            return self._complete_transaction(summary, result)
        else:
            print(f"\n*** {result.message} ***")
            return False
    
    def _complete_transaction(self, summary: Dict[str, Any], 
                             payment_result: Any) -> bool:
        """Complete the transaction."""
        transaction = self.cart.create_transaction(
            payment_method=payment_result.method,
            payment_reference=payment_result.reference
        )
        
        for product, qty in self.cart.items:
            self.inventory.update_stock(product.id, -qty, "sale")
        
        self._save_transaction(transaction, summary)
        
        receipt = self.receipt_gen.generate_receipt(transaction, payment_result.to_dict())
        print("\n" + receipt)
        
        filename = f"{transaction.transaction_id}_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        path = self.receipt_gen.save_to_file(receipt, filename)
        print(f"\nReceipt saved to: {path}")
        
        self.cart.clear()
        print("\n*** Transaction completed successfully! ***")
        return True
    
    def _save_transaction(self, transaction: Transaction, 
                         summary: Dict[str, Any]) -> None:
        """Save transaction to database."""
        cursor = self.conn.cursor()
        
        cursor.execute(
            """INSERT INTO transactions 
               (transaction_id, employee_id, subtotal, tax_amount, 
                discount_amount, total, payment_method, payment_reference, status)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'completed')""",
            (transaction.transaction_id, self.current_employee.id if self.current_employee else None,
             summary['subtotal'], summary['tax'], summary['discount_amount'],
             summary['total'], transaction.payment_method, transaction.payment_reference)
        )
        
        for product, qty in self.cart.items:
            discount_pct = self.cart.item_discounts.get(product.id, 0)
            line_subtotal = product.price * qty
            line_total = line_subtotal * (1 - discount_pct / 100)
            
            cursor.execute(
                """INSERT INTO transaction_items 
                   (transaction_id, product_id, barcode, product_name, quantity,
                    unit_price, discount_percent, line_total)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (transaction.transaction_id, product.id, product.barcode,
                 product.name, qty, product.price, discount_pct, line_total)
            )
        
        self.conn.commit()
    
    def new_sale(self) -> None:
        """Start a new sale."""
        self.cart.clear()
        print("\n*** New Sale Started ***")
        
        while True:
            self.view_cart()
            print("\n--- Add Items ---")
            print("  [1] Search/Scan product")
            print("  [2] Apply discount")
            print("  [3] Remove item")
            print("  [4] Checkout")
            print("  [5] Cancel sale")
            print()
            
            choice = input("Choice: ").strip()
            
            if choice == '1':
                product = self.search_products()
                if product:
                    self.add_to_cart(product)
            elif choice == '2':
                self.apply_discount()
            elif choice == '3':
                self.remove_from_cart()
            elif choice == '4':
                if self.checkout():
                    break
            elif choice == '5':
                self.cart.clear()
                print("\nSale cancelled.")
                break
    
    def show_reports(self) -> None:
        """Show reports menu."""
        print("\n--- REPORTS ---")
        print("  [1] End of Day Report")
        print("  [2] Sales by Product")
        print("  [3] Low Stock Report")
        print("  [4] Inventory Valuation")
        print("  [5] Tax Report")
        print("  [0] Back")
        
        choice = input("\nChoice: ").strip()
        
        if choice == '1':
            self._show_daily_report()
        elif choice == '2':
            self._show_product_sales()
        elif choice == '3':
            self._show_low_stock_report()
        elif choice == '4':
            self._show_inventory_valuation()
        elif choice == '5':
            self._show_tax_report()
    
    def _show_daily_report(self) -> None:
        """Show daily sales report."""
        date = input("Date (YYYY-MM-DD) or Enter for today: ").strip()
        if not date:
            date = datetime.now().strftime("%Y-%m-%d")
        
        report = self.reporting.get_daily_sales_report(date)
        print("\n" + self.reporting.format_report_text(report))
        
        save = input("\nExport to CSV? [y/N]: ").strip().lower()
        if save == 'y':
            csv = self.reporting.export_to_csv(report, 'daily_sales')
            with open(f"report_daily_{date}.csv", 'w') as f:
                f.write(csv)
            print(f"Saved to report_daily_{date}.csv")
    
    def _show_product_sales(self) -> None:
        """Show sales by product."""
        report = self.reporting.get_sales_by_product(limit=20)
        
        print("\n--- TOP SELLING PRODUCTS ---")
        print(f"{'Rank':<6} {'Product':<25} {'Qty':>8} {'Revenue':>12}")
        print("-" * 55)
        
        for i, p in enumerate(report, 1):
            print(f"{i:<6} {p.product_name[:24]:<25} {p.quantity_sold:>8} ${p.revenue:>10.2f}")
    
    def _show_low_stock_report(self) -> None:
        """Show low stock report."""
        report = self.reporting.get_low_stock_report()
        print("\n" + self.reporting.format_report_text(report))
    
    def _show_inventory_valuation(self) -> None:
        """Show inventory valuation."""
        report = self.reporting.get_inventory_valuation()
        
        print("\n--- INVENTORY VALUATION ---")
        print(f"Total Products: {report['total_products']}")
        print(f"Total Units: {report['total_units']}")
        print(f"Retail Value: ${report['retail_value']:.2f}")
        print(f"Cost Value: ${report['cost_value']:.2f}")
        print(f"Potential Profit: ${report['potential_profit']:.2f}")
        
        print("\n--- BY CATEGORY ---")
        for cat in report['by_category']:
            print(f"  {cat['category']}: {cat['units']} units, ${cat['value']:.2f}")
    
    def _show_tax_report(self) -> None:
        """Show tax report."""
        report = self.reporting.get_tax_report()
        
        print("\n--- TAX REPORT ---")
        print(f"Period: {report['start_date']} to {report['end_date']}")
        print(f"Total Sales: ${report['total_sales']:.2f}")
        print(f"Tax Collected: ${report['total_tax_collected']:.2f}")
        print(f"Effective Rate: {report['effective_tax_rate']:.2f}%")
    
    def manage_inventory(self) -> None:
        """Show inventory management menu."""
        print("\n--- INVENTORY MANAGEMENT ---")
        print("  [1] List All Products")
        print("  [2] Search Products")
        print("  [3] Add Product")
        print("  [4] Update Stock")
        print("  [5] Low Stock Alerts")
        print("  [0] Back")
        
        choice = input("\nChoice: ").strip()
        
        if choice == '1':
            self._list_products()
        elif choice == '2':
            self._search_inventory()
        elif choice == '3':
            self._add_product()
        elif choice == '4':
            self._update_stock()
        elif choice == '5':
            self._show_low_stock_report()
    
    def _list_products(self) -> None:
        """List all products."""
        products = self.inventory.get_all_products()
        
        print(f"\n--- ALL PRODUCTS ({len(products)} items) ---")
        print(f"{'Code':<10} {'Name':<25} {'Price':>10} {'Stock':>8}")
        print("-" * 55)
        
        for p in products:
            print(f"{p.code:<10} {p.name[:24]:<25} ${p.price:>8.2f} {p.stock_quantity:>8}")
    
    def _search_inventory(self) -> None:
        """Search inventory."""
        results = self.inventory.search_products(input("Search: ").strip())
        
        print(f"\n--- Results ({len(results)} items) ---")
        for p in results:
            print(f"{p.code}: {p.name} - ${p.price:.2f} [Stock: {p.stock_quantity}]")
    
    def _add_product(self) -> None:
        """Add new product."""
        try:
            barcode = input("Barcode: ").strip()
            code = input("Product Code: ").strip()
            name = input("Name: ").strip()
            price = float(input("Price: $").strip())
            cost = float(input("Cost: $").strip())
            stock = int(input("Stock Quantity: ").strip())
            threshold = int(input("Low Stock Threshold: ").strip() or "10")
            category = input("Category: ").strip()
            
            product = Product(
                barcode=barcode, code=code, name=name, price=price,
                cost=cost, stock_quantity=stock, low_stock_threshold=threshold,
                category=category
            )
            
            self.inventory.add_product(product)
            print("\n*** Product added successfully ***")
        
        except ValueError as e:
            print(f"Invalid input: {e}")
    
    def _update_stock(self) -> None:
        """Update product stock."""
        product = self.search_products()
        if not product:
            return
        
        print(f"\nCurrent stock for {product.name}: {product.stock_quantity}")
        
        try:
            change = int(input("Stock change (+/-): ").strip())
            self.inventory.update_stock(product.id, change)
            print(f"\nStock updated. New quantity: {product.stock_quantity + change}")
        except ValueError:
            print("Invalid input.")
    
    def manage_gift_cards(self) -> None:
        """Manage gift cards."""
        print("\n--- GIFT CARDS ---")
        print("  [1] Create Gift Card")
        print("  [2] Check Balance")
        print("  [3] Redeem/Refund to Gift Card")
        print("  [0] Back")
        
        choice = input("\nChoice: ").strip()
        
        if choice == '1':
            self._create_gift_card()
        elif choice == '2':
            self._check_gift_card_balance()
        elif choice == '3':
            self._refund_to_gift_card()
    
    def _create_gift_card(self) -> None:
        """Create a new gift card."""
        try:
            amount = float(input("Gift card amount: $").strip())
            card = self.payment.create_gift_card(amount)
            print(f"\n*** Gift card created: {card.card_number} ***")
            print(f"Initial balance: ${card.balance:.2f}")
        except ValueError as e:
            print(f"Invalid amount: {e}")
    
    def _check_gift_card_balance(self) -> None:
        """Check gift card balance."""
        card_number = input("Gift card number: ").strip()
        valid, balance = self.payment.validate_gift_card(card_number)
        
        if valid:
            print(f"\nGift card {card_number}: ${balance:.2f}")
        else:
            print("\n*** Invalid or inactive gift card ***")
    
    def _refund_to_gift_card(self) -> None:
        """Refund to gift card."""
        card_number = input("Gift card number (or Enter for new): ").strip()
        try:
            amount = float(input("Refund amount: $").strip())
            result = self.payment.refund_to_gift_card(amount, card_number or None)
            print(f"\n*** {result.message} ***")
        except ValueError as e:
            print(f"Invalid amount: {e}")
    
    def process_refund(self) -> None:
        """Process a refund."""
        transaction_id = input("\nEnter transaction ID to refund: ").strip()
        
        details = self.reporting.get_transaction_details(transaction_id)
        if not details:
            print("Transaction not found.")
            return
        
        print(f"\n--- Transaction {transaction_id} ---")
        print(f"Date: {details['created_at']}")
        print(f"Total: ${details['total']:.2f}")
        print(f"Items:")
        for item in details['items']:
            print(f"  - {item['product_name']} x{item['quantity']}")
        
        confirm = input("\nProcess full refund? [y/N]: ").strip().lower()
        if confirm != 'y':
            print("Refund cancelled.")
            return
        
        for item in details['items']:
            self.inventory.update_stock(item['product_id'], item['quantity'], "refund")
        
        print("\n*** Refund processed. Stock restored. ***")
    
    def run(self) -> None:
        """Main application loop."""
        self.clear_screen()
        
        while self.running:
            self.print_header()
            self.print_menu()
            
            if self.current_employee is None and self.config.require_login:
                print("Please login to continue.")
                self.authenticate()
                continue
            
            choice = input("Choice: ").strip()
            
            if choice == '1':
                self.new_sale()
            elif choice == '2':
                self.search_products()
            elif choice == '3':
                self.view_cart()
            elif choice == '4':
                self.checkout()
            elif choice == '5':
                self.show_reports()
            elif choice == '6':
                self.manage_inventory()
            elif choice == '7':
                if self.current_employee:
                    self.logout()
                else:
                    self.authenticate()
            elif choice == '8':
                self.manage_gift_cards()
            elif choice == '9':
                self.process_refund()
            elif choice == '0':
                self.running = False
                print("\nThank you for using POS System!")
                print("Goodbye!")
            else:
                print("\nInvalid choice. Please try again.")
            
            if self.running:
                input("\nPress Enter to continue...")


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(description="POS System")
    parser.add_argument('--config', default='config.ini', help='Configuration file path')
    parser.add_argument('--db', default='pos.db', help='Database file path')
    parser.add_argument('--init', action='store_true', help='Initialize database')
    args = parser.parse_args()
    
    config = load_config(args.config)
    
    if args.init or not os.path.exists(args.db):
        print(f"Initializing database: {args.db}")
        db = Database(args.db)
        db.initialize()
        print("Database initialized successfully!")
    
    db = Database(args.db)
    
    pos = POSCLI(config, db)
    pos.run()
    
    db.close()


if __name__ == "__main__":
    main()
