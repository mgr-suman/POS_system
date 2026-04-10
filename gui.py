"""
POS System - GUI Interface (Tkinter)
Graphical user interface for Point of Sale operations.
"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from typing import Optional, Dict, Any
import os

from database import Database
from config import Config, load_config
from models.product import Product
from models.transaction import Transaction
from models.employee import Employee
from services.inventory_service import InventoryService
from services.cart_service import CartService
from services.payment_service import PaymentService
from services.reporting_service import ReportingService
from receipt import ReceiptGenerator, DisplayReceipt


class POSGUI:
    """Graphical user interface for POS System."""
    
    def __init__(self, config: Config, db: Database):
        """Initialize POS GUI."""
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
        
        self.root = tk.Tk()
        self.root.title(f"{config.store_name} - POS System")
        self.root.geometry("1024x768")
        self.root.minsize(800, 600)
        
        self._setup_styles()
        self._create_widgets()
        self._create_menu()
        
        self._update_cart_display()
        self._update_product_list()
    
    def _setup_styles(self) -> None:
        """Setup ttk styles."""
        style = ttk.Style()
        style.theme_use('clam')
        
        style.configure('Title.TLabel', font=('Arial', 18, 'bold'))
        style.configure('Header.TLabel', font=('Arial', 14, 'bold'))
        style.configure('Total.TLabel', font=('Arial', 16, 'bold'))
        style.configure('Cart.TButton', font=('Arial', 10))
        style.configure('Action.TButton', font=('Arial', 12, 'bold'))
    
    def _create_widgets(self) -> None:
        """Create main widgets."""
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        left_frame = ttk.Frame(main_frame)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        right_frame = ttk.Frame(main_frame, width=350)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, padx=(10, 0))
        right_frame.pack_propagate(False)
        
        self._create_header(left_frame)
        self._create_product_area(left_frame)
        self._create_cart_area(right_frame)
        self._create_action_buttons(right_frame)
    
    def _create_header(self, parent: ttk.Frame) -> None:
        """Create header section."""
        header_frame = ttk.Frame(parent)
        header_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(header_frame, text=self.config.store_name,
                 style='Title.TLabel').pack(side=tk.LEFT)
        
        self.search_entry = ttk.Entry(header_frame, width=30, font=('Arial', 12))
        self.search_entry.pack(side=tk.RIGHT, padx=5)
        self.search_entry.bind('<Return>', lambda e: self._on_search())
        
        ttk.Button(header_frame, text="Search", 
                  command=self._on_search).pack(side=tk.RIGHT)
        
        ttk.Button(header_frame, text="Clear Cart",
                  command=self._clear_cart).pack(side=tk.RIGHT, padx=5)
    
    def _create_product_area(self, parent: ttk.Frame) -> None:
        """Create product listing area."""
        product_frame = ttk.LabelFrame(parent, text="Products", padding=10)
        product_frame.pack(fill=tk.BOTH, expand=True)
        
        self.product_tree = ttk.Treeview(product_frame, 
                                         columns=('code', 'name', 'price', 'stock'),
                                         show='headings', selectmode='browse')
        
        self.product_tree.heading('code', text='Code')
        self.product_tree.heading('name', text='Product Name')
        self.product_tree.heading('price', text='Price')
        self.product_tree.heading('stock', text='Stock')
        
        self.product_tree.column('code', width=80)
        self.product_tree.column('name', width=300)
        self.product_tree.column('price', width=80, anchor='e')
        self.product_tree.column('stock', width=60, anchor='e')
        
        scrollbar = ttk.Scrollbar(product_frame, orient=tk.VERTICAL, 
                                  command=self.product_tree.yview)
        self.product_tree.configure(yscrollcommand=scrollbar.set)
        
        self.product_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.product_tree.bind('<Double-1>', lambda e: self._add_selected_product())
        
        qty_frame = ttk.Frame(product_frame)
        qty_frame.pack(fill=tk.X, pady=(10, 0))
        
        ttk.Label(qty_frame, text="Quantity:").pack(side=tk.LEFT)
        self.qty_var = tk.StringVar(value="1")
        ttk.Entry(qty_frame, textvariable=self.qty_var, width=5).pack(side=tk.LEFT, padx=5)
        ttk.Button(qty_frame, text="Add to Cart",
                  command=self._add_selected_product).pack(side=tk.LEFT)
        
        self.status_var = tk.StringVar(value="Ready")
        ttk.Label(qty_frame, textvariable=self.status_var,
                 foreground='green').pack(side=tk.RIGHT)
    
    def _create_cart_area(self, parent: ttk.Frame) -> None:
        """Create cart display area."""
        cart_frame = ttk.LabelFrame(parent, text="Current Cart", padding=10)
        cart_frame.pack(fill=tk.BOTH, expand=True)
        
        self.cart_tree = ttk.Treeview(cart_frame,
                                      columns=('name', 'qty', 'price', 'total'),
                                      show='headings', height=15)
        
        self.cart_tree.heading('name', text='Item')
        self.cart_tree.heading('qty', text='Qty')
        self.cart_tree.heading('price', text='Unit Price')
        self.cart_tree.heading('total', text='Total')
        
        self.cart_tree.column('name', width=150)
        self.cart_tree.column('qty', width=40, anchor='center')
        self.cart_tree.column('price', width=70, anchor='e')
        self.cart_tree.column('total', width=70, anchor='e')
        
        cart_scroll = ttk.Scrollbar(cart_frame, orient=tk.VERTICAL,
                                     command=self.cart_tree.yview)
        self.cart_tree.configure(yscrollcommand=cart_scroll.set)
        
        self.cart_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        cart_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.cart_tree.bind('<Double-1>', lambda e: self._remove_selected_item())
        
        totals_frame = ttk.Frame(cart_frame)
        totals_frame.pack(fill=tk.X, pady=(10, 0))
        
        self.subtotal_var = tk.StringVar(value="$0.00")
        self.tax_var = tk.StringVar(value="$0.00")
        self.total_var = tk.StringVar(value="$0.00")
        self.discount_var = tk.StringVar(value="-$0.00")
        
        ttk.Label(totals_frame, text="Subtotal:").grid(row=0, column=0, sticky='w')
        ttk.Label(totals_frame, textvariable=self.subtotal_var).grid(row=0, column=1, sticky='e')
        
        ttk.Label(totals_frame, text="Discount:").grid(row=1, column=0, sticky='w')
        ttk.Label(totals_frame, textvariable=self.discount_var,
                foreground='red').grid(row=1, column=1, sticky='e')
        
        ttk.Label(totals_frame, text="Tax:").grid(row=2, column=0, sticky='w')
        ttk.Label(totals_frame, textvariable=self.tax_var).grid(row=2, column=1, sticky='e')
        
        separator = ttk.Separator(totals_frame, orient='horizontal')
        separator.grid(row=3, column=0, columnspan=2, sticky='ew', pady=5)
        
        ttk.Label(totals_frame, text="TOTAL:", style='Header.TLabel').grid(row=4, column=0, sticky='w')
        ttk.Label(totals_frame, textvariable=self.total_var, 
                style='Total.TLabel').grid(row=4, column=1, sticky='e')
    
    def _create_action_buttons(self, parent: ttk.Frame) -> None:
        """Create action buttons."""
        actions_frame = ttk.Frame(parent)
        actions_frame.pack(fill=tk.X, pady=(10, 0))
        
        ttk.Button(actions_frame, text="Remove Item",
                  command=self._remove_selected_item).pack(fill=tk.X, pady=2)
        
        ttk.Button(actions_frame, text="Apply Item Discount",
                  command=self._apply_item_discount).pack(fill=tk.X, pady=2)
        
        ttk.Button(actions_frame, text="Apply Cart Discount",
                  command=self._apply_cart_discount).pack(fill=tk.X, pady=2)
        
        separator = ttk.Separator(actions_frame, orient='horizontal')
        separator.pack(fill=tk.X, pady=10)
        
        payment_frame = ttk.LabelFrame(actions_frame, text="Payment", padding=5)
        payment_frame.pack(fill=tk.X)
        
        ttk.Button(payment_frame, text="Cash Payment",
                  command=lambda: self._checkout('cash'),
                  style='Action.TButton').pack(fill=tk.X, pady=2)
        
        ttk.Button(payment_frame, text="Card Payment",
                  command=lambda: self._checkout('card'),
                  style='Action.TButton').pack(fill=tk.X, pady=2)
        
        ttk.Button(payment_frame, text="Gift Card",
                  command=self._gift_card_payment,
                  style='Action.TButton').pack(fill=tk.X, pady=2)
        
        reports_frame = ttk.LabelFrame(actions_frame, text="Reports", padding=5)
        reports_frame.pack(fill=tk.X, pady=(10, 0))
        
        ttk.Button(reports_frame, text="Daily Report",
                  command=self._show_daily_report).pack(fill=tk.X, pady=2)
        
        ttk.Button(reports_frame, text="Low Stock Report",
                  command=self._show_low_stock_report).pack(fill=tk.X, pady=2)
    
    def _create_menu(self) -> None:
        """Create menu bar."""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="New Sale", command=self._clear_cart)
        file_menu.add_command(label="Exit", command=self.root.quit)
        
        reports_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Reports", menu=reports_menu)
        reports_menu.add_command(label="Daily Sales", command=self._show_daily_report)
        reports_menu.add_command(label="Sales by Product", command=self._show_product_sales)
        reports_menu.add_command(label="Low Stock", command=self._show_low_stock_report)
        reports_menu.add_command(label="Inventory Valuation", command=self._show_inventory_report)
        
        inventory_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Inventory", menu=inventory_menu)
        inventory_menu.add_command(label="Add Product", command=self._add_product_dialog)
        inventory_menu.add_command(label="Update Stock", command=self._update_stock_dialog)
        inventory_menu.add_command(label="Gift Cards", command=self._manage_gift_cards)
        
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Help", menu=help_menu)
        help_menu.add_command(label="About", command=self._show_about)
    
    def _update_product_list(self, products: Optional[list] = None) -> None:
        """Update product treeview."""
        for item in self.product_tree.get_children():
            self.product_tree.delete(item)
        
        if products is None:
            products = self.inventory.get_all_products()
        
        for product in products:
            stock_color = 'red' if product.stock_quantity <= product.low_stock_threshold else 'black'
            self.product_tree.insert('', tk.END, values=(
                product.code,
                product.name,
                f"${product.price:.2f}",
                product.stock_quantity
            ), tags=(stock_color,))
        
        self.product_tree.tag_configure('red', foreground='red')
    
    def _update_cart_display(self) -> None:
        """Update cart treeview and totals."""
        for item in self.cart_tree.get_children():
            self.cart_tree.delete(item)
        
        summary = self.cart.get_cart_summary()
        
        for item in summary.get('items', []):
            self.cart_tree.insert('', tk.END, values=(
                item['product_name'][:30],
                item['quantity'],
                f"${item['unit_price']:.2f}",
                f"${item['line_total']:.2f}"
            ))
        
        self.subtotal_var.set(f"${summary.get('subtotal', 0):.2f}")
        self.tax_var.set(f"${summary.get('tax', 0):.2f}")
        self.total_var.set(f"${summary.get('total', 0):.2f}")
        
        discount = summary.get('discount_amount', 0)
        self.discount_var.set(f"-${discount:.2f}" if discount > 0 else "$0.00")
    
    def _on_search(self) -> None:
        """Handle product search."""
        query = self.search_entry.get().strip()
        
        if not query:
            self._update_product_list()
            return
        
        results = self.inventory.search_products(query)
        self._update_product_list(results)
        
        if not results:
            self.status_var.set("No products found")
            self.status_var.set("No products found")
        else:
            self.status_var.set(f"Found {len(results)} products")
    
    def _add_selected_product(self) -> None:
        """Add selected product to cart."""
        selection = self.product_tree.selection()
        if not selection:
            return
        
        item = self.product_tree.item(selection[0])
        code = item['values'][0]
        
        product = self.inventory.get_product_by_code(code)
        if not product:
            return
        
        try:
            qty = int(self.qty_var.get())
            if qty <= 0:
                messagebox.showwarning("Invalid Quantity", "Quantity must be positive")
                return
        except ValueError:
            messagebox.showwarning("Invalid Quantity", "Please enter a valid number")
            return
        
        if product.stock_quantity < qty:
            messagebox.showwarning("Insufficient Stock", 
                                 f"Only {product.stock_quantity} available")
            return
        
        self.cart.add_item(product, qty)
        self._update_cart_display()
        self.status_var.set(f"Added {qty}x {product.name}")
        
        self.qty_var.set("1")
    
    def _remove_selected_item(self) -> None:
        """Remove selected item from cart."""
        selection = self.cart_tree.selection()
        if not selection:
            return
        
        idx = self.cart_tree.index(selection[0])
        product, _ = self.cart.items[idx]
        
        self.cart.remove_item(product.id)
        self._update_cart_display()
        
        self.status_var.set(f"Removed {product.name}")
    
    def _apply_item_discount(self) -> None:
        """Apply discount to selected item."""
        selection = self.cart_tree.selection()
        if not selection:
            messagebox.showinfo("Select Item", "Please select an item first")
            return
        
        idx = self.cart_tree.index(selection[0])
        product, _ = self.cart.items[idx]
        
        discount = simpledialog.askfloat("Item Discount", 
                                        f"Enter discount percentage for {product.name}:",
                                        minvalue=0, maxvalue=100)
        if discount is not None:
            self.cart.set_item_discount(product.id, discount)
            self._update_cart_display()
            self.status_var.set(f"Applied {discount}% discount to {product.name}")
    
    def _apply_cart_discount(self) -> None:
        """Apply discount to entire cart."""
        if not self.cart:
            messagebox.showinfo("Empty Cart", "Add items to cart first")
            return
        
        discount = simpledialog.askfloat("Cart Discount", 
                                        "Enter cart discount percentage:",
                                        minvalue=0, maxvalue=100)
        if discount is not None:
            self.cart.set_cart_discount_percent(discount)
            self._update_cart_display()
            self.status_var.set(f"Applied {discount}% cart discount")
    
    def _checkout(self, method: str) -> None:
        """Process checkout."""
        if not self.cart:
            messagebox.showinfo("Empty Cart", "Add items to cart first")
            return
        
        valid, errors = self.cart.validate()
        if not valid:
            messagebox.showwarning("Validation Error", "\n".join(errors))
            return
        
        summary = self.cart.get_cart_summary()
        total = summary['total']
        
        if method == 'cash':
            tendered = simpledialog.askfloat("Cash Payment",
                                            f"Total: ${total:.2f}\nEnter cash received:",
                                            minvalue=0)
            if tendered is None:
                return
            
            result = self.payment.process_cash_payment(total, tendered)
            if not result.success:
                messagebox.showwarning("Payment Error", result.message)
                return
            
            self._complete_transaction(summary, result)
            
            change_window = tk.Toplevel(self.root)
            change_window.title("Payment Complete")
            change_window.geometry("300x150")
            ttk.Label(change_window, text="Payment Approved!",
                     font=('Arial', 14, 'bold')).pack(pady=20)
            ttk.Label(change_window, text=f"Change: ${result.change_given:.2f}",
                     font=('Arial', 18)).pack()
            ttk.Button(change_window, text="OK", 
                      command=change_window.destroy).pack(pady=10)
        
        elif method == 'card':
            result = self.payment.process_card_payment(total)
            self._complete_transaction(summary, result)
            messagebox.showinfo("Payment Complete", "Card payment approved!")
        
        elif method == 'gift_card':
            self._gift_card_payment()
    
    def _gift_card_payment(self) -> None:
        """Process gift card payment."""
        if not self.cart:
            return
        
        summary = self.cart.get_cart_summary()
        total = summary['total']
        
        card_number = simpledialog.askstring("Gift Card", "Enter gift card number:")
        if not card_number:
            return
        
        result = self.payment.process_gift_card_payment(total, card_number)
        
        if not result.success:
            messagebox.showwarning("Payment Error", result.message)
            return
        
        self._complete_transaction(summary, result)
        messagebox.showinfo("Payment Complete", result.message)
    
    def _complete_transaction(self, summary: Dict[str, Any], 
                             payment_result: Any) -> None:
        """Complete the transaction."""
        from datetime import datetime
        
        transaction = self.cart.create_transaction(
            payment_method=payment_result.method,
            payment_reference=payment_result.reference
        )
        
        for product, qty in self.cart.items:
            self.inventory.update_stock(product.id, -qty, "sale")
        
        self._save_transaction(transaction, summary)
        
        receipt = self.receipt_gen.generate_receipt(transaction, payment_result.to_dict())
        
        self._show_receipt_window(receipt)
        
        filename = f"receipts/{transaction.transaction_id}.txt"
        os.makedirs("receipts", exist_ok=True)
        with open(filename, 'w') as f:
            f.write(receipt)
        
        self.cart.clear()
        self._update_cart_display()
        self._update_product_list()
        
        self.status_var.set("Transaction complete!")
    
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
            line_total = product.price * qty * (1 - discount_pct / 100)
            
            cursor.execute(
                """INSERT INTO transaction_items 
                   (transaction_id, product_id, barcode, product_name, quantity,
                    unit_price, discount_percent, line_total)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (transaction.transaction_id, product.id, product.barcode,
                 product.name, qty, product.price, discount_pct, line_total)
            )
        
        self.conn.commit()
    
    def _show_receipt_window(self, receipt: str) -> None:
        """Display receipt in a window."""
        receipt_window = tk.Toplevel(self.root)
        receipt_window.title("Receipt")
        receipt_window.geometry("400x500")
        
        text = tk.Text(receipt_window, font=('Courier', 10), wrap=tk.WORD)
        text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        text.insert('1.0', receipt)
        text.config(state='disabled')
        
        ttk.Button(receipt_window, text="Close",
                  command=receipt_window.destroy).pack(pady=5)
    
    def _clear_cart(self) -> None:
        """Clear the cart."""
        self.cart.clear()
        self._update_cart_display()
        self.status_var.set("Cart cleared")
    
    def _show_daily_report(self) -> None:
        """Show daily sales report."""
        report = self.reporting.get_daily_sales_report()
        text = self.reporting.format_report_text(report)
        
        report_window = tk.Toplevel(self.root)
        report_window.title("Daily Sales Report")
        report_window.geometry("500x400")
        
        text_widget = tk.Text(report_window, font=('Courier', 10))
        text_widget.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        text_widget.insert('1.0', text)
        text_widget.config(state='disabled')
        
        ttk.Button(report_window, text="Close",
                  command=report_window.destroy).pack(pady=5)
    
    def _show_low_stock_report(self) -> None:
        """Show low stock report."""
        report = self.reporting.get_low_stock_report()
        text = self.reporting.format_report_text(report)
        
        report_window = tk.Toplevel(self.root)
        report_window.title("Low Stock Report")
        report_window.geometry("500x400")
        
        text_widget = tk.Text(report_window, font=('Courier', 10))
        text_widget.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        text_widget.insert('1.0', text)
        text_widget.config(state='disabled')
        
        ttk.Button(report_window, text="Close",
                  command=report_window.destroy).pack(pady=5)
    
    def _show_product_sales(self) -> None:
        """Show product sales report."""
        products = self.reporting.get_sales_by_product()
        
        sales_window = tk.Toplevel(self.root)
        sales_window.title("Sales by Product")
        
        tree = ttk.Treeview(sales_window,
                           columns=('name', 'qty', 'revenue'),
                           show='headings')
        tree.heading('name', text='Product')
        tree.heading('qty', text='Quantity')
        tree.heading('revenue', text='Revenue')
        
        tree.column('name', width=250)
        tree.column('qty', width=100, anchor='e')
        tree.column('revenue', width=100, anchor='e')
        
        for p in products:
            tree.insert('', tk.END, values=(p.product_name, p.quantity_sold, f"${p.revenue:.2f}"))
        
        tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    def _show_inventory_report(self) -> None:
        """Show inventory valuation report."""
        report = self.reporting.get_inventory_valuation()
        
        text = f"""INVENTORY VALUATION REPORT
{'=' * 40}

Total Products: {report['total_products']}
Total Units: {report['total_units']}
Retail Value: ${report['retail_value']:.2f}
Cost Value: ${report['cost_value']:.2f}
Potential Profit: ${report['potential_profit']:.2f}

BY CATEGORY:
"""
        for cat in report['by_category']:
            text += f"  {cat['category']}: {cat['units']} units, ${cat['value']:.2f}\n"
        
        messagebox.showinfo("Inventory Valuation", text)
    
    def _add_product_dialog(self) -> None:
        """Show add product dialog."""
        dialog = tk.Toplevel(self.root)
        dialog.title("Add Product")
        dialog.geometry("400x400")
        
        fields = ['barcode', 'code', 'name', 'price', 'cost', 'stock', 'threshold', 'category']
        entries = {}
        
        row = 0
        for field in fields:
            ttk.Label(dialog, text=f"{field.capitalize()}:").grid(row=row, column=0, sticky='w', padx=5, pady=3)
            entries[field] = ttk.Entry(dialog, width=30)
            entries[field].grid(row=row, column=1, padx=5, pady=3)
            row += 1
        
        def save():
            try:
                product = Product(
                    barcode=entries['barcode'].get(),
                    code=entries['code'].get(),
                    name=entries['name'].get(),
                    price=float(entries['price'].get()),
                    cost=float(entries['cost'].get()),
                    stock_quantity=int(entries['stock'].get()),
                    low_stock_threshold=int(entries['threshold'].get() or "10"),
                    category=entries['category'].get()
                )
                self.inventory.add_product(product)
                self._update_product_list()
                dialog.destroy()
                messagebox.showinfo("Success", "Product added successfully!")
            except ValueError as e:
                messagebox.showerror("Error", str(e))
        
        ttk.Button(dialog, text="Save", command=save).grid(row=row, column=0, columnspan=2, pady=10)
    
    def _update_stock_dialog(self) -> None:
        """Show update stock dialog."""
        product = self.inventory.search_products(
            simpledialog.askstring("Update Stock", "Enter product code or name:")
        )
        
        if not product:
            messagebox.showinfo("Not Found", "Product not found")
            return
        
        product = product[0]
        new_stock = simpledialog.askinteger("Update Stock",
                                           f"Current stock for {product.name}: {product.stock_quantity}\nNew stock quantity:",
                                           initialvalue=product.stock_quantity)
        
        if new_stock is not None:
            self.inventory.update_stock(product.id, new_stock - product.stock_quantity)
            self._update_product_list()
            messagebox.showinfo("Success", "Stock updated!")
    
    def _manage_gift_cards(self) -> None:
        """Show gift card management."""
        dialog = tk.Toplevel(self.root)
        dialog.title("Gift Cards")
        dialog.geometry("300x200")
        
        ttk.Button(dialog, text="Create Gift Card",
                  command=self._create_gift_card).pack(pady=10)
        ttk.Button(dialog, text="Check Balance",
                  command=self._check_gift_card_balance).pack(pady=10)
    
    def _create_gift_card(self) -> None:
        """Create a new gift card."""
        amount = simpledialog.askfloat("Create Gift Card", "Enter amount:")
        if amount:
            card = self.payment.create_gift_card(amount)
            messagebox.showinfo("Gift Card Created", 
                              f"Card Number: {card.card_number}\nBalance: ${card.balance:.2f}")
    
    def _check_gift_card_balance(self) -> None:
        """Check gift card balance."""
        card_number = simpledialog.askstring("Check Balance", "Enter card number:")
        if card_number:
            valid, balance = self.payment.validate_gift_card(card_number)
            if valid:
                messagebox.showinfo("Balance", f"Balance: ${balance:.2f}")
            else:
                messagebox.showerror("Error", "Invalid or inactive card")
    
    def _show_about(self) -> None:
        """Show about dialog."""
        messagebox.showinfo("About", 
                          f"{self.config.store_name}\n"
                          f"POS System v1.0.0\n\n"
                          f"Tax Rate: {self.config.tax_rate * 100:.2f}%")
    
    def run(self) -> None:
        """Run the application."""
        self.root.mainloop()


def main():
    """Main entry point for GUI."""
    import argparse
    
    parser = argparse.ArgumentParser(description="POS System GUI")
    parser.add_argument('--config', default='config.ini', help='Configuration file')
    parser.add_argument('--db', default='pos.db', help='Database file')
    args = parser.parse_args()
    
    config = load_config(args.config)
    
    if not os.path.exists(args.db):
        print(f"Database not found. Initializing: {args.db}")
        db = Database(args.db)
        db.initialize()
    else:
        db = Database(args.db)
    
    app = POSGUI(config, db)
    app.run()
    
    db.close()


if __name__ == "__main__":
    main()
