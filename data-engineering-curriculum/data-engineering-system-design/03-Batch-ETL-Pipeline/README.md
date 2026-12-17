# 03 — Batch ETL pipeline design

[Course index](../README.md) · [Previous: Warehouse design](../02-Data-Warehouse-Design/README.md) · [Next: Streaming](../04-Real-Time-Streaming/README.md)

A batch pipeline is a repeatable computation over a bounded set of inputs. The unit might be yesterday's files, a range of database changes, a closed hourly event window, or a manually requested backfill. Because data engineers spend so much time correcting, retrying, and operating pipelines, the primary challenge is not simply moving data. It is defining a reliable unit of work whose effects can be identified, validated, and repeated without corruption.

## 1. ETL, ELT and the processing boundary

Extract-transform-load (ETL) transforms records before loading the principal analytical target. Extract-load-transform (ELT) lands data in the target platform and uses its compute to build interpreted models. The distinction describes the location and sequencing of transformation; both can retain raw data, apply quality rules, and use orchestration.

ETL is attractive when records must be redacted or reshaped before entering a serving environment, or when distributed processing is needed for complex files. ELT can exploit a warehouse's SQL engine, reduce data movement, and keep transformations close to analysts. It still requires protected raw/staging areas, resource management and safe publication. A common design combines ingestion into a raw lake, Spark cleaning, and SQL-based business transformations in a warehouse.

```mermaid
flowchart TD
    A["Source systems"] --> B["Capture bounded extract"]
    B --> C["Immutable landing and manifest"]
    C --> D["Parse, validate and standardize"]
    D --> E["Business transformations"]
    D --> Q["Quarantine and remediation"]
    E --> S["Staging output"]
    S --> G{"Quality checks pass?"}
    G -->|Yes| P["Atomic publication"]
    G -->|No| F["Fail interval; preserve evidence"]
    P --> W["Warehouse / consumers"]
    P --> H["Record progress and audit"]
```

## 2. Full versus incremental loading

A full load copies a complete source dataset and generally replaces the target snapshot. It is simple to reason about if extraction is consistent and atomic publication is available. Small reference tables that change infrequently are good candidates. For a large source, repeated full scans consume I/O, network, time, and compute. Extracting from the live production primary may also hurt transaction latency.

Incremental loading captures a subset of changes since a durable boundary. For an append-only event table, a guaranteed increasing sequence can be sufficient. For mutable tables, an update timestamp can identify inserts and updates if it is maintained reliably, but timestamps alone may miss deletes or tied values. Log-based CDC is preferable when a faithful change history matters; see [Chapter 05](../05-CDC-Pipeline/README.md).

There is an important distinction between a business event date and an extraction cursor. An order placed on Monday but corrected Wednesday should be selected by the Wednesday update position, then applied to Monday's fact partition. The cursor represents progress through the source, not a reporting date.

### Bounded extraction with a high-water mark

Suppose the previous committed cursor is `2026-01-04 00:00 UTC`. At the beginning of the new run, obtain a stable upper bound such as `2026-01-05 00:00 UTC` through an appropriate source snapshot or cursor protocol. Extract records in the half-open interval, allowing a deliberate overlap if the source's update visibility is imperfect.

```sql
-- Illustrative only: requires a reliable update timestamp and consistent read.
SELECT order_id, customer_id, status, updated_at, amount
FROM orders
WHERE updated_at >= :lower_bound
  AND updated_at < :upper_bound;
```

The half-open interval prevents a record exactly at the upper boundary from belonging to two non-overlapping intervals. If timestamps are tied and pagination is used, order by timestamp plus a stable unique key and persist the compound cursor. If committed rows can become visible after the extract snapshot with earlier timestamps, an overlap or log-based approach is needed. Choosing a high bound based on a wall clock is not by itself a completeness guarantee.

For APIs, persist the vendor's cursor/token and request parameters. Respect rate limits, backoff on recoverable failures, and handle pagination changes. For file-based delivery, use a manifest or ready marker, size/checksum verification and a stable file identity. A directory listing is not always proof that a producer has finished sending all files.

