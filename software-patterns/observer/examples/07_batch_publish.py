from observer_core import EventBus, EventPublishRequest


class PrintObserver:
    def update(self, event):
        print(event.event_id, event.topic, event.payload)


def main():
    bus = EventBus()
    bus.subscribe("orders.*", PrintObserver())

    reports = bus.publish_many(
        [
            EventPublishRequest(
                topic="orders.created",
                payload=({"id": 1},),
                event_id="evt-1",
                correlation_id="corr-1",
            ),
            EventPublishRequest(
                topic="orders.cancelled",
                payload=({"id": 2},),
                event_id="evt-2",
                correlation_id="corr-1",
            ),
        ]
    )

    print("Batch reports:", len(reports))
    for report in reports:
        print(report.topic, report.event_id, report.failed_handlers)


if __name__ == "__main__":
    main()
