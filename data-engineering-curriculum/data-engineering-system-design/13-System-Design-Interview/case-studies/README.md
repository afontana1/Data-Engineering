# Case study architecture atlas and study guide

[System design chapter](../README.md) · [Course index](../../README.md)

The eight cases below are intentionally different. They share storage and processing patterns, but each has a primary design constraint that changes the solution. Read the linked detailed study and use its diagram as a starting point; the diagrams show the data path and key control boundaries, not a promise that all services are interchangeable. Select engines and cloud implementations only after you have understood the constraints.

## 01 — Banking data platform

[Full case study](01-Banking-Data-Platform.md)

```mermaid
flowchart LR
    A["Core banking and payment systems"] --> B["CDC / controlled batch extracts"]
    B --> R["Restricted raw archive"]
    S["Settlement files"] --> R
    R --> C["Validate and reconcile"]
    C --> D["Transaction, balance and settlement facts"]
    C --> Q["Restricted exceptions"]
    D --> W["Governed warehouse"]
    W --> F["Finance and risk reports"]
    A --> E["Approved low-latency feed"]
    E --> M["Monitoring signals"]
```

The focus is correctness and reproducibility at a defined accounting cutoff. Separate a near-real-time operational signal from finalized reporting.

## 02 — Clickstream analytics

[Full case study](02-Clickstream-Analytics.md)

```mermaid
flowchart LR
    A["Web / mobile collectors"] --> K["Kafka / event log"]
    K --> R["Durable raw event archive"]
    K --> P["Event-time stream processor"]
    P --> S["Windowed and session metrics"]
    S --> L["Live dashboard"]
    R --> B["Batch late-event reconciliation"]
    B --> W["Final daily analytics"]
    P --> Q["Invalid-event handling"]
```

The focus is event-time interpretation and explicitly provisional results.

## 03 — E-commerce analytics

[Full case study](03-Ecommerce-Analytics.md)

```mermaid
flowchart LR
    A["Orders, returns, payments, catalog"] --> B["Batch / CDC landing"]
    B --> S["Canonical and versioned tables"]
    S --> F["Order line fact"]
    S --> P["Payment and refund facts"]
    S --> D["Conformed dimensions"]
    F --> G["Reconciled sales marts"]
    P --> G
    D --> G
    G --> W["Warehouse / BI"]
```

The focus is measuring the right business process at the right grain, without fan-out.

## 04 — CDC replication

[Full case study](04-CDC-Pipeline.md)

```mermaid
flowchart LR
    A["Source database"] --> S["Consistent initial snapshot"]
    A --> L["Transaction log and position"]
    S --> C["CDC connector"]
    L --> C
    C --> K["Durable ordered changes"]
    K --> R["Raw change archive"]
    K --> M["Version-aware application"]
    M --> T["Current-state replica"]
    M --> H["Historical change table"]
    T --> W["Analytics"]
    H --> W
```

The focus is the transition from snapshot to log, stable ordering and recoverability.

## 05 — Real-time streaming platform

[Full case study](05-Real-Time-Streaming.md)

```mermaid
flowchart LR
    A["Transactional event producers"] --> L["Partitioned event log"]
    L --> P["Stateful processor"]
    L --> R["Raw replay archive"]
    P --> C["Checkpoint / state"]
    P --> S["Idempotent serving sink"]
    S --> U["Operations dashboard"]
    P --> O["Durable alert outbox"]
    O --> N["Notification worker"]
    R --> W["Historical reconciliation"]
```

The focus is throughput, lag, state, sink commit safety and idempotent alert delivery.

## 06 — Healthcare analytics

[Full case study](06-Healthcare-Platform.md)

```mermaid
flowchart LR
    A["Authorized clinical and operational feeds"] --> R["Restricted raw zone"]
    R --> V["Validate and reconcile changes"]
    V --> I["Restricted identity mapping"]
    V --> S["Versioned encounter and event facts"]
    I --> S
    S --> P["Purpose-limited projections"]
    P --> W["Governed analytics and approved reports"]
    G["Access policies, audit, lineage, retention"] -.-> R
    G -.-> S
    G -.-> W
```

The focus is restricted data stewardship and accurate historical relationships, not compliance claims.

## 07 — IoT analytics

[Full case study](07-IoT-Analytics.md)

```mermaid
flowchart LR
    A["Devices with local buffering"] --> G["Authenticated gateway"]
    G --> K["Partitioned telemetry log"]
    K --> R["Raw archive"]
    K --> P["Validate, dedup and window"]
    P --> C["Current device state"]
    P --> S["Time-series summaries"]
    P --> A2["Qualified operational alerts"]
    R --> B["Historical replay and corrections"]
    B --> S
```

The focus is unreliable device connections, device sequence, time and partition skew.

## 08 — Multi-tenant analytics

[Full case study](08-Multi-Tenant-Analytics.md)

```mermaid
flowchart LR
    A["Authenticated tenant producers"] --> I["Verify tenant context"]
    I --> R["Tenant-tagged raw / isolated zones"]
    R --> P["Scoped transformation workloads"]
    P --> S["Shared or dedicated tenant marts"]
    S --> G["Data-plane tenant access enforcement"]
    G --> U["Tenant dashboards"]
    X["Quotas, audit and tenant cost attribution"] -.-> I
    X -.-> P
    X -.-> G
```

The focus is a trustworthy isolation boundary at every resource, not a dashboard filter.

## How to compare your solutions

Keep the same evaluation criteria while changing the main constraint: grain, source authority, required history, freshness, replay, sink commit protocol, isolation, throughput and cost. For each case, write one expensive but simple alternative and one lower-cost alternative with a reduced SLO. Identify which design choices could be deferred at a tenth of the assumed data volume.

Finally, deliberately break each pipeline. A banking case should hold publication for unreconciled totals; a clickstream should revise or clearly finalize late events; a CDC system should detect a log gap; a tenant system should deny an unauthorized cross-tenant join. These experiments reveal whether your architecture is a production design or merely a diagram.
