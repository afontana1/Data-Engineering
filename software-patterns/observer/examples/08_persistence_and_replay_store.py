from pathlib import Path

from observer_core import EventBus, EventStoreMiddleware, SQLiteEventStore, replay_from_store


class PrintObserver:
    def update(self, event):
        print("Received:", event.topic, event.payload)


def main():
    db_path = Path("examples/events.db")
    store = SQLiteEventStore(str(db_path))
    store.clear()

    writer_bus = EventBus(middlewares=[EventStoreMiddleware(store)])
    writer_bus.subscribe("audit.*", PrintObserver())
    writer_bus.publish("audit.login", {"user": "alice"})
    writer_bus.publish("audit.logout", {"user": "alice"})

    reader_bus = EventBus()
    reader_bus.subscribe("audit.*", PrintObserver())
    replayed = replay_from_store(reader_bus, store, topic="audit.login")
    print("Replayed from store:", replayed)


if __name__ == "__main__":
    main()
