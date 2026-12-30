from observer_core import EventBus, MaxAttemptsRetryStrategy, SafeSynchronousDeliveryPolicy


class FlakyHandler:
    def __init__(self):
        self.calls = 0

    def update(self, event):
        self.calls += 1
        if self.calls < 3:
            raise RuntimeError("temporary failure")
        print("Succeeded on attempt 3")


def main():
    policy = SafeSynchronousDeliveryPolicy(
        retry_strategy=MaxAttemptsRetryStrategy(max_attempts=3, backoff_seconds=0.05)
    )
    bus = EventBus(delivery_policy=policy)
    bus.subscribe("payments.process", FlakyHandler())
    bus.publish("payments.process", {"payment_id": 123}, event_id="evt-123")

    report = bus.last_delivery_report
    print("Failed handlers:", report.failed_handlers)
    for result in report.handler_results:
        print(
            f"observer={result.observer} success={result.success} "
            f"attempts={result.attempts} retries={result.retries}"
        )


if __name__ == "__main__":
    main()
