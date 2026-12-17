# Scenario-based interview guide: production diagnosis

[Practice index](README.md) · [Monitoring](../../10-Monitoring/README.md)

For each incident, establish impact before acting: which published data products are affected, whether the last valid version is safe, which deadline is threatened, and what evidence you can inspect. Diagnose before making changes. The goal is to restore verifiably correct data without creating another failure.

## Scenario 1 — A job increased from 30 minutes to five hours

Compare data volume, file counts, source rate limits, recent deployments and resource queue time. Inspect executed plan and stage/task metrics instead of adding workers immediately. If all tasks are slow, scan or network/CPU may dominate. If one is slow, inspect skew. Spilling may indicate memory pressure or large partitions. Make a hypothesis and benchmark a targeted change; reconcile output before publishing.

## Scenario 2 — Business reports contain duplicates

Determine declared grain and whether duplicates are literal or legitimate multiple events. Trace raw/staged keys and source versions, then compare join cardinality and output commits. A many-to-many join can inflate measures even if raw keys are unique. A non-idempotent retry can append an interval twice. Hold incorrect publication, fix the grain/version/commit logic, rebuild affected data and communicate corrected results.

## Scenario 3 — Dashboard is four hours stale

Check expected intervals, actual validated publication versions, upstream arrival manifests and orchestration critical path. A successful run with missing data is worse than a clear stale status. Inspect source delays, queueing, processing, target commit and dashboard refresh separately. Alert product owners on impact and keep last trusted data labeled; recover the correct interval.

## Scenario 4 — Millions of small files

Measure file sizes, request/open and task overhead, partition cardinality and write patterns. Streaming micro-batches or per-customer partitioning may generate tiny objects. Choose a bounded layout and safe compaction or adjust output partitioning. Preserve table snapshot consistency; do not manually delete old files referenced by snapshots.

## Scenario 5 — One executor is overloaded

Compare task durations and partition/shuffle bytes. A hot key can concentrate work; inspect frequency distribution and unknown/default keys. Consider preaggregation, splitting/separately treating hot keys, safe salting or adaptive skew handling. Validate outputs and compare cost/runtime.

## Scenario 6 — Reports must refresh every five minutes

Clarify which reports actually need freshness and what finalization means. Explore more frequent bounded increments before adopting per-event streaming. Assess source change capture, peak rate, late records, state, serving concurrency, cost and alerting. Financial close may remain batch while provisional metrics update continuously.

## Scenario 7 — Source schema changes unexpectedly

Determine structural and semantic compatibility. A nullable addition may be supported; renamed key or cents-to-dollars change requires coordinated migration. Preserve raw data, quarantine or fail affected intervals, notify owners, update contracts and test consumers. Rebuild impacted products using pinned logic and reconcile.

## Scenario 8 — Redshift/warehouse queries became slow

Check concurrent workload queue time, scan/filter patterns, join redistribution, table distribution/sort/layout, statistics, data growth and query plan changes. Measure typical/p95 latency and resource saturation. Isolate large ETL/backfills, optimize repeated queries or materialize approved aggregates; avoid generic maintenance commands without diagnosis.

## Scenario 9 — Daily pipeline fails after partial work

Determine whether any output actually committed and whether progress advanced. Inspect logical run ID, target version and source manifest. Before retrying, confirm sink idempotency or roll back/restore safely. A timeout can hide a successful remote write. Classify transient versus deterministic errors, recover the same interval, reconcile and verify dependencies.

## Scenario 10 — Historical replay requested

Define affected range, business logic version, historical input availability and reason. Do not use today's mutable state for past dimensions accidentally. Isolate backfill staging and resources, compute affected partitions/keys, validate against original and updated definitions, then publish controlled versions and communicate changed history.

## Scenario 11 — Quality alert despite green pipeline

Investigate business counts/amounts at equivalent source and target boundaries. Check schema, nulls, version ordering, late inputs and join fan-out. Hold high-severity wrong products, preserve raw and bad-output evidence under authorized access, fix and backfill. Add a test that reproduces the defect and update monitoring.

## Scenario 12 — Storage bill spikes

Attribute growth by bucket/table/layer, versions/snapshots, replicas, staging, logs and archive policy. Compare actual input growth and retention. Audit runaway retries and temporary outputs. Compact or expire approved data using format-aware policies; evaluate retrieval and recovery requirements before moving to cheaper tiers.

## Scenario 13 — Sensitive customer data needs protection

Trace access and data lineage, classify fields, minimize collection, separate identities, restrict raw access, use encrypted transport/storage and governed purpose-specific views. Ensure policies cover direct file access, queries, backups, logs and exports. Define retention and audit; test allowed and denied paths.

## Scenario 14 — On-premises Hadoop migration

Inventory data, jobs, consumers, dependencies, volume, security and SLAs. Choose cloud storage/compute/serving architecture based on actual requirements; file paths and filesystem semantics may differ. Prove representative workloads, migrate incrementally, run parallel comparisons, reconcile, test recovery, coordinate access and cutover/rollback. Account for transfer time and duplicate running cost.

## Scenario 15 — Batch or streaming?

Start with decision latency, event ordering, completeness/finality and cost. Use batch when bounded outputs meet the SLO; stream when timeliness justifies state and operational complexity. Combine streaming ingestion/operational views with batch reconciliation if appropriate. Explain replay, stable identities and how results are revised.

## Additional scenarios for senior-level practice

**CDC misses its retention horizon:** determine last valid source position, archive coverage and source snapshot options. Restore current state from a consistent snapshot if needed, document any historical loss, and build earlier retention alerts.

**A multi-tenant report exposes another tenant's records:** contain access, assess scope through audit/lineage, route through authorized security incident response and repair tenant-scoped keys/policies. A UI-only fix is insufficient.

**A stream writes an alert twice after a restart:** inspect offset/sink commit boundaries. Add a durable alert identity and controlled delivery outbox; reconcile completed and pending effects.

For each scenario, write one incident timeline with evidence (without inventing facts), recovery action, correctness verification and a preventive test or SLO. Practice explaining the difference between mitigating impact and fixing the root cause.

## 16. Evidence packet for a failed data release

Practice writing a compact incident note containing dataset owner, logical interval, expected versus actual output version, last trusted publication, observed symptoms, input completeness, error classification and consumer impact. Provide the safest immediate mitigation, then a hypothesis accompanied by the evidence needed to confirm it.

For example, a dashboard's revenue rises 20% on one business date after a transformation deployment. Compare source control totals and gold fact uniqueness at identical bounds; if duplicate product versions cause fan-out, stop unsafe release, correct dimension-as-of selection, rebuild the impacted partition with pinned dimensions and code, reconcile, and notify downstream consumers of the corrected release. Do not attribute causality to the deployment until the evidence supports it. Record the preventive overlap/grain tests and monitor for recurrence.
