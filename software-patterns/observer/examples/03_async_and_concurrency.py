import asyncio

from observer_core import AsyncIOSafeDeliveryPolicy, EventBus


class AsyncWorker:
    def __init__(self, name):
        self.name = name

    async def update(self, event):
        await asyncio.sleep(0.1)
        print(f"{self.name} handled {event.topic} {event.payload}")


async def main():
    # Limit concurrent handlers to 2.
    bus = EventBus(delivery_policy=AsyncIOSafeDeliveryPolicy(max_concurrency=2))

    for i in range(5):
        bus.subscribe("jobs.*", AsyncWorker(f"worker-{i}"))

    await bus.apublish("jobs.started", {"job_id": "abc"})


if __name__ == "__main__":
    asyncio.run(main())
