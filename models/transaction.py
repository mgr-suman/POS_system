"""
Transaction model for POS System.
Handles transaction data and validation.
"""

from dataclasses import dataclass, field
from typing import Optional, Dict, Any, List
from datetime import datetime
import uuid


@dataclass
class TransactionItem:
    """Represents a single item in a transaction."""
    
    product_id: int
    product_name: str
    barcode: str
    quantity: int
    unit_price: float
    discount_percent: float = 0.0
    discount_amount: float = 0.0
    
    @property
    def subtotal(self) -> float:
        """Calculate line subtotal before discounts."""
        return self.quantity * self.unit_price
    
    @property
    def line_total(self) -> float:
        """Calculate line total after discounts."""
        discount = (self.subtotal * self.discount_percent / 100) + self.discount_amount
        return self.subtotal - discount
    
    @property
    def tax(self) -> float:
        """Calculate tax for this line item (tax calculated at transaction level)."""
        return 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert item to dictionary."""
        return {
            'product_id': self.product_id,
            'product_name': self.product_name,
            'barcode': self.barcode,
            'quantity': self.quantity,
            'unit_price': self.unit_price,
            'discount_percent': self.discount_percent,
            'discount_amount': self.discount_amount,
            'subtotal': self.subtotal,
            'line_total': self.line_total
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'TransactionItem':
        """Create item from dictionary."""
        return cls(
            product_id=data['product_id'],
            product_name=data['product_name'],
            barcode=data.get('barcode', ''),
            quantity=data['quantity'],
            unit_price=data['unit_price'],
            discount_percent=data.get('discount_percent', 0.0),
            discount_amount=data.get('discount_amount', 0.0)
        )
    
    def __str__(self) -> str:
        """String representation of transaction item."""
        return (f"{self.quantity}x {self.product_name} @ ${self.unit_price:.2f} "
                f"= ${self.line_total:.2f}")


@dataclass
class Transaction:
    """Represents a complete POS transaction."""
    
    transaction_id: str = field(default_factory=lambda: f"TXN-{uuid.uuid4().hex[:8].upper()}")
    employee_id: Optional[int] = None
    employee_name: str = ""
    items: List[TransactionItem] = field(default_factory=list)
    cart_discount_percent: float = 0.0
    cart_discount_amount: float = 0.0
    payment_method: str = "cash"
    payment_reference: str = ""
    status: str = "pending"
    created_at: Optional[str] = None
    
    @property
    def subtotal(self) -> float:
        """Calculate subtotal of all items."""
        return sum(item.line_total for item in self.items)
    
    @property
    def discount_amount(self) -> float:
        """Calculate total discount amount."""
        item_discounts = sum(
            (item.subtotal * item.discount_percent / 100) + item.discount_amount
            for item in self.items
        )
        cart_discount = (self.subtotal * self.cart_discount_percent / 100) + self.cart_discount_amount
        return item_discounts + cart_discount
    
    @property
    def taxable_amount(self) -> float:
        """Calculate taxable amount after discounts."""
        return max(0, self.subtotal - self.cart_discount_amount - 
                   sum((item.subtotal * item.discount_percent / 100) + item.discount_amount 
                       for item in self.items) + 
                   (self.subtotal * self.cart_discount_percent / 100))
    
    def calculate_tax(self, tax_rate: float) -> float:
        """Calculate tax based on configured rate."""
        taxable = self.subtotal - self.discount_amount
        return max(0, taxable * tax_rate)
    
    def calculate_total(self, tax_rate: float) -> float:
        """Calculate total including tax."""
        subtotal_after_discounts = self.subtotal - self.discount_amount
        tax = subtotal_after_discounts * tax_rate
        return subtotal_after_discounts + tax
    
    def add_item(self, item: TransactionItem) -> None:
        """Add an item to the transaction."""
        self.items.append(item)
    
    def remove_item(self, index: int) -> Optional[TransactionItem]:
        """Remove an item by index."""
        if 0 <= index < len(self.items):
            return self.items.pop(index)
        return None
    
    def clear_items(self) -> None:
        """Clear all items from transaction."""
        self.items.clear()
    
    def get_item_count(self) -> int:
        """Get total number of items."""
        return sum(item.quantity for item in self.items)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert transaction to dictionary."""
        return {
            'transaction_id': self.transaction_id,
            'employee_id': self.employee_id,
            'employee_name': self.employee_name,
            'items': [item.to_dict() for item in self.items],
            'subtotal': self.subtotal,
            'discount_amount': self.discount_amount,
            'cart_discount_percent': self.cart_discount_percent,
            'cart_discount_amount': self.cart_discount_amount,
            'payment_method': self.payment_method,
            'payment_reference': self.payment_reference,
            'status': self.status,
            'created_at': self.created_at
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Transaction':
        """Create transaction from dictionary."""
        items = [TransactionItem.from_dict(item) for item in data.get('items', [])]
        return cls(
            transaction_id=data.get('transaction_id', f"TXN-{uuid.uuid4().hex[:8].upper()}"),
            employee_id=data.get('employee_id'),
            employee_name=data.get('employee_name', ''),
            items=items,
            cart_discount_percent=data.get('cart_discount_percent', 0.0),
            cart_discount_amount=data.get('cart_discount_amount', 0.0),
            payment_method=data.get('payment_method', 'cash'),
            payment_reference=data.get('payment_reference', ''),
            status=data.get('status', 'pending'),
            created_at=data.get('created_at')
        )
    
    def __str__(self) -> str:
        """String representation of transaction."""
        return (f"Transaction {self.transaction_id}: {len(self.items)} items, "
                f"Total: ${self.calculate_total(0.0825):.2f}")
