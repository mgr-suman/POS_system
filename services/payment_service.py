"""
Payment Service - Handles payment processing.
Supports cash, credit/debit, and gift cards.
"""

from typing import Optional, Dict, Any, Tuple
from enum import Enum
from dataclasses import dataclass
import uuid


class PaymentMethod(Enum):
    """Supported payment methods."""
    CASH = "cash"
    CREDIT = "credit"
    DEBIT = "debit"
    GIFT_CARD = "gift_card"
    SPLIT = "split"


@dataclass
class PaymentResult:
    """Result of a payment transaction."""
    success: bool
    method: str
    reference: str
    amount: float
    change_given: float = 0.0
    message: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'success': self.success,
            'method': self.method,
            'reference': self.reference,
            'amount': self.amount,
            'change_given': self.change_given,
            'message': self.message
        }


@dataclass
class GiftCard:
    """Represents a gift card."""
    card_number: str
    balance: float
    original_amount: float
    is_active: bool = True


class PaymentService:
    """Service for processing payments."""
    
    def __init__(self, db_connection=None):
        """Initialize payment service."""
        self.db = db_connection
        self.gift_cards: Dict[str, GiftCard] = {}
        self._load_gift_cards()
    
    def _load_gift_cards(self) -> None:
        """Load gift cards from database if available."""
        if self.db:
            cursor = self.db.cursor()
            cursor.execute(
                """SELECT card_number, balance, original_amount, is_active 
                   FROM gift_cards"""
            )
            for row in cursor.fetchall():
                self.gift_cards[row['card_number']] = GiftCard(
                    card_number=row['card_number'],
                    balance=row['balance'],
                    original_amount=row['original_amount'],
                    is_active=bool(row['is_active'])
                )
    
    def process_cash_payment(self, total: float, amount_tendered: float) -> PaymentResult:
        """Process cash payment."""
        if amount_tendered < total:
            return PaymentResult(
                success=False,
                method="cash",
                reference="",
                amount=0,
                message=f"Insufficient payment. Total: ${total:.2f}, Received: ${amount_tendered:.2f}"
            )
        
        change = round(amount_tendered - total, 2)
        reference = f"CASH-{uuid.uuid4().hex[:8].upper()}"
        
        return PaymentResult(
            success=True,
            method="cash",
            reference=reference,
            amount=total,
            change_given=change,
            message=f"Payment approved. Change: ${change:.2f}"
        )
    
    def process_card_payment(self, total: float, card_last_four: str = "0000",
                            card_type: str = "credit") -> PaymentResult:
        """
        Process credit/debit card payment.
        In production, this would integrate with a payment gateway.
        """
        method = "credit" if card_type == "credit" else "debit"
        reference = f"CARD-{uuid.uuid4().hex[:8].upper()}"
        
        return PaymentResult(
            success=True,
            method=method,
            reference=reference,
            amount=total,
            message=f"{card_type.title()} card payment approved"
        )
    
    def validate_gift_card(self, card_number: str) -> Tuple[bool, float]:
        """Validate gift card and return balance."""
        if card_number not in self.gift_cards:
            return False, 0.0
        
        card = self.gift_cards[card_number]
        if not card.is_active:
            return False, 0.0
        
        return True, card.balance
    
    def process_gift_card_payment(self, total: float, card_number: str) -> PaymentResult:
        """Process gift card payment."""
        is_valid, balance = self.validate_gift_card(card_number)
        
        if not is_valid:
            return PaymentResult(
                success=False,
                method="gift_card",
                reference="",
                amount=0,
                message="Invalid or inactive gift card"
            )
        
        if balance < total:
            return PaymentResult(
                success=False,
                method="gift_card",
                reference="",
                amount=balance,
                message=f"Insufficient gift card balance. Card balance: ${balance:.2f}, Total: ${total:.2f}"
            )
        
        new_balance = round(balance - total, 2)
        self.gift_cards[card_number].balance = new_balance
        reference = f"GC-{card_number[-4:]}-{uuid.uuid4().hex[:6].upper()}"
        
        self._update_gift_card_balance(card_number, new_balance)
        
        return PaymentResult(
            success=True,
            method="gift_card",
            reference=reference,
            amount=total,
            message=f"Gift card payment approved. Remaining balance: ${new_balance:.2f}"
        )
    
    def _update_gift_card_balance(self, card_number: str, new_balance: float) -> None:
        """Update gift card balance in database."""
        if self.db:
            cursor = self.db.cursor()
            cursor.execute(
                "UPDATE gift_cards SET balance = ? WHERE card_number = ?",
                (new_balance, card_number)
            )
            self.db.commit()
    
    def create_gift_card(self, amount: float, card_number: Optional[str] = None) -> GiftCard:
        """Create a new gift card."""
        if amount <= 0:
            raise ValueError("Gift card amount must be positive")
        
        number = card_number or f"GC{uuid.uuid4().hex[:12].upper()}"
        card = GiftCard(
            card_number=number,
            balance=amount,
            original_amount=amount
        )
        
        self.gift_cards[number] = card
        
        if self.db:
            cursor = self.db.cursor()
            cursor.execute(
                """INSERT OR REPLACE INTO gift_cards (card_number, balance, original_amount, is_active)
                   VALUES (?, ?, ?, 1)""",
                (number, amount, amount)
            )
            self.db.commit()
        
        return card
    
    def refund_to_gift_card(self, amount: float, card_number: str) -> PaymentResult:
        """Refund amount to a gift card."""
        if card_number not in self.gift_cards:
            card = self.create_gift_card(amount, card_number)
            return PaymentResult(
                success=True,
                method="gift_card",
                reference=f"REF-GC-{card_number[-4:]}",
                amount=amount,
                message=f"Refund to new gift card: ${amount:.2f}"
            )
        
        card = self.gift_cards[card_number]
        new_balance = round(card.balance + amount, 2)
        card.balance = new_balance
        self._update_gift_card_balance(card_number, new_balance)
        
        return PaymentResult(
            success=True,
            method="gift_card",
            reference=f"REF-GC-{card_number[-4:]}",
            amount=amount,
            message=f"Refund to gift card. New balance: ${new_balance:.2f}"
        )
    
    def process_split_payment(self, total: float, 
                             payments: Dict[str, float]) -> Tuple[bool, str, Dict[str, PaymentResult]]:
        """
        Process split payment with multiple methods.
        payments = {'cash': 50.00, 'gift_card': 'GC123456', 'credit': 25.00}
        """
        total_paid = 0
        results = {}
        
        for method, amount in payments.items():
            if method == "cash":
                result = self.process_cash_payment(total - total_paid, amount)
            elif method == "gift_card":
                result = self.process_gift_card_payment(total - total_paid, amount)
            elif method in ("credit", "debit"):
                result = self.process_card_payment(total - total_paid)
            else:
                result = PaymentResult(
                    success=False, method=method, reference="", amount=0,
                    message=f"Unknown payment method: {method}"
                )
            
            results[method] = result
            if result.success:
                total_paid += result.amount
                
                if method == "cash":
                    total_paid -= result.change_given
        
        if abs(total_paid - total) < 0.01:
            return True, "Split payment completed", results
        else:
            return False, f"Split payment incomplete. Paid: ${total_paid:.2f}, Total: ${total:.2f}", results
    
    def get_payment_summary(self, results: Dict[str, PaymentResult]) -> Dict[str, Any]:
        """Get summary of payment results."""
        total = sum(r.amount for r in results.values() if r.success)
        change = sum(r.change_given for r in results.values())
        
        return {
            'total_paid': total,
            'change_given': change,
            'methods_used': list(results.keys()),
            'reference_numbers': [r.reference for r in results.values() if r.reference]
        }
    
    def format_payment_display(self, total: float, payment_type: str = "full") -> str:
        """Format payment information for display."""
        if payment_type == "cash":
            return f"Total: ${total:.2f}\nEnter cash amount:"
        elif payment_type == "card":
            return f"Total: ${total:.2f}\nCard payment - swipe/insert/tap"
        elif payment_type == "gift_card":
            return f"Total: ${total:.2f}\nEnter gift card number:"
        else:
            return f"Total Due: ${total:.2f}"
