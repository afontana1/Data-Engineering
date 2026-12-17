# 13 — System design interview and architecture practice

[Course index](../README.md) · [Previous: Cost optimization](../12-Cost-Optimization/README.md)

This chapter brings the concepts together into complete system design problems. A strong data engineering design starts with an ambiguous business need and narrows it into verifiable requirements, data contracts, a recoverable architecture and a credible operating model. Interviews evaluate your ability to reason through those decisions — not how many AWS service names you can fit on a whiteboard.

## 1. A repeatable interview framework

Start by clarifying the consumer and the decision. “Design a real-time e-commerce analytics platform” could mean a card authorization signal under a second, a recent operational dashboard within one minute, or executive reporting every hour. Ask what data must be represented, which metrics are authoritative, historical and retention needs, peak scale, latency, concurrency, security boundaries, acceptable data loss and recovery time.

Separate functional requirements (collect events, generate revenue metrics, support history) from nonfunctional commitments (95% visible within one minute, no published data loss under specified failures, recover within two hours, tenant isolation). If numbers are missing, propose assumptions and ask whether they fit. Explicitly bound scope: analytics is distinct from serving the transactional application's own writes.

```mermaid
flowchart TD
    A["Clarify consumers and business semantics"] --> B["Set requirements and SLOs"]
    B --> C["Estimate rate, volume, peak and retention"]
    C --> D["Identify sources, grain, keys and time"]
    D --> E["Choose ingest, storage, processing and serving"]
    E --> F["Walk one record and its correction"]
    F --> G["Walk failures, replay and backfill"]
    G --> H["Quality, security, observability, cost"]
    H --> I["Compare alternatives and state trade-offs"]
```

Draw the minimum architecture that satisfies requirements. Explain how each arrow works: what triggers the transfer, what data contract travels, whether it is durable, where progress lives, and what happens if the next stage is unavailable. Walk one ordinary record and one late or corrected record through the design. Then explain failure recovery, validating outputs and safe retries.

## 2. Estimation from first principles

Average events per second equals daily event count divided by 86,400. Multiply by average serialized bytes for payload throughput; account for peak-to-average ratio, protocol overhead, compression, replication and skew based on actual benchmarks. Storage depends on retention and representation.

Example: 120 million events/day at 1 KB each means about 1,389 events/sec on average, 120 GB/day and 13,889 events/sec at 10x peak. Seven days' payload retention is 840 GB; three-way broker replication implies roughly 2.52 TB before compression and overhead. A 90-day raw archive is 10.8 TB before compression, metadata, replication and policy changes. Separate source-event sizes from warehouse row sizes.

A job processing 500 GB in two hours needs roughly 69 MB/sec average end-to-end throughput. If extraction and publication consume half the window, transformation needs roughly twice that rate. Parallelism is limited by source capacity, partitions, skew, sink write capacity and quotas. Avoid extrapolating broker or worker capacity from abstract events/sec alone; specify how to benchmark a representative workload.

RPO and RTO are not synonymous with freshness. A pipeline can be 30 minutes behind while retaining all inputs for replay (small recoverable loss), or appear fresh while silently losing events (poor correctness). Size the replay horizon and catch-up throughput. If recovery capacity is 30,000 events/sec while new traffic is 20,000/sec, a backlog of 18 million needs about 30 minutes of catch-up after recovery.

## 3. Example design: retail analytics end to end

The retailer requires minute-level clickstream trends, hourly inventory/order status analytics and daily reconciled finance metrics. A low-latency alert may use a stream while finalized finance uses batch. Customer/order CDC captures committed updates and deletes; event collection distinguishes client event time from ingestion time. Persist source-faithful bronze data and use versioned tables for silver current-state and history. Build gold products at declared grains, using dimension versions as of each fact's event time.

```mermaid
flowchart LR
    DB["Orders and payments DB"] --> CDC["CDC capture"]
    WEB["Web and mobile events"] --> LOG["Partitioned event log"]
    CDC --> LOG
    API["Supplier and settlement files"] --> B["Batch ingest"]
    LOG --> RAW["Bronze archive"]
    B --> RAW
    LOG --> ST["Streaming transformations"]
    RAW --> ETL["Batch transforms / reconciliation"]
    ST --> LIVE["Live metrics and operational serving"]
    ST --> SIL["Silver canonical tables"]
    ETL --> SIL
    SIL --> GOLD["Order-line, payment and inventory facts"]
    GOLD --> WH["Warehouse / BI metrics"]
    GOV["Contracts, access, orchestration, monitoring, cost"] -.-> RAW
    GOV -.-> SIL
    GOV -.-> WH
```

An order update is keyed and versioned through CDC; the target applies only the newest valid source version. Click events have stable IDs and are deduplicated within a declared horizon in the live view. Late events enter the raw archive and can revise finalized historical metrics through reconciliation. Payment and order-line facts remain separate to avoid fan-out when partial settlements are present. A daily report is published atomically only after expected source files arrive and financial totals reconcile.

