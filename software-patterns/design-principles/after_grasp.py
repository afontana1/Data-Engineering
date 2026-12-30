"""
after_grasp.py

A GRASP-oriented rewrite of the same order system.

GRASP improvements shown:
- Information Expert: OrderLine knows its line total; Order knows its subtotal/total
- Creator: Order creates and owns its OrderLine objects
- Controller: CheckoutController handles the system event and delegates
- Low Coupling: Controller delegates to payment, repository, notifier
- High Cohesion: Each class has a focused responsibility
- Pure Fabrication: Repository and notifier are fabricated service objects
- Indirection: PaymentGateway separates checkout flow from the payment provider
- Protected Variations / Polymorphism: Payment implementations can vary behind a stable API
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from abc import ABC, abstractmethod


# --------------------------------
# Domain layer
# --------------------------------

@dataclass
class OrderLine:
    product_name: str
    quantity: int
    unit_price: float

    def validate(self) -> None:
        if self.quantity <= 0:
            raise ValueError("Quantity must be positive")
        if self.unit_price < 0:
            raise ValueError("Unit price cannot be negative")

    def line_total(self) -> float:
        return self.quantity * self.unit_price


@dataclass
class Order:
    order_id: str
    customer_email: str
    lines: list[OrderLine] = field(default_factory=list)

    def add_line(self, product_name: str, quantity: int, unit_price: float) -> None:
        # Creator: Order creates the OrderLine it will contain
        self.lines.append(OrderLine(product_name, quantity, unit_price))

    def validate(self) -> None:
        if not self.order_id:
            raise ValueError("Order ID is required")
        if "@" not in self.customer_email:
            raise ValueError("Invalid email")
        if not self.lines:
            raise ValueError("Order must contain at least one item")

        for line in self.lines:
            line.validate()

    def subtotal(self) -> float:
        # Information Expert: Order knows its lines, so it computes subtotal
        return sum(line.line_total() for line in self.lines)

    def tax(self) -> float:
        return self.subtotal() * 0.10

    def total(self) -> float:
        return self.subtotal() + self.tax()


# --------------------------------
# Pure Fabrication / Indirection
# --------------------------------

class PaymentGateway(ABC):
    @abstractmethod
    def charge(self, card_number: str, amount: float) -> None:
        pass


class StripePaymentGateway(PaymentGateway):
    def charge(self, card_number: str, amount: float) -> None:
        if len(card_number) < 4:
            raise ValueError("Invalid card number")
        print(f"[Stripe] Charging card ending in {card_number[-4:]} for ${amount:.2f}")


class OrderRepository:
    def save(self, order: Order) -> None:
        created_at = datetime.utcnow().isoformat()
        print(
            f"[SQLite] INSERT order_id={order.order_id}, email={order.customer_email}, "
            f"total={order.total():.2f}, created_at={created_at}"
        )


class EmailNotifier:
    def send_order_confirmation(self, order: Order) -> None:
        print(
            f"[SMTP] Sent email to {order.customer_email}: "
            f"Your order {order.order_id} total is ${order.total():.2f}"
        )


# --------------------------------
# Controller
# --------------------------------

class CheckoutController:
    """
    GRASP Controller:
    Receives the system event (submit_order) and coordinates collaborators.
    It does not own detailed business rules.
    """

    def __init__(
        self,
        payment_gateway: PaymentGateway,
        repository: OrderRepository,
        notifier: EmailNotifier,
    ):
        self.payment_gateway = payment_gateway
        self.repository = repository
        self.notifier = notifier

    def submit_order(self, order_data: dict) -> None:
        order = Order(
            order_id=order_data["order_id"],
            customer_email=order_data["customer_email"],
        )

        for item in order_data["items"]:
            order.add_line(
                product_name=item["product_name"],
                quantity=item["quantity"],
                unit_price=item["unit_price"],
            )

        order.validate()
        total = order.total()

        self.payment_gateway.charge(order_data["card_number"], total)
        self.repository.save(order)
        self.notifier.send_order_confirmation(order)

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

    controller = CheckoutController(
        payment_gateway=StripePaymentGateway(),
        repository=OrderRepository(),
        notifier=EmailNotifier(),
    )

    controller.submit_order(order_payload)