## 3. Transformations are semantic decisions

Transformation starts with explicit schemas, time zones, decimal precision, null semantics, and source identifiers. Standardization is different from business logic. Converting dollars encoded as strings into a decimal is a technical transformation; deciding which payment statuses count as revenue is a business definition.

Deduplication requires understanding why duplicates occur. Two order rows with the same ID may represent different versions, whereas two identical event IDs generally represent retries of one event. Choose a deterministic winner using authoritative source version and a stable tie-breaker, and quarantine conflicting records when the correct winner cannot be inferred. `dropDuplicates(["order_id"])` without an ordering contract can choose an arbitrary version.

Avoid silently turning invalid values into zeros. Null may mean missing, not applicable, or explicitly cleared; these distinctions change aggregates and downstream decisions. Capture quality outcomes and original provenance to make failures explainable.

```sql
WITH ranked AS (
  SELECT *,
         ROW_NUMBER() OVER (
           PARTITION BY order_id
           ORDER BY source_version DESC, ingest_sequence DESC
         ) AS rn
  FROM stage_orders
)
SELECT order_id, source_version, status, amount
FROM ranked
WHERE rn = 1;
```

This assumes `source_version` is comparable for each order and `ingest_sequence` is a stable tie-breaker for otherwise equivalent events. Conflicting payloads at identical authoritative version must be checked separately. Ensure the target does not overwrite a newer version with an older replay.

## 4. Idempotency and commit protocols

An idempotent pipeline produces the intended result once for the same logical input, even if executed multiple times. A common trap is appending yesterday's sales rows after every retry. A transient network error might happen after a write succeeded but before the orchestrator received its response, causing the retry to insert them again.

The logical run ID should be derived from immutable input bounds and transformation version (or another stable identity), not the wall-clock time of each attempt. Each retry is a new attempt of the same run. Separate staging paths per attempt are fine, but only one completed result should be published per intended batch.

For immutable independent periods, deterministic partition replacement can work when the replacement includes all data belonging to that interval and the table supports atomic replacement. For mutable entities, use upserts keyed by stable identity with version guards and explicit delete handling. For append-only event facts, use stable event IDs with uniqueness enforcement or a committed batch manifest. A staging table alone does not guarantee idempotency.

```mermaid
stateDiagram-v2
    [*] --> Planned
    Planned --> Extracted
    Extracted --> Staged
    Staged --> Validated
    Validated --> Published
    Published --> ProgressRecorded
    ProgressRecorded --> [*]
    Extracted --> Failed
    Staged --> Failed
    Validated --> Failed
    Failed --> Planned: retry same logical interval
    Published --> Published: detect prior commit on retry
```

Consider two crash windows. If the job fails before publishing, no reader should see the staged output. If it fails after publishing but before saving the checkpoint, a retry must discover the existing commit or safely reapply the write. The reverse order — advancing the cursor before publishing — risks permanent data loss. Where progress and output cannot share one transaction, use recoverable commit metadata and idempotent sink semantics.

### Audit and run-control records

A control table should encode operational state, not just success or failure:

| Field | Purpose |
|---|---|
| pipeline_id, logical_run_id | Stable identity of the intended interval |
| attempt_id, code_version | Which execution and logic produced the outcome |
| input_lower/upper_bound, manifest_uri | Reproduce the source selection |
| expected, accepted, rejected count | Reconcile data movement |
| published_version | Detect an already successful output commit |
| started_at, finished_at, status | Operational visibility |
| error_code | Classify failures without leaking data |

Use a lease or concurrency control to prevent competing runs from writing the same output without conflict detection. Validate the control table against actual committed table state after ambiguous failures.

## 5. Retry, failure classification and backfill

Transient failures such as network timeouts or rate limits may resolve with exponential backoff and jitter, bounded attempts and timeouts. Deterministic failures such as a required source column disappearing will not improve by retrying indefinitely. An invalid data contract, expired credential, missing table, or out-of-memory error should be classified and routed to the appropriate owner.

