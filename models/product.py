"""
Product model for POS System.
Handles product data and validation.
"""

from dataclasses import dataclass, field
from typing import Optional, Dict, Any
from datetime import datetime


@dataclass
class Product:
    """Represents a product in the inventory."""
    
    id: Optional[int] = None
    barcode: str = ""
    code: str = ""
    name: str = ""
    price: float = 0.0
    cost: float = 0.0
    stock_quantity: int = 0
    low_stock_threshold: int = 10
    category: str = ""
    active: bool = True
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    
    def __post_init__(self):
        """Validate product data after initialization."""
        if not self.barcode and not self.code:
            raise ValueError("Product must have either barcode or code")
        if self.price < 0:
            raise ValueError("Price cannot be negative")
        if self.stock_quantity < 0:
            raise ValueError("Stock quantity cannot be negative")
    
    @property
    def is_low_stock(self) -> bool:
        """Check if product is below low stock threshold."""
        return self.stock_quantity <= self.low_stock_threshold
    
    @property
    def margin(self) -> float:
        """Calculate profit margin."""
        if self.price == 0:
            return 0.0
        return ((self.price - self.cost) / self.price) * 100
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert product to dictionary."""
        return {
            'id': self.id,
            'barcode': self.barcode,
            'code': self.code,
            'name': self.name,
            'price': self.price,
            'cost': self.cost,
            'stock_quantity': self.stock_quantity,
            'low_stock_threshold': self.low_stock_threshold,
            'category': self.category,
            'active': self.active,
            'is_low_stock': self.is_low_stock
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Product':
        """Create product from dictionary."""
        return cls(
            id=data.get('id'),
            barcode=data.get('barcode', ''),
            code=data.get('code', ''),
            name=data.get('name', ''),
            price=data.get('price', 0.0),
            cost=data.get('cost', 0.0),
            stock_quantity=data.get('stock_quantity', 0),
            low_stock_threshold=data.get('low_stock_threshold', 10),
            category=data.get('category', ''),
            active=bool(data.get('active', True)),
            created_at=data.get('created_at'),
            updated_at=data.get('updated_at')
        )
    
    def __str__(self) -> str:
        """String representation of product."""
        return f"{self.name} ({self.code}) - ${self.price:.2f}"
    
    def __repr__(self) -> str:
        """Detailed string representation."""
        return (f"Product(id={self.id}, barcode={self.barcode}, "
                f"code={self.code}, name={self.name}, "
                f"price={self.price}, stock={self.stock_quantity})")
