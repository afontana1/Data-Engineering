# 04 — Real-time streaming architecture

[Course index](../README.md) · [Previous: Batch ETL](../03-Batch-ETL-Pipeline/README.md) · [Next: CDC](../05-CDC-Pipeline/README.md)

Streaming systems continuously process an unbounded flow of data. They are useful when the value of a signal declines quickly: clickstream dashboards, equipment alerts, transaction monitoring, and near-real-time inventory are typical examples. A lower freshness target creates new complexity: a stream never becomes complete in the same sense as a closed batch, and the system must make bounded decisions about event ordering, time, state and recovery.

## 1. Batch, micro-batch and continuous processing

Batch processes a finite input such as one business day. A micro-batch engine repeatedly processes small bounded ranges of an unbounded source, preserving progress between ranges. A per-event streaming engine may update output state on each event. They share many primitives, but differ in latency, scheduling, state management and available operators.

First ask which decision needs a newer result. A fraud feature might need seconds; executive revenue dashboards may tolerate an hour or a daily close. A streaming ingest layer can feed a batch analytical process. Do not require every downstream system to be real-time unless the business benefit justifies continuous compute, higher operational complexity and more nuanced correction semantics.

```mermaid
flowchart LR
    A["Applications and devices"] --> B["Producers"]
    B --> L["Partitioned durable event log"]
    L --> X["Raw archive consumer"]
    X --> BR["Bronze object storage"]
    L --> P["Stateful stream processor"]
    P --> C["Checkpoint and state"]
    P --> S["Real-time serving sink"]
    P --> T["Validated lake tables"]
    BR --> R["Batch reconciliation / replay"]
    R --> T
    S --> U["Alerts / live dashboards"]
    T --> W["Warehouse / historical analysis"]
```

## 2. The distributed event log

Kafka abstracts messages into topics consisting of ordered partitions. Producers choose a partition using a key or partitioning strategy. Brokers store partition logs; replicas provide fault tolerance under the configured replication, acknowledgments and leader election policies. Consumers read records by offset and control their own progress. Unlike a simple work queue where consumed messages may be removed, a retained log can allow independent consumers to replay data within its retention boundary.

Partitions provide both throughput and ordering scope. Kafka guarantees log ordering within a partition, not global ordering across a topic. Keying events by `order_id` routes related records to a partition under a stable partitioning policy. This enables per-order sequences but can create hot partitions if one key generates excessive traffic. Increasing partition counts may change key assignment, so plan ordering continuity when repartitioning.

A consumer group distributes partitions among workers. In the common model, each partition has at most one active consumer in a group at a time; a group with more consumers than partitions cannot gain source-read parallelism from the extra consumers. Other groups can read independently for separate use cases. Consumer rebalances reassign partitions and may briefly interrupt processing; checkpoint/progress handling must remain correct.

## 3. Event design and schema contracts

A useful event contains more than a JSON payload. Include an event ID (stable across retries), entity key, event type, occurrence timestamp, schema version and source identity. If causal order matters, include an authoritative source sequence or version. An event written by a mobile client with local clock time may be skewed. Keep server ingestion time separately.

```json
{
  "event_id": "evt-102947",
  "event_type": "order_status_changed",
  "entity_id": "order-58",
  "entity_version": 3,
  "event_time": "2026-01-05T12:01:07Z",
  "schema_version": 2,
  "payload": {"status": "shipped"}
}
```

A schema registry or equivalent versioned contract provides structure and compatibility rules. Adding optional fields is generally less disruptive than changing field meaning or type; actual compatibility depends on serialization and reader/writer schemas. Consumers should decide whether to reject, quarantine, or safely default unknown fields. Avoid publishing unnecessary personal data into long-retention topics.

## 4. Delivery semantics and the end-to-end problem

At-most-once processing allows loss but does not retry effects. At-least-once processing retries until successful under specified failures, so duplicates can occur. Exactly-once effects require each logical input to change a specified output once, under a defined failure model. This is a property of the complete processing boundary, not a magic switch on the broker.

Consider a consumer that reads offset 120, writes a payment update, then commits offset 121. If it crashes after writing but before committing, offset 120 will be read again. The output must recognize the event or apply an idempotent update. If it commits before writing and crashes, that event is lost to this consumer. A transactional read/process/write arrangement, supported sink commit protocol, or deduplication by durable identifiers can provide stronger semantics.

```mermaid
sequenceDiagram
    participant L as Event log
    participant P as Processor
    participant T as Output store
    participant C as Progress store
    L->>P: Read offset 120
    P->>T: Write event E with stable ID
    T-->>P: Commit succeeds
    Note over P: Crash before saving progress
    L->>P: Replay offset 120
    P->>T: Apply E again
    T-->>P: Already applied or safe upsert
    P->>C: Record committed progress
```

Spark Structured Streaming commonly models inputs as an incremental table and runs repeated micro-batches. Checkpoints store query progress and, for stateful operators, recoverable state information. Recovery depends on the specific source, sink, operation and configuration. An arbitrary HTTP call inside a processing callback is not automatically exactly once. External alerts/payments need their own durable idempotency protocol. Avoid coupling irreversible business actions directly to replayable analytics without protection.

## 5. Event time, processing time and windows

