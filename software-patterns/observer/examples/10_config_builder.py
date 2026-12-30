import asyncio

from observer_core import EventBusConfig, build_event_bus


class PrintObserver:
    async def update(self, event):
        print("Config-built bus got:", event.topic, event.payload)


async def main():
    config = EventBusConfig(
        async_mode=True,
        retry_max_attempts=3,
        retry_backoff_seconds=0.01,
        max_concurrency=4,
        metrics_backend="prometheus",
        enable_logging_middleware=True,
    )
    bus = build_event_bus(config)
    bus.subscribe("jobs.*", PrintObserver())
    await bus.apublish("jobs.started", {"id": "j-1"})

    # Prometheus metrics are available if selected in config.
    metrics_hook = bus._metrics_hook
    if metrics_hook is not None and hasattr(metrics_hook, "render"):
        print(metrics_hook.render())


if __name__ == "__main__":
    asyncio.run(main())
