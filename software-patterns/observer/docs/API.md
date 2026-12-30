# Public API

This document defines the supported public API for `observer-core` `0.x`.

## Stable imports

Import from package root whenever possible:

```python
from observer_core import (
    ALL_TOPICS,
    EventBus,
    InMemoryMetricsHook,
    Observer,
    SafeSynchronousDeliveryPolicy,
    AsyncIOSafeDeliveryPolicy,
    Subject,
)
```

## Core classes

- `Observer`: abstract observer base class with `update(...)`.
- `Subject`: one-to-many publisher (`subscribe`, `unsubscribe`, `publish`, `apublish`).
- `EventBus`: topic-based publisher (`subscribe(topic, ...)`, `unsubscribe(topic, ...)`, `publish`, `apublish`).
- `EventPublishRequest`: typed batch input for `publish_many` and `apublish_many`.
- `SubscriptionHandle`: token returned by `EventBus.subscribe(...)` with `unsubscribe()`.
- `SubjectSubscriptionHandle`: token returned by `Subject.subscribe(...)` with `unsubscribe()`.
- `DeliveryReport`: event-level summary of the latest dispatch.
- `DispatchOutcome`: policy-level structured outcome.
- `HandlerDeliveryResult`: per-handler success/failure, attempts, retries, latency, and error.
- `PrometheusMetricsHook`: renders Prometheus text metrics.
- `LoggingMiddleware`: stdlib logging integration for publish lifecycle.
- `EventStore`, `InMemoryEventStore`, `SQLiteEventStore`: persistence adapters.
- `EventStoreMiddleware`, `replay_from_store(...)`: store + replay utilities.
- `TypedTopicBus[T]`, `TypedObserver[T]`: typed facade over topic channels.
- `EventBusConfig`, `build_event_bus(...)`: config-driven bus builder.
- `DeliveryPolicy`: sync delivery strategy interface.
- `AsyncDeliveryPolicy`: async delivery strategy interface.
- `SynchronousDeliveryPolicy`: fail-fast sync dispatch.
- `SafeSynchronousDeliveryPolicy`: best-effort sync dispatch.
- `AsyncIOSafeDeliveryPolicy`: best-effort asyncio dispatch.
- `RetryStrategy`: retry/backoff strategy interface.
- `MaxAttemptsRetryStrategy`: retry strategy with configurable max attempts and fixed backoff.
- `EventMiddleware`: sync/async middleware hook base class.
- `EventSchema`: validation interface.
- `CallableSchema`: callable-backed schema adapter.
- `TuplePayloadSchema`: positional payload type validator.
- `MetricsHook`: metrics collection extension point.
- `InMemoryMetricsHook`: basic counter/latency metrics collector.
- `ValueChanged`: utility value transition event model.
- `TopicEvent`: topic event model used by `EventBus`.
- `ALL_TOPICS`: wildcard topic constant (`"*"`).

## Dispatch guarantees

- `EventBus` dispatch order is deterministic:
  - lower `priority` executes first.
  - ties resolve by subscription order.
- `AsyncIOSafeDeliveryPolicy(max_concurrency=N)` bounds concurrent in-flight observer handlers.
- `Subject` and `EventBus` use observer snapshots during dispatch so in-flight subscription mutations do not corrupt iteration.

## Error behavior

- Fail-fast policies raise immediately on observer error.
- Safe policies capture errors and expose them via `last_dispatch_errors`.
- Publishers expose structured last report via `last_delivery_report`.
- Safe policies can be configured with `RetryStrategy` for transient handler failures.
- `publish(...)` raises `TypeError` if an async delivery policy is configured; use `apublish(...)` instead.

## Schema and middleware

- Register per-topic schemas via `EventBus.register_schema(topic, schema)`.
- Add middleware via constructor (`middlewares=[...]`) or `add_middleware(...)`.
- `before_publish`/`abefore_publish` can transform the event before routing and validation.

## Batch publish

- `publish_many(requests, raise_on_error=False) -> tuple[DeliveryReport, ...]`
- `apublish_many(requests, raise_on_error=False) -> tuple[DeliveryReport, ...]`
- With `raise_on_error=False`, batch execution continues and collects per-event reports.