Event time is when the event actually occurred. Processing time is when the computation handles it. Ingestion time records arrival at the platform. A click at 12:01 may arrive at 12:08 after a disconnected user reconnects. If a dashboard groups by processing time, it counts that click in the wrong business window.

A tumbling window divides time into non-overlapping intervals such as five-minute bins. A sliding window computes overlapping summaries, for example the previous ten minutes every minute. A session window groups related events separated by less than an inactivity threshold; a late event may bridge two previously separate sessions. Window state must be scoped by key and expired intentionally.

```mermaid
flowchart LR
    A["12:00–12:05 window"] --> B["12:05–12:10 window"]
    C["Event at 12:03"] -->|Arrives 12:04| A
    D["Event at 12:04"] -->|Arrives 12:09| A
    E["Event at 12:06"] --> B
    W["Event-time watermark advances"] -.-> A
```

The diagram illustrates that the late event belongs to the first window even though it arrives during the second. A watermark bounds how long an engine waits for late data or retains state; it is a progress estimate, not proof that no earlier event will ever arrive. In Spark, the event-time watermark is derived from observed event time and a configured delay; details vary with query and multiple inputs. A stuck or sparse stream can behave differently from a rapidly advancing one.

A five-minute delay may capture most ordinary mobile events but miss an offline device uploading a day's history. Accepting all late events indefinitely makes state unbounded. Communicate whether results are preliminary, updated on late arrivals, or finalized after a policy threshold, and preserve raw data for historical reconciliation.

## 6. Stateful processing and backpressure

A stateless operator maps or filters each event independently. A stateful operator needs history: counts by key, joins between streams, deduplication of event IDs, session tracking, or computing the latest record. State grows with active keys, window horizon and event rate. An unbounded join on two unbounded streams can require indefinite storage; time-bounded joins limit retained state at the cost of missing very late matches.

If arrival rate exceeds sustained processing rate, backlog grows. Let input rate be 20,000 events/sec and processor capacity 16,000 events/sec. Backlog grows 4,000/sec, or 14.4 million events per hour. Increasing workers can help only if there is partition parallelism and downstream capacity. Slow sinks, skewed keys or expensive state operations can dominate the bottleneck.

Monitor the oldest unprocessed event age and event-to-output latency in addition to offset lag; an offset count has different time meaning at different rates. Distinguish broker retention from processing state retention. If consumer recovery exceeds broker retention, checkpoints cannot recover expired data; use an archive or another approved replay source.

## 7. Worked sizing and stream design

Suppose a retailer emits 120 million click events/day, averaging 1 KB each. Average throughput is approximately 1,389 events/sec and 1.39 MB/sec using decimal units. At a 10x peak, design for about 13,889 events/sec and 13.9 MB/sec of payload. With seven days of log retention, raw payload volume is approximately 840 GB; replication factor three implies roughly 2.52 TB before compression and broker overhead. Validate with representative event size distributions, peaks, acknowledgments and throughput benchmarks.

Clicks are keyed by user or session ID when session measurement needs related events together. Raw events go to object storage for replay. The streaming processor validates schema, deduplicates stable event IDs within a retention horizon, and computes minute-level page counts and session metrics. A queryable sink serves live dashboards; the warehouse computes reconciled daily reports from raw or validated historical events.

A hypothetical freshness objective is 95% of eligible events visible within 60 seconds, with finalized daily sessions after a declared late-arrival policy. A five-minute event-time watermark may permit correcting recent aggregates; much later inputs are reconciled in batch and result revisions are communicated. Do not claim exact per-user sessions if the source lacks stable identity or session rules.

## 8. Operating the platform

Producers should handle retries and acknowledgments with a stable event ID and bounded timeout. If an application writes a database transaction and separately publishes a message, dual writes can fail inconsistently; the transactional outbox pattern stores a publication record in the same source transaction and relays it durably.

Consumers should recover from an existing checkpoint, scale within partition and state constraints, and route incompatible events for investigation. A blue-green deployment may use a new checkpoint and output namespace, then compare results before switching consumers. Never delete a checkpoint casually to make a broken stream restart; this may replay or skip data.

On AWS, MSK/Kafka or Kinesis can provide the event ingress, with Spark or Flink-style processing and S3 archival. Azure Event Hubs and Databricks/Spark can occupy similar roles, with ADLS for archive and historical tables. Managed services reduce infrastructure operations but do not eliminate schema, ordering and correctness responsibilities.

## 9. Interview reasoning and experiments

**Why Kafka rather than a queue?** A retained partitioned log supports multiple independent replaying consumers and order within a partition. A task queue may be better for distributing discrete jobs, routing commands or visibility-timeout semantics. Compare actual delivery, replay, ordering and operation requirements.

**How do you handle late events?** Choose event time, estimate delay distribution, define a watermark and output revision policy, bound state, and reconcile data beyond the online horizon. Explain the difference between fast provisional and accurate finalized reporting.

**Exercise.** Generate user events with duplicates, shuffled arrival times and delayed timestamps. Compute five-minute event-time counts and compare with arrival-time counts. Replay a committed range after simulating a crash. Scale from one to four partitions and observe a hot key. Measure backlog recovery time, then propose a plan that keeps freshness within the agreed target even during peak traffic.
