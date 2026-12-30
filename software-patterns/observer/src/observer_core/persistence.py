"""Persistence and replay adapters for topic events."""

from __future__ import annotations

import json
import sqlite3
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Iterable

try:  # pragma: no cover - import style depends on execution context
    from .events import TopicEvent
    from .middleware import EventMiddleware
except ImportError:  # pragma: no cover
    from events import TopicEvent
    from middleware import EventMiddleware


class EventStore(ABC):
    """Storage contract for persisted events."""

    @abstractmethod
    def append(self, event: TopicEvent) -> None:
        pass

    @abstractmethod
    def list_events(
        self, *, topic: str | None = None, limit: int | None = None
    ) -> list[TopicEvent]:
        pass

    @abstractmethod
    def clear(self) -> None:
        pass


class InMemoryEventStore(EventStore):
    """In-memory event store useful for tests/small deployments."""

    def __init__(self):
        self._events: list[TopicEvent] = []

    def append(self, event: TopicEvent) -> None:
        self._events.append(event)

    def list_events(
        self, *, topic: str | None = None, limit: int | None = None
    ) -> list[TopicEvent]:
        events = self._events
        if topic is not None:
            events = [event for event in events if event.topic == topic]
        if limit is not None:
            events = events[:limit]
        return list(events)

    def clear(self) -> None:
        self._events.clear()


class SQLiteEventStore(EventStore):
    """SQLite-backed event store for durable local persistence."""

    def __init__(self, db_path: str):
        self._db_path = str(Path(db_path))
        self._ensure_schema()

    def append(self, event: TopicEvent) -> None:
        with sqlite3.connect(self._db_path) as conn:
            conn.execute(
                """
                INSERT INTO events (
                    topic, payload_json, event_id, occurred_at_epoch_seconds,
                    correlation_id, source, headers_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    event.topic,
                    json.dumps(event.payload),
                    event.event_id,
                    event.occurred_at_epoch_seconds,
                    event.correlation_id,
                    event.source,
                    json.dumps(event.headers),
                ),
            )
            conn.commit()

    def list_events(
        self, *, topic: str | None = None, limit: int | None = None
    ) -> list[TopicEvent]:
        query = """
            SELECT topic, payload_json, event_id, occurred_at_epoch_seconds,
                   correlation_id, source, headers_json
            FROM events
        """
        params: list[object] = []
        if topic is not None:
            query += " WHERE topic = ?"
            params.append(topic)
        query += " ORDER BY id ASC"
        if limit is not None:
            query += " LIMIT ?"
            params.append(limit)

        with sqlite3.connect(self._db_path) as conn:
            rows = conn.execute(query, params).fetchall()

        return [
            TopicEvent(
                topic=row[0],
                payload=tuple(json.loads(row[1])),
                event_id=row[2],
                occurred_at_epoch_seconds=row[3],
                correlation_id=row[4],
                source=row[5],
                headers=dict(json.loads(row[6])),
            )
            for row in rows
        ]

    def clear(self) -> None:
        with sqlite3.connect(self._db_path) as conn:
            conn.execute("DELETE FROM events")
            conn.commit()

    def _ensure_schema(self) -> None:
        with sqlite3.connect(self._db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    topic TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    event_id TEXT NOT NULL,
                    occurred_at_epoch_seconds REAL NOT NULL,
                    correlation_id TEXT,
                    source TEXT,
                    headers_json TEXT NOT NULL
                )
                """
            )
            conn.commit()


class EventStoreMiddleware(EventMiddleware):
    """Persists each published event into an EventStore."""

    def __init__(self, store: EventStore):
        self.store = store

    def after_publish(
        self,
        event: TopicEvent,
        *,
        failed_handlers: int,
        latency_seconds: float,
    ) -> None:
        del failed_handlers, latency_seconds
        self.store.append(event)


def replay_from_store(
    bus,
    store: EventStore,
    *,
    topic: str | None = None,
    limit: int | None = None,
    clear_replayed: bool = False,
) -> int:
    """Replay persisted events back into a bus instance."""

    events: Iterable[TopicEvent] = store.list_events(topic=topic, limit=limit)
    count = 0
    for event in events:
        bus.publish(
            event.topic,
            *event.payload,
            event_id=event.event_id,
            occurred_at_epoch_seconds=event.occurred_at_epoch_seconds,
            correlation_id=event.correlation_id,
            source=event.source,
            headers=event.headers,
        )
        count += 1
    if clear_replayed:
        store.clear()
    return count
