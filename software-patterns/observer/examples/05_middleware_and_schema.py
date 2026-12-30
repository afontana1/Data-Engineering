from observer_core import EventBus, EventMiddleware, TuplePayloadSchema


class AddSourceMiddleware(EventMiddleware):
    def before_publish(self, event):
        headers = dict(event.headers)
        headers["source"] = "example-script"
        return type(event)(
            topic=event.topic,
            payload=event.payload,
            event_id=event.event_id,
            occurred_at_epoch_seconds=event.occurred_at_epoch_seconds,
            correlation_id=event.correlation_id,
            source=event.source,
            headers=headers,
        )


class PrintObserver:
    def update(self, event):
        print("Headers:", event.headers, "Payload:", event.payload)


def main():
    bus = EventBus(middlewares=[AddSourceMiddleware()])

    # Require payload of (int, str)
    bus.register_schema("inventory.updated", TuplePayloadSchema(int, str))
    bus.subscribe("inventory.updated", PrintObserver())

    bus.publish("inventory.updated", 101, "in-stock")


if __name__ == "__main__":
    main()
