"""
without_solid.py

A deliberately non-SOLID example of a small order processing system.

Problems intentionally included:
- One class has many responsibilities (validation, pricing, payment, persistence, notification)
- Hard-coded concrete dependencies
- Type checks / conditional behavior instead of polymorphism
- No clean interfaces for extension
- Business logic mixed with infrastructure details
"""

from dataclasses import dataclass
from datetime import datetime


@dataclass
class Order:
    order_id: str
    customer_email: str
    customer_type: str   # "regular", "vip", "employee"
    amount: float
    payment_method: str  # "card"
    card_number: str


class OrderProcessor:
    def __init__(self):
        self.database_file = "orders.db"  # hard-coded dependency

    def process_order(self, order: Order) -> None:
        # Validation
        if not order.order_id:
            raise ValueError("Order ID is required")
        if "@" not in order.customer_email:
            raise ValueError("Invalid email")
        if order.amount <= 0:
            raise ValueError("Amount must be positive")
        if order.payment_method != "card":
            raise ValueError("Only card payments are supported in this version")

        # Pricing / discount logic
        final_amount = order.amount
        if order.customer_type == "regular":
            discount = 0.0
        elif order.customer_type == "vip":
            discount = order.amount * 0.20
        elif order.customer_type == "employee":
            discount = order.amount * 0.30
        else:
            raise ValueError(f"Unknown customer type: {order.customer_type}")

        final_amount -= discount

        # Payment processing (hard-coded gateway)
        self._charge_card(order.card_number, final_amount)

        # Persistence (hard-coded storage approach)
        self._save_to_database(order, discount, final_amount)

        # Notification (hard-coded delivery mechanism)
        self._send_email(
            order.customer_email,
            f"Order {order.order_id} processed successfully. Charged: ${final_amount:.2f}"
        )

        print(f"[DONE] Order {order.order_id} complete.")

    def _charge_card(self, card_number: str, amount: float) -> None:
        if len(card_number) < 4:
            raise ValueError("Card number is invalid")

        print(f"[Stripe] Charging card ending in {card_number[-4:]} for ${amount:.2f}")

    def _save_to_database(self, order: Order, discount: float, final_amount: float) -> None:
        timestamp = datetime.utcnow().isoformat()
        # Simulate DB write
        print(
            f"[SQLite:{self.database_file}] INSERT order_id={order.order_id}, "
            f"email={order.customer_email}, base={order.amount:.2f}, "
            f"discount={discount:.2f}, final={final_amount:.2f}, created_at={timestamp}"
        )

    def _send_email(self, to_email: str, message: str) -> None:
        print(f"[SMTP] Sending email to {to_email}: {message}")


if __name__ == "__main__":
    order = Order(
        order_id="A1001",
        customer_email="alice@example.com",
        customer_type="vip",
        amount=120.00,
        payment_method="card",
        card_number="4111111111111111",
    )

    processor = OrderProcessor()
    processor.process_order(order)
