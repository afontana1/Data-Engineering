from observer_core import EventBus, SafeSynchronousDeliveryPolicy


class SometimesFailingObserver:
    def __init__(self):
        self.fail = True

    def update(self, event):
        if self.fail:
            raise RuntimeError("downstream unavailable")
        print("Processed:", event.payload)


def main():
    bus = EventBus(delivery_policy=SafeSynchronousDeliveryPolicy())
    obs = SometimesFailingObserver()
    bus.subscribe("notifications.send", obs)

    bus.publish("notifications.send", {"to": "user@example.com"})
    print("DLQ size after failure:", len(bus.dead_letters))

    obs.fail = False
    replayed = bus.replay_dead_letters(topic="notifications.send")
    print("Replayed:", replayed)
    print("DLQ size now:", len(bus.dead_letters))


if __name__ == "__main__":
    main()
