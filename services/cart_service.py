"""
Cart Service - Shopping cart management.
Handles adding/removing items, applying discounts, and calculating totals.
"""

from typing import List, Optional, Dict, Any, Tuple
from decimal import Decimal, ROUND_HALF_UP

from models.product import Product
from models.transaction import Transaction, TransactionItem


class CartService:
    """Service for managing the shopping cart."""
    
    def __init__(self, tax_rate: float = 0.0825):
        """Initialize cart service with tax rate."""
        self.tax_rate = tax_rate
        self.items: List[Tuple[Product, int]] = []  # List of (product, quantity)
        self.item_discounts: Dict[int, float] = {}  # product_id -> discount percent
        self.cart_discount_percent: float = 0.0
        self.cart_discount_amount: float = 0.0
        self.notes: str = ""
    
    def add_item(self, product: Product, quantity: int = 1) -> bool:
        """Add an item to the cart."""
        if quantity <= 0:
            return False
        
        for i, (p, qty) in enumerate(self.items):
            if p.id == product.id:
                self.items[i] = (p, qty + quantity)
                return True
        
        self.items.append((product, quantity))
        return True
    
    def remove_item(self, product_id: int) -> bool:
        """Remove an item from the cart by product ID."""
        for i, (p, _) in enumerate(self.items):
            if p.id == product_id:
                self.items.pop(i)
                self.item_discounts.pop(product_id, None)
                return True
        return False
    
    def update_quantity(self, product_id: int, quantity: int) -> bool:
        """Update item quantity in cart."""
        if quantity <= 0:
            return self.remove_item(product_id)
        
        for i, (p, _) in enumerate(self.items):
            if p.id == product_id:
                self.items[i] = (p, quantity)
                return True
        return False
    
    def set_item_discount(self, product_id: int, discount_percent: float) -> bool:
        """Set item-level discount percentage."""
        for p, _ in self.items:
            if p.id == product_id:
                self.item_discounts[product_id] = max(0, min(100, discount_percent))
                return True
        return False
    
    def set_cart_discount_percent(self, discount_percent: float) -> None:
        """Set cart-level discount percentage."""
        self.cart_discount_percent = max(0, min(100, discount_percent))
    
    def set_cart_discount_amount(self, discount_amount: float) -> None:
        """Set cart-level fixed discount amount."""
        self.cart_discount_amount = max(0, discount_amount)
    
    def clear(self) -> None:
        """Clear all items and discounts from cart."""
        self.items.clear()
        self.item_discounts.clear()
        self.cart_discount_percent = 0.0
        self.cart_discount_amount = 0.0
        self.notes = ""
    
    @property
    def item_count(self) -> int:
        """Get total number of items in cart."""
        return sum(qty for _, qty in self.items)
    
    @property
    def unique_item_count(self) -> int:
        """Get number of unique products in cart."""
        return len(self.items)
    
    def calculate_subtotal(self) -> float:
        """Calculate subtotal before any discounts."""
        return sum(p.price * qty for p, qty in self.items)
    
    def calculate_item_discounts(self) -> float:
        """Calculate total item-level discount amount."""
        total = 0.0
        for product, quantity in self.items:
            line_subtotal = product.price * quantity
            discount_pct = self.item_discounts.get(product.id, 0)
            total += line_subtotal * (discount_pct / 100)
        return total
    
    def calculate_discount_amount(self) -> float:
        """Calculate total discount amount."""
        item_discounts = self.calculate_item_discounts()
        subtotal_after_item_discounts = self.calculate_subtotal() - item_discounts
        cart_discount_pct = subtotal_after_item_discounts * (self.cart_discount_percent / 100)
        return item_discounts + cart_discount_pct + self.cart_discount_amount
    
    def calculate_taxable_amount(self) -> float:
        """Calculate amount subject to tax."""
        return max(0, self.calculate_subtotal() - self.calculate_discount_amount())
    
    def calculate_tax(self) -> float:
        """Calculate tax amount."""
        taxable = self.calculate_taxable_amount()
        return round(taxable * self.tax_rate, 2)
    
    def calculate_total(self) -> float:
        """Calculate final total including tax."""
        return round(self.calculate_taxable_amount() + self.calculate_tax(), 2)
    
    def get_cart_summary(self) -> Dict[str, Any]:
        """Get complete cart summary."""
        subtotal = self.calculate_subtotal()
        discount_amount = self.calculate_discount_amount()
        taxable = self.calculate_taxable_amount()
        tax = self.calculate_tax()
        total = self.calculate_total()
        
        items = []
        for product, quantity in self.items:
            line_subtotal = product.price * quantity
            discount_pct = self.item_discounts.get(product.id, 0)
            discount_amt = line_subtotal * (discount_pct / 100)
            line_total = line_subtotal - discount_amt
            
            items.append({
                'product_id': product.id,
                'product_name': product.name,
                'barcode': product.barcode,
                'code': product.code,
                'quantity': quantity,
                'unit_price': product.price,
                'discount_percent': discount_pct,
                'discount_amount': discount_amt,
                'line_total': line_total
            })
        
        return {
            'items': items,
            'item_count': self.item_count,
            'unique_item_count': self.unique_item_count,
            'subtotal': subtotal,
            'discount_amount': discount_amount,
            'cart_discount_percent': self.cart_discount_percent,
            'cart_discount_amount': self.cart_discount_amount,
            'taxable_amount': taxable,
            'tax_rate': self.tax_rate,
            'tax': tax,
            'total': total
        }
    
    def create_transaction(self, payment_method: str = "cash",
                          payment_reference: str = "") -> Transaction:
        """Create a Transaction object from current cart state."""
        transaction = Transaction()
        
        for product, quantity in self.items:
            discount_percent = self.item_discounts.get(product.id, 0)
            item = TransactionItem(
                product_id=product.id,
                product_name=product.name,
                barcode=product.barcode,
                quantity=quantity,
                unit_price=product.price,
                discount_percent=discount_percent
            )
            transaction.add_item(item)
        
        transaction.cart_discount_percent = self.cart_discount_percent
        transaction.cart_discount_amount = self.cart_discount_amount
        transaction.payment_method = payment_method
        transaction.payment_reference = payment_reference
        
        return transaction
    
    def get_item_by_index(self, index: int) -> Optional[Tuple[Product, int]]:
        """Get item at specific index."""
        if 0 <= index < len(self.items):
            return self.items[index]
        return None
    
    def apply_bulk_discount(self, min_quantity: int, discount_percent: float) -> int:
        """Apply discount to items with quantity >= min_quantity. Returns count of affected items."""
        count = 0
        for product, quantity in self.items:
            if quantity >= min_quantity:
                self.set_item_discount(product.id, discount_percent)
                count += 1
        return count
    
    def validate(self) -> Tuple[bool, List[str]]:
        """Validate cart contents. Returns (is_valid, list of error messages)."""
        errors = []
        
        if not self.items:
            errors.append("Cart is empty")
            return False, errors
        
        for product, quantity in self.items:
            if quantity <= 0:
                errors.append(f"Invalid quantity for {product.name}")
            if product.stock_quantity < quantity:
                errors.append(f"Insufficient stock for {product.name}: "
                             f"available={product.stock_quantity}, requested={quantity}")
        
        return len(errors) == 0, errors
    
    def __len__(self) -> int:
        """Return number of items in cart."""
        return self.item_count
    
    def __bool__(self) -> bool:
        """Return True if cart has items."""
        return len(self.items) > 0
    
    def __str__(self) -> str:
        """String representation of cart."""
        return (f"Cart({self.unique_item_count} items, "
                f"{self.item_count} total, ${self.calculate_total():.2f})")