If the batch fails before publication, users see the last valid version with appropriate freshness status. If a stream writer commits but fails before checkpoint advancement, the sink's idempotency/transaction protocol protects against duplicate effects. If a connector loses access to its log, recover from retained data or rebuild the replica and explicitly assess any historical gap. Design owner and data-product SLO alerts, least-privilege identities, restricted raw access and change contracts.

## 4. How to explain technology choices

| Decision | Good reasoning |
|---|---|
| Batch vs stream | Consumer needs, event-time semantics, cost and failure/replay complexity |
| Lake vs warehouse | Raw fidelity and flexible processing versus governed analytical serving; may coexist |
| Kafka vs managed alternatives | Replay, key ordering, ecosystem, throughput, operational responsibility, retention |
| Spark vs SQL engine | Data volume, transformations, storage integration, team skill and measured cost |
| Full extract vs CDC | Source impact, deletes/history, initial snapshot and recovery |
| Orchestrator vs event/state machine | Logical intervals, dependencies, backfills, integration and operation |
| Shared vs isolated tenant resources | Data isolation, noisy neighbors, risk, cost and operational scale |

Do not say that one service is “better” in the abstract. State the requirement causing the choice and what you give up. Discuss at least one simpler design that would be sufficient at lower scale. A good architecture evolves as requirements change instead of introducing unnecessary stream processing, table formats and orchestration for every small dataset.

## 5. Eight case studies

Each case study is a standalone problem with an architecture, numerical assumptions, deeper design reasoning, failure scenarios and interview questions. All diagrams are embedded in Markdown; no separate diagram files are required. Use the linked chapters to revisit concepts you cannot yet defend.

| Case study | Primary architectural challenge |
|---|---|
| [01 — Banking data platform](case-studies/01-Banking-Data-Platform.md) | Reconciled accounting and risk datasets, controlled access, audit and recovery |
| [02 — Clickstream analytics](case-studies/02-Clickstream-Analytics.md) | High-volume events, session windows, late/duplicate events and live vs finalized metrics |
| [03 — E-commerce analytics](case-studies/03-Ecommerce-Analytics.md) | Fact grain, conformed dimensions, returns, financial semantics and serving |
| [04 — CDC replication](case-studies/04-CDC-Pipeline.md) | Snapshot/log handoff, versioned merge, deletes and recovery from gaps |
| [05 — Real-time streaming](case-studies/05-Real-Time-Streaming.md) | Delivery guarantees, backpressure, state and low-latency sinks |
| [06 — Healthcare analytics](case-studies/06-Healthcare-Platform.md) | Restricted information, patient identity, event history and governed access |
| [07 — IoT analytics](case-studies/07-IoT-Analytics.md) | Device telemetry, offline arrivals, key distribution and stateful windows |
| [08 — Multi-tenant analytics](case-studies/08-Multi-Tenant-Analytics.md) | Tenant identity enforcement, resource isolation and cost attribution |

Explore the [case study study guide](case-studies/README.md) for comparison and exercises rather than reading each problem as an interchangeable cloud architecture.

## 6. Interview practice library

Use the [interview practice guide](interview/README.md) for deep technical and scenario drills. Specific collections:

- [SQL](interview/sql-interview-questions.md): joins, window functions, grain, aggregation and query planning.
- [PySpark](interview/pyspark-interview-questions.md): lazy evaluation, shuffles, skew, partitions, execution and tuning.
- [AWS](interview/aws-interview-questions.md): service roles, trade-offs and operational concerns.
- [Scenario-based questions](interview/scenario-based-questions.md): diagnose incidents and explain a reliable recovery.
- [System design](interview/system-design-interview.md): rehearse the process for an ambiguous problem.

The [system design template](system-design-template.md) provides a reusable design document; the [roadmap](ROADMAP.md), [cheatsheet](CHEATSHEET.md), [comparison guide](interview-cheatsheet.md) and [resources](RESOURCES.md) support revision. Cheatsheets are intentionally condensed and should be used after understanding the chapters.

## 7. Design review rubric

A review should challenge more than technology selection. Can another engineer explain the grain and business time semantics? Does a sequence of source updates reach the target in the correct order? What happens after a partial commit, duplicate message, missing partition or incompatible schema? Can the system prove completeness, reconcile totals and restore a trusted version? Does each workload identity have appropriately scoped access? Have sustained and peak volumes, retention, headroom, and operating trade-offs been estimated?

Evaluate yourself on specificity, correctness, resilience, scalability, security, observability and economics. A design that draws eight services but cannot explain a retry is incomplete. A simpler design with clear contracts, recovery and measured capacity is often stronger.

## 8. Capstone exercise

Choose one case study. Spend ten minutes writing business and nonfunctional requirements. Estimate average/peak rate, daily storage, retention and replay capacity. Draw the initial architecture and model at least two fact/dimension or event/state tables. Walk an ordinary record, a late record, a delete and a duplicate through the flow. Add a failure at the source, processor and sink. Design quality gates, security boundaries, alerts and cost model. Then revise the architecture for 10x growth and for a drastically lower scale.

A useful final deliverable is a short design document, a data model, the architecture diagram, a pipeline state/commit protocol, a runbook and explicit trade-offs. Use the [template](system-design-template.md) to record decisions, and ask a peer to challenge your assumptions without giving you a predetermined answer.
