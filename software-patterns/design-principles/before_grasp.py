"""
before_grasp.py

A deliberately poor GRASP example of a small order system.

Problems intentionally included:
- UI/controller object does almost everything
- Domain objects are mostly dumb data holders
- Low cohesion and high coupling
- No clear Information Expert usage
- Object creation is handled in arbitrary places
- Business rules, persistence, payment, and notification are mixed together
"""

from dataclasses import dataclass
from datetime import datetime


@dataclass
class OrderLine:
    product_name: str
    quantity: int
    unit_price: float


@dataclass
class Order:
    order_id: str
    customer_email: str
    lines: list[OrderLine]


class CheckoutPage:
    """
    This class violates several GRASP principles by taking on nearly every responsibility.
    """

    def submit_order(self, order_data: dict) -> None:
        # Arbitrary object creation in the UI/controller
        lines = []
        for item in order_data["items"]:
            lines.append(OrderLine(item["product_name"], item["quantity"], item["unit_price"]))

        order = Order(
            order_id=order_data["order_id"],
            customer_email=order_data["customer_email"],
            lines=lines,
        )

        # Validation in the UI/controller
        if not order.order_id:
            raise ValueError("Order ID is required")
        if "@" not in order.customer_email:
            raise ValueError("Invalid email")
        if len(order.lines) == 0:
            raise ValueError("Order must contain at least one item")

        # Business logic in the UI/controller instead of the domain
        subtotal = 0.0
        for line in order.lines:
            if line.quantity <= 0:
                raise ValueError("Quantity must be positive")
            if line.unit_price < 0:
                raise ValueError("Unit price cannot be negative")
            subtotal += line.quantity * line.unit_price

        tax = subtotal * 0.10
        total = subtotal + tax

        # Payment logic mixed in
        card_number = order_data["card_number"]
        if len(card_number) < 4:
            raise ValueError("Invalid card number")
        print(f"[Stripe] Charging card ending in {card_number[-4:]} for ${total:.2f}")

        # Persistence mixed in
        created_at = datetime.utcnow().isoformat()
        print(
            f"[SQLite] INSERT order_id={order.order_id}, email={order.customer_email}, "
            f"total={total:.2f}, created_at={created_at}"
        )

        # Notification mixed in
        print(
            f"[SMTP] Sent email to {order.customer_email}: "
            f"Your order {order.order_id} total is ${total:.2f}"
        )

        print(f"[DONE] Checkout complete for order {order.order_id}")


if __name__ == "__main__":
    order_payload = {
        "order_id": "A1001",
        "customer_email": "alice@example.com",
        "card_number": "4111111111111111",
        "items": [
            {"product_name": "Keyboard", "quantity": 1, "unit_price": 80.0},
            {"product_name": "Mouse", "quantity": 2, "unit_price": 20.0},
        ],
    }

    page = CheckoutPage()
    page.submit_order(order_payload)
