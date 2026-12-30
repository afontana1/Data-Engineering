"""
with_solid.py

A SOLID-based rewrite of the same order processing system.

SOLID improvements shown:
- SRP: separate validation, pricing, payment, persistence, notification
- OCP: new discount policies or payment/notification implementations can be added without editing core workflow
- LSP: interchangeable implementations follow stable contracts
- ISP: focused interfaces instead of a single "do everything" dependency
- DIP: OrderService depends on abstractions, not concrete infrastructure details
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime


# -----------------------------
# Domain model
# -----------------------------

@dataclass
class Order:
    order_id: str
    customer_email: str
    amount: float


# -----------------------------
# Validation
# -----------------------------

class OrderValidator:
    def validate(self, order: Order) -> None:
        if not order.order_id:
            raise ValueError("Order ID is required")
        if "@" not in order.customer_email:
            raise ValueError("Invalid email")
        if order.amount <= 0:
            raise ValueError("Amount must be positive")


# -----------------------------
# Discount abstraction (OCP)
# -----------------------------

class DiscountPolicy(ABC):
    @abstractmethod
    def apply_discount(self, amount: float) -> float:
        """Return the final discounted amount."""


class NoDiscount(DiscountPolicy):
    def apply_discount(self, amount: float) -> float:
        return amount


class VipDiscount(DiscountPolicy):
    def apply_discount(self, amount: float) -> float:
        return amount * 0.80


class EmployeeDiscount(DiscountPolicy):
    def apply_discount(self, amount: float) -> float:
        return amount * 0.70


# -----------------------------
# Payment abstraction (DIP/ISP)
# -----------------------------

class PaymentProcessor(ABC):
    @abstractmethod
    def charge(self, amount: float) -> None:
        pass


class StripeCardProcessor(PaymentProcessor):
    def __init__(self, card_number: str):
        self.card_number = card_number

    def charge(self, amount: float) -> None:
        if len(self.card_number) < 4:
            raise ValueError("Card number is invalid")
        print(f"[Stripe] Charging card ending in {self.card_number[-4:]} for ${amount:.2f}")


class FakePaymentProcessor(PaymentProcessor):
    """Useful for tests."""
    def charge(self, amount: float) -> None:
        print(f"[FakePayment] Pretending to charge ${amount:.2f}")


# -----------------------------
# Persistence abstraction (DIP)
# -----------------------------

class OrderRepository(ABC):
    @abstractmethod
    def save(self, order: Order, original_amount: float, final_amount: float) -> None:
        pass


class SqliteOrderRepository(OrderRepository):
    def __init__(self, database_file: str):
        self.database_file = database_file

    def save(self, order: Order, original_amount: float, final_amount: float) -> None:
        discount = original_amount - final_amount
        timestamp = datetime.utcnow().isoformat()
        print(
            f"[SQLite:{self.database_file}] INSERT order_id={order.order_id}, "
            f"email={order.customer_email}, base={original_amount:.2f}, "
            f"discount={discount:.2f}, final={final_amount:.2f}, created_at={timestamp}"
        )


class InMemoryOrderRepository(OrderRepository):
    def __init__(self):
        self.records = []

    def save(self, order: Order, original_amount: float, final_amount: float) -> None:
        self.records.append(
            {
                "order_id": order.order_id,
                "email": order.customer_email,
                "base": original_amount,
                "final": final_amount,
            }
        )
        print(f"[InMemoryRepo] Saved order {order.order_id}")


# -----------------------------
# Notification abstraction (ISP/DIP)
# -----------------------------

class NotificationService(ABC):
    @abstractmethod
    def send(self, destination: str, message: str) -> None:
        pass


class EmailNotificationService(NotificationService):
    def send(self, destination: str, message: str) -> None:
        print(f"[SMTP] Sending email to {destination}: {message}")


class ConsoleNotificationService(NotificationService):
    def send(self, destination: str, message: str) -> None:
        print(f"[ConsoleNotification] To={destination} | {message}")


# -----------------------------
# Application service (SRP + DIP)
# -----------------------------

class OrderService:
    def __init__(
        self,
        validator: OrderValidator,
        discount_policy: DiscountPolicy,
        payment_processor: PaymentProcessor,
        repository: OrderRepository,
        notifier: NotificationService,
    ):
        self.validator = validator
        self.discount_policy = discount_policy
        self.payment_processor = payment_processor
        self.repository = repository
        self.notifier = notifier

    def process(self, order: Order) -> None:
        self.validator.validate(order)

        original_amount = order.amount
        final_amount = self.discount_policy.apply_discount(original_amount)

        self.payment_processor.charge(final_amount)
        self.repository.save(order, original_amount, final_amount)
        self.notifier.send(
            order.customer_email,
            f"Order {order.order_id} processed successfully. Charged: ${final_amount:.2f}"
        )

        print(f"[DONE] Order {order.order_id} complete.")


if __name__ == "__main__":
    order = Order(
        order_id="A1001",
        customer_email="alice@example.com",
        amount=120.00,
    )

    service = OrderService(
        validator=OrderValidator(),
        discount_policy=VipDiscount(),
        payment_processor=StripeCardProcessor("4111111111111111"),
        repository=SqliteOrderRepository("orders.db"),
        notifier=EmailNotificationService(),
    )

    service.process(order)
