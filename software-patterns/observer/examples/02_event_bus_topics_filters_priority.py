from observer_core import EventBus


class PrintObserver:
    def __init__(self, label):
        self.label = label

    def update(self, event):
        print(f"{self.label}: topic={event.topic} payload={event.payload}")


def main():
    bus = EventBus()

    # Lower priority number runs first.
    bus.subscribe("orders.*", PrintObserver("priority-10"), priority=10)
    bus.subscribe("orders.*", PrintObserver("priority-20"), priority=20)

    # Predicate filter: only accept amount > 100.
    bus.subscribe(
        "orders.created",
        PrintObserver("high-value-only"),
        predicate=lambda e: e.payload[0]["amount"] > 100,
    )

    bus.publish("orders.created", {"id": 1, "amount": 50})
    bus.publish("orders.created", {"id": 2, "amount": 250})


if __name__ == "__main__":
    main()
