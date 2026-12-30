from __future__ import annotations

from src.application.ports import PaymentGatewayPort


class FakePaymentGatewayAdapter(PaymentGatewayPort):
    def __init__(self) -> None:
        self.charges: list[tuple[str, int]] = []

    def charge(self, customer_id: str, amount_cents: int) -> str:
        self.charges.append((customer_id, amount_cents))
        return f'fake-payment-{len(self.charges)}'
