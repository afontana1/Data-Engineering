# 05 — Change data capture (CDC)

[Course index](../README.md) · [Previous: Streaming](../04-Real-Time-Streaming/README.md) · [Next: Orchestration](../06-Orchestration/README.md)

Change data capture is the process of observing changes made to a source dataset and conveying them to another system. It enables incremental replication, historical state reconstruction, and timely analytical updates without repeatedly scanning the entire database. CDC is more than a fast extractor: correctness depends on how the initial state is established, how changes are ordered, how deletes are represented, and how source positions relate to durable target commits.

## 1. What should the target know?

Imagine a source orders table with a row whose status transitions from pending to paid to shipped. A polling job reading once per day may observe only shipped. A current-state analytics replica might not need intermediate versions, but a fulfillment analysis needs the time spent in each status. CDC can deliver each committed change when source logging and connector configuration support that history.

Clarify the target model: a **current-state replica** maintains the latest value for each key; an **append-only change history** records each source operation; an **SCD Type 2 history** converts changes into effective validity intervals; a **business event stream** expresses domain intent rather than purely physical row mutations. A database update log cannot reliably explain why the user changed a record unless the application captures that intention.

## 2. Capture strategies

| Approach | How it works | Important limitation |
|---|---|---|
| Full comparison | Re-read a table and compare with prior snapshot | Heavy scans; misses intermediate changes |
| Increasing ID | Query IDs greater than last checkpoint | Captures inserts only under strict monotonicity |
| Timestamp polling | Query rows updated after cursor | Deletes absent, tied times and commit visibility issues |
| Trigger-based | Trigger writes changes to audit/outbox table | Adds source write/load overhead; requires maintenance |
| Log-based | Read committed database transaction log | Needs permissions, supported logging and retained positions |

Polling may be ideal for a small SaaS API with a trustworthy updated-since endpoint. Log-based CDC reads mechanisms such as a PostgreSQL WAL or MySQL binary log, using engine-specific replication protocols or connectors. It reduces query load compared with repeatedly scanning tables, but may require logs to be retained longer and supplemental information to capture before/after values or stable keys. The source's replication slot/log retention must be monitored; a stalled collector can create storage pressure or lose recoverable history.

Trigger-based capture can include custom context, but poorly designed triggers can increase source transaction latency. A transactional outbox differs conceptually: the application writes a domain event within the same transaction as its state change; a relay consumes the outbox rather than trying to infer business intent from arbitrary table changes.

## 3. Architecture and change event envelope

```mermaid
flowchart LR
    DB["Transactional database"] --> LOG["Committed transaction log"]
    DB --> SNAP["Consistent initial snapshot"]
    LOG --> CON["CDC connector"]
    SNAP --> CON
    CON --> BUS["Durable change event stream"]
    BUS --> RAW["Bronze change history"]
    BUS --> PROC["Validate and apply changes"]
    PROC --> STATE["Silver current-state tables"]
    PROC --> HIST["Historical change / SCD tables"]
    STATE --> WH["Analytical marts"]
    HIST --> WH
    CK["Source progress and sink commits"] -.-> CON
    CK -.-> PROC
```

Connectors such as Debezium can publish changes to Kafka-compatible ecosystems; AWS DMS supports migration and ongoing replication patterns to supported targets. Azure designs may use managed CDC capabilities or connectors feeding Event Hubs, ADLS, or a processing layer. Tool choices depend on source/target support, transactional ordering, schema changes, credentials, log retention, and recovery capabilities. Do not assume all connectors capture the same metadata, full before-images or deletes.

An illustrative change envelope might look like this:

```json
{
  "source": "orders-db",
  "table": "orders",
  "operation": "update",
  "key": {"order_id": 58},
  "before": {"status": "paid"},
  "after": {"status": "shipped"},
  "source_position": "opaque-engine-specific-position",
  "transaction_id": "tx-123",
  "ordering_sequence": 824,
  "event_time": "2026-01-05T12:00:00Z"
}
```

Source positions are engine-specific and often opaque; never assume comparing two position strings lexicographically gives transaction order. Use the connector's documented ordering information. An operation's after-image might omit unchanged fields depending on engine and configuration, so do not treat every payload as a full row without checking the contract.

## 4. Initial snapshot and transition to live changes

A CDC pipeline cannot reconstruct current state solely from operations starting now if millions of existing rows never change. It needs an initial snapshot representing the table at a known log boundary and then a continuous sequence of changes after that boundary. Merely scanning the database and beginning log capture after the scan risks missing updates that happened during the scan.

```mermaid
sequenceDiagram
    participant S as Source database
    participant C as CDC connector
    participant T as Target
    C->>S: Establish a consistent snapshot and log boundary
    S-->>C: Snapshot rows at boundary B
    Note over S,C: Changes after B are retained or buffered
    C->>T: Publish initial rows
    S-->>C: Committed changes after B
    C->>T: Apply changes in authoritative order
    C->>T: Continue live replication
```

