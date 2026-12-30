from dataclasses import dataclass

from observer_core import EventBus, TypedTopicBus


@dataclass(frozen=True)
class OrderCreated:
    order_id: int
    amount: float


class TypedObserver:
    def update(self, event: OrderCreated):
        print(f"Typed event: id={event.order_id} amount={event.amount}")


def main():
    bus = EventBus()
    typed_bus = TypedTopicBus[OrderCreated](
        bus,
        "orders.created",
        encode=lambda e: (e.order_id, e.amount),
        decode=lambda te: OrderCreated(order_id=te.payload[0], amount=te.payload[1]),
    )

    typed_bus.subscribe(TypedObserver())
    typed_bus.publish(OrderCreated(order_id=42, amount=199.99))


if __name__ == "__main__":
    main()
