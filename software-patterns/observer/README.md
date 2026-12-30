# observer-core

`observer-core` is a lightweight observer/event bus toolkit for Python.

Highlights:

- topic-based subscriptions with per-subscriber predicates
- deterministic priority ordering
- sync and asyncio dispatch policies
- retry/backoff strategies for transient handler failures
- bounded async concurrency for I/O-bound observers
- middleware hooks and per-topic schema validation
- subscription handles for ergonomic unsubscribe
- batch publishing with per-event delivery reports
- built-in logging and Prometheus-style observability adapters
- in-memory and SQLite persistence + replay adapters
- typed topic facade (`TypedTopicBus`) and config-driven bus builder

## Installation

### 1. Create and activate a virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

macOS/Linux:

```bash
python -m venv .venv
source .venv/bin/activate
```

### 2. Install this package from source

From the project root:

```bash
python -m pip install -e .
```

For development dependencies (tests):

```bash
python -m pip install -e ".[dev]"
```

### 3. Verify installation

```bash
python -c "import observer_core; print(observer_core.__all__)"
```

## Minimal usage

```python
from observer_core import EventBus

class PrintObserver:
    def update(self, event):
        print(event.topic, event.payload)

bus = EventBus()
bus.subscribe("orders.created", PrintObserver())
bus.publish("orders.created", {"id": 1001})
```

## Documentation

- Public API contract: `docs/API.md`
- Compatibility and deprecation policy: `docs/COMPATIBILITY.md`
- Release history: `CHANGELOG.md`