Actual snapshot algorithms differ; some use locking briefly, some read chunks with reconciliation markers, and some start capturing log changes before snapshot completion. The goal is a gap-free transition without letting stale snapshot rows overwrite newer live changes. Long initial reads can affect source transaction retention and I/O, so plan snapshot parallelism, windows, impact limits and restart behavior.

## 5. Ordering, duplicates and target application

Log positions and transaction metadata define what happened at the source. After distributing changes across partitions, however, cross-table transaction ordering might no longer appear globally. Per-key order is sufficient for many replicas, but a financial transaction touching a debit and credit row may require preserving atomic transaction visibility downstream or explicitly accepting lag between tables.

Deduplicate retries using a stable source event identity, such as source stream identity, position and event index within the transaction. For current-state application, maintain a last-applied source sequence per key. Reject stale updates. If a delete physically removes the target row, retain a versioned tombstone or separate progress state; otherwise a replay of an old insert may resurrect deleted data.

```sql
-- MERGE-style SQL, adapt to engine; stage has one newest event per key.
-- Use soft deletes to retain the latest sequence and resist stale replays.
MERGE INTO current_orders t
USING latest_staged_changes s
ON t.order_id = s.order_id
WHEN MATCHED AND s.source_seq > t.source_seq THEN UPDATE SET
  status = s.status,
  source_seq = s.source_seq,
  is_deleted = CASE WHEN s.op = 'delete' THEN TRUE ELSE FALSE END
WHEN NOT MATCHED THEN INSERT (order_id, status, source_seq, is_deleted)
VALUES (s.order_id, s.status, s.source_seq,
        CASE WHEN s.op = 'delete' THEN TRUE ELSE FALSE END);
```

This deliberately assumes s.status is a complete or previously reconstructed value, and source_seq is monotonic per key. Check staged conflicting duplicates and enforce target uniqueness. A current-state view filters `is_deleted = FALSE`. The source ordering and update rules are more important than the SQL syntax. Redact or remove business payload for deleted rows when required; soft delete by itself is not privacy erasure.

An append-only change history retains every relevant operation rather than collapsing the batch to the latest row. For Type 2 dimensions, translate each qualifying change to a new effective interval. Multiple changes for the same entity in a batch must be ordered and applied, not dropped by keep-latest deduplication. Late changes may require splitting previously materialized intervals.

## 6. Reliability and schema changes

A connector checkpoint indicates how far it has read; it does not imply that every downstream table is current. The processing consumer tracks its own durable progress. Establish whether raw archival and the live target have independent offsets, and ensure the raw archive includes enough metadata to replay a failed target.

If the log is lost before the connector resumes, the missing segment cannot be conjured from a later snapshot. Rebuild a current-state replica from a verified snapshot and restore history from available archives; disclose any historical gaps. Monitor source replication lag, log storage, oldest recoverable position, capture/processing throughput and target apply latency.

DDL changes can break parsing or semantic assumptions. A new nullable field can be staged under a compatible contract, while a key change or type reinterpretation may require a coordinated migration. Primary key updates may be represented as a deletion and insertion depending on the connector. Capture schema history and preserve version metadata; test with real representative changes, not just inserts.

## 7. Worked example: 100 million orders

Assume a 100-million-row orders table, average 500 bytes per row, with 1 million changed rows daily. A logical full copy is roughly 50 GB per day; if each change envelope averages 1 KB, the incremental stream is about 1 GB/day before replication, compression, log overhead and indexes. CDC changes the economics dramatically, although initial snapshot, maintenance, and log storage still cost resources.

Suppose orders must appear in analytics within five minutes. Capture committed changes with a log connector, land them in a durable stream and retain a raw copy. Apply per-key versioned changes to a silver orders table in short batches. Build current-state marts every few minutes and close finance results on a separate reconciliation cadence.

If an order changes from pending to paid twice due to duplicate delivery, the target version guard prevents repeated state mutation. If it is subsequently cancelled and deleted, the tombstone prevents an old pending event from resurrecting it. If analysts need every transition duration, the append-only history retains each legitimate version while eliminating duplicate deliveries.

Measure lag from source commit to target visibility, not only from broker read to processor completion. Reconcile counts and checksums per key range or source-consistent snapshot periodically; comparing live tables read at different times can yield false discrepancies. Define thresholds and repair affected keys rather than reloading everything by default.

## 8. Design review and interview questions

**Why CDC rather than an updated_at watermark?** CDC can capture deletions and intermediate changes under supported logging, but it increases connector/log operational responsibilities. A reliable polling API may satisfy simpler use cases.

**How do you handle deletes?** Interpret the connector's delete and tombstone representations; update or remove current-state rows without allowing stale replays, preserve legitimate history where authorized, and separately execute any required governed erasure across archives and derived data.

**Can CDC guarantee exactly-once?** Separate capture, delivery, and target effects. A replayable source position plus an idempotent or transactional sink can yield exactly-once effects within a specified boundary. The connector alone is not sufficient.

**Exercise.** Produce insert, update, delete, duplicate and out-of-order changes for two keys. Apply them to a current-state table and an append-only history. Intentionally deliver a stale update after a deletion. Then simulate a snapshot that finishes after a newer event. Explain how your ordering metadata prevents regression and how you would detect a missing log segment.
