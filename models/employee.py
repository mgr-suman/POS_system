"""
Employee model for POS System.
Handles employee data and authentication.
"""

from dataclasses import dataclass
from typing import Optional, Dict, Any
from enum import Enum


class Role(Enum):
    """Employee roles."""
    MANAGER = "manager"
    CASHIER = "cashier"
    ADMIN = "admin"


@dataclass
class Employee:
    """Represents an employee in the POS system."""
    
    id: Optional[int] = None
    username: str = ""
    password: str = ""
    name: str = ""
    role: str = "cashier"
    active: bool = True
    created_at: Optional[str] = None
    
    def __post_init__(self):
        """Validate employee data."""
        if not self.username:
            raise ValueError("Username is required")
        if not self.name:
            raise ValueError("Name is required")
    
    @property
    def is_manager(self) -> bool:
        """Check if employee has manager privileges."""
        return self.role in ["manager", "admin"]
    
    def verify_password(self, password: str) -> bool:
        """Verify employee password."""
        return self.password == password
    
    def can_process_refund(self) -> bool:
        """Check if employee can process refunds."""
        return self.is_manager
    
    def can_generate_reports(self) -> bool:
        """Check if employee can generate reports."""
        return self.is_manager
    
    def can_modify_products(self) -> bool:
        """Check if employee can modify products."""
        return self.is_manager
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert employee to dictionary (excluding password)."""
        return {
            'id': self.id,
            'username': self.username,
            'name': self.name,
            'role': self.role,
            'active': self.active,
            'created_at': self.created_at
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Employee':
        """Create employee from dictionary."""
        return cls(
            id=data.get('id'),
            username=data.get('username', ''),
            password=data.get('password', ''),
            name=data.get('name', ''),
            role=data.get('role', 'cashier'),
            active=bool(data.get('active', True)),
            created_at=data.get('created_at')
        )
    
    def __str__(self) -> str:
        """String representation of employee."""
        return f"{self.name} ({self.username}) - {self.role}"
    
    def __repr__(self) -> str:
        """Detailed string representation."""
        return (f"Employee(id={self.id}, username={self.username}, "
                f"name={self.name}, role={self.role})")