Poison records may be isolated if the contract permits partial publication, with explicit counters and a remediation path. Financial reconciliation may instead require the entire interval to fail. Dead-letter or quarantine storage should be access-controlled and contain enough source identity and error reason to reprocess without retaining unnecessary sensitive data.

A backfill deliberately recomputes historical intervals. It should specify why the correction is needed, affected inputs/dates, code version, target namespace, validation plan, and publication procedure. Reusing today's mutable dimension snapshot for last year's reports may change history incorrectly. Use appropriate historical versions. Run backfills with separate resource limits so fresh production data still meets its SLO.

## 6. Scheduling and interval semantics

Scheduling decides when runs become eligible, orchestration handles dependencies, state and retries. A job scheduled at 01:00 might process the previous calendar day in a business timezone, an hourly interval, or a set of arrived files. Daylight saving changes can make local days 23 or 25 hours, so use explicit business-date semantics and UTC instants.

A successful upstream job is not always a reliable readiness signal; it might have succeeded with zero records when a feed never arrived. Depend on a complete manifest, data contract, or expected publication version. Pass the logical interval through every task rather than letting each task calculate “yesterday” from its own clock.

## 7. Worked design: order and refund pipeline

The retailer receives 250 GB/day from several systems, with a 2-hour daily batch window. A first approximation to required aggregate processing throughput is 250 GB / 7,200 seconds ≈ 35 MB/s. If data arrives in bursts, extraction consumes 35 minutes, and retries require headroom, the actual transformation requirement is much higher. Parallel database extraction must be limited by source I/O and connection caps.

Extract orders incrementally by a reliable source cursor; stage files in an immutable manifest. Read needed columns, standardize types, and reconcile the number of extracted records. The canonical orders table upserts by ID/version and applies deletions. Build affected fact partitions from validated silver tables. Refunds enter a separate event fact. At publication, record detailed and aggregate counts, currency-level sums, and output snapshot IDs.

If the order source delivers corrections for three earlier business dates, do not simply overwrite today's gold partition. Discover the affected dates or keys, calculate the corrected fact/aggregate results, validate them, and publish those updates. Guarantee that consumers see compatible versions of dependent marts if cross-table consistency is required.

## 8. Cloud implementation and performance

An AWS pattern may use Glue or managed Spark to extract/transform, S3 for landing and staging, Glue Catalog for discovery, Redshift for analytical serving, and Airflow or Step Functions for orchestration. Glue job bookmarks can help supported sources track previously processed input; they do not provide sink idempotency or universal update/delete tracking. In Azure, Data Factory can coordinate extraction and transformation, ADLS provides durable storage, Databricks can run distributed batch jobs, and Synapse or other SQL serving platforms can load outputs.

Measure source extraction time, parsing cost, shuffle, warehouse loading and commit time separately. Project required columns, push safe filters to sources, choose appropriate partitions, use efficient bulk loading rather than row-by-row inserts, and protect source systems from excessive parallel reads. Treat credentials, staging and network paths as part of the security design.

## 9. Practical design review

| Failure experiment | Expected behavior |
|---|---|
| Source extract fails halfway | Incomplete manifest never becomes an eligible batch; retry safely |
| Transformation fails after staging | No reader sees partial output; staged artifacts are cleaned under policy |
| Sink commit succeeds but response is lost | Retry detects prior commit or performs a safe versioned merge |
| Same input interval runs twice | Business keys, counts and sums remain unchanged |
| Source adds a compatible column | Controlled schema handling; consumers remain stable |
| Historical replay overlaps live processing | Conflict detection or serialized partition publication |

**Interview question: why incremental instead of full?** Explain the volume and source impact, the reliability of the cursor, delete semantics, snapshot consistency and how periodic reconciliation detects missed changes. For a small table, full replacement may be the better design.

**Exercise.** Create a synthetic order source with timestamps that tie, updates, a deletion, and a late correction. Implement bounded extraction and a staging-to-target load in your chosen local database. Kill the run after the target commit but before progress is saved. Rerun the interval and verify counts, distinct keys, latest versions and amounts. Then perform a backfill for a single day without affecting current reporting.
