"""
Receipt Generator for POS System.
Creates formatted receipts for printing or saving.
"""

from typing import Dict, Any, List
from datetime import datetime
from models.transaction import Transaction
from config import Config


class ReceiptGenerator:
    """Generates formatted receipts for transactions."""
    
    def __init__(self, config: Config):
        """Initialize receipt generator with configuration."""
        self.config = config
    
    def generate_receipt(self, transaction: Transaction, 
                         payment_result: Dict[str, Any]) -> str:
        """Generate a complete receipt string."""
        lines = []
        
        lines.extend(self._header())
        lines.extend(self._transaction_info(transaction))
        lines.extend(self._items(transaction))
        lines.extend(self._totals(transaction))
        lines.extend(self._payment_info(payment_result))
        lines.extend(self._footer())
        
        return "\n".join(lines)
    
    def _header(self) -> List[str]:
        """Generate receipt header."""
        width = 40
        lines = []
        lines.append("=" * width)
        lines.append(self.config.store_name.center(width))
        if self.config.store_address:
            lines.append(self.config.store_address.center(width))
        if self.config.store_phone:
            lines.append(self.config.store_phone.center(width))
        lines.append("=" * width)
        return lines
    
    def _transaction_info(self, transaction: Transaction) -> List[str]:
        """Generate transaction information section."""
        lines = []
        lines.append("")
        lines.append(f"Transaction #: {transaction.transaction_id}")
        dt = datetime.fromisoformat(transaction.created_at) if transaction.created_at else datetime.now()
        lines.append(f"Date: {dt.strftime('%m/%d/%Y')}")
        lines.append(f"Time: {dt.strftime('%H:%M:%S')}")
        if transaction.employee_name:
            lines.append(f"Cashier: {transaction.employee_name}")
        return lines
    
    def _items(self, transaction: Transaction) -> List[str]:
        """Generate item lines."""
        width = 40
        lines = []
        lines.append("")
        lines.append("-" * width)
        lines.append(f"{'Item':<25} {'Qty':>5} {'Amount':>10}")
        lines.append("-" * width)
        
        for item in transaction.items:
            name = item.product_name[:24]
            qty = str(item.quantity)
            price = f"${item.line_total:.2f}"
            lines.append(f"{name:<25} {qty:>5} {price:>10}")
            
            if item.discount_percent > 0:
                lines.append(f"  Discount ({item.discount_percent:.0f}%)")
        
        lines.append("-" * width)
        return lines
    
    def _totals(self, transaction: Transaction) -> List[str]:
        """Generate totals section."""
        width = 40
        lines = []
        lines.append("")
        
        subtotal = transaction.subtotal
        discount = transaction.discount_amount
        tax_rate = self.config.tax_rate
        taxable = subtotal - discount
        tax = taxable * tax_rate
        total = taxable + tax
        
        lines.append(f"{'Subtotal:':<30} ${subtotal:>8.2f}")
        
        if discount > 0:
            lines.append(f"{'Discount:':<30} -${discount:>8.2f}")
        
        lines.append(f"{f'{self.config.tax_name} ({tax_rate*100:.2f}%):':<30} ${tax:>8.2f}")
        
        lines.append("-" * width)
        lines.append(f"{'TOTAL:':<30} ${total:>8.2f}")
        
        return lines
    
    def _payment_info(self, payment_result: Dict[str, Any]) -> List[str]:
        """Generate payment information section."""
        lines = []
        lines.append("")
        lines.append("-" * 40)
        
        method = payment_result.get('method', 'cash').upper()
        amount = payment_result.get('amount', 0)
        change = payment_result.get('change_given', 0)
        reference = payment_result.get('reference', '')
        
        lines.append(f"{'Payment Method:':<20} {method}")
        lines.append(f"{'Amount Tendered:':<20} ${amount:>8.2f}")
        
        if change > 0:
            lines.append(f"{'Change:':<20} ${change:>8.2f}")
        
        if reference:
            lines.append(f"{'Reference:':<20} {reference}")
        
        return lines
    
    def _footer(self) -> List[str]:
        """Generate receipt footer."""
        width = 40
        lines = []
        lines.append("")
        lines.append("=" * width)
        lines.append("")
        
        footer_lines = self.config.receipt_footer.split('\n')
        for line in footer_lines:
            lines.append(line.center(width))
        
        lines.append("")
        lines.append("*" * width)
        
        return lines
    
    def save_to_file(self, receipt: str, filename: str) -> str:
        """Save receipt to file."""
        filepath = f"receipts/{filename}.txt"
        import os
        os.makedirs("receipts", exist_ok=True)
        
        with open(filepath, 'w') as f:
            f.write(receipt)
        
        return filepath
    
    def generate_refund_receipt(self, original_transaction: Transaction,
                               refund_amount: float,
                               reason: str = "") -> str:
        """Generate a refund receipt."""
        lines = []
        width = 40
        
        lines.append("=" * width)
        lines.append("*** REFUND RECEIPT ***".center(width))
        lines.append("=" * width)
        lines.append("")
        lines.append(f"Original Transaction: {original_transaction.transaction_id}")
        lines.append(f"Refund Date: {datetime.now().strftime('%m/%d/%Y %H:%M:%S')}")
        lines.append(f"Refund Amount: ${refund_amount:.2f}")
        
        if reason:
            lines.append(f"Reason: {reason}")
        
        lines.append("")
        lines.append("-" * width)
        lines.append("Original items refunded:")
        
        for item in original_transaction.items:
            lines.append(f"  - {item.product_name} x{item.quantity}")
        
        lines.append("")
        lines.append("Please retain this receipt for your records.")
        lines.append("=" * width)
        
        return "\n".join(lines)


class DisplayReceipt:
    """Generates receipt for console/GUI display."""
    
    def __init__(self, config: Config):
        """Initialize with configuration."""
        self.config = config
    
    def format_cart_display(self, cart_summary: Dict[str, Any]) -> str:
        """Format cart for display."""
        width = 50
        lines = []
        
        lines.append("┌" + "─" * (width - 2) + "┐")
        lines.append("│" + " CURRENT CART ".center(width - 2) + "│")
        lines.append("├" + "─" * (width - 2) + "┤")
        
        for item in cart_summary.get('items', []):
            name = item['product_name'][:28]
            qty = item['quantity']
            price = f"${item['line_total']:.2f}"
            lines.append(f"│ {name:<28} {qty:>2}x {price:>12} │")
        
        lines.append("├" + "─" * (width - 2) + "┤")
        
        subtotal = cart_summary.get('subtotal', 0)
        discount = cart_summary.get('discount_amount', 0)
        tax = cart_summary.get('tax', 0)
        total = cart_summary.get('total', 0)
        
        lines.append(f"│ {'Subtotal:':<40} ${subtotal:>6.2f} │")
        
        if discount > 0:
            lines.append(f"│ {'Discount:':<40} -${discount:>5.2f} │")
        
        lines.append(f"│ {'Tax:':<40} ${tax:>6.2f} │")
        lines.append("├" + "─" * (width - 2) + "┤")
        lines.append(f"│ {'TOTAL:':<40} ${total:>6.2f} │")
        lines.append("└" + "─" * (width - 2) + "┘")
        
        return "\n".join(lines)
