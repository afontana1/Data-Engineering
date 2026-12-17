# Mock system design interview guide

[Practice index](README.md) · [Full framework](../README.md) · [Case studies](../case-studies/README.md)

## What a strong interview sounds like

Start by asking which decisions and consumers matter. The interviewer says “build a data platform for banking transactions.” Ask if it is for analytics or authorization, required freshness, source types, daily/peak volume, how finalized totals are recognized, security boundaries, retention and recovery. State assumptions for unanswered questions and confirm they are reasonable. Separate functional and nonfunctional requirements.

Spend a few minutes estimating. For 15 million transactions/day, the average is about 174/sec; if average transaction record size were 1 KB, the transaction stream would be 15 GB/day payload, while the independent total platform volume might be 400 GB/day with many other feeds. Do not conflate them. Size peak, broker retention, storage, compute windows and replay headroom.

Draw the simplest path: reliable batch/CDC ingestion to raw history, validated canonical tables, separate posting and balance facts, governed warehouse/reporting. If an operational decision needs a rapid stream, add it and explain the revised consistency/finality model. Identify source positions, keys, business-date semantics, target commit versions, ownership, monitoring and retention.

## Time-boxed rehearsal

In a 45-minute mock, reserve around 5–8 minutes for scope and assumptions, 5 for sizing, 10–15 for data flow/model/architecture, 10 for failure and operational deep dive, and the remainder for trade-offs. Adapt to interviewer priorities. Do not spend the whole interview listing services.

Ask follow-up questions about the hard part. If the interviewer introduces late source corrections, explain affected business partitions and input version pinning. If volume increases tenfold, identify whether ingestion, log capacity, shuffle, sink throughput or query concurrency dominates. If user access is restricted, trace actual data paths rather than mentioning only IAM.

## Mock 1: clickstream

Estimate rate/peak, event schema, partition key, durable archive, event-time windows, deduplication horizon and session behavior. Explain why live counts can be provisional and nightly reconciliation may differ. Handle an offline mobile upload and post-write/pre-checkpoint crash. Compare Kafka-style replay and simpler intermittent processing.

## Mock 2: CDC pipeline

Explain consistent initial snapshot and log boundary, committed change metadata, per-key ordering, deletes and version-aware application. Distinguish current replica and history. Test a stale update arriving after delete, lost log retention and schema evolution. Has the downstream freshness target been measured from source commit through target visibility?

## Mock 3: IoT telemetry

Calculate device frequency and payload, clarify peak reconnect bursts, establish stable sequence semantics, define current state versus historical events. Design time-bounded state and late data reconciliation. Explain how to detect missing devices even when aggregate throughput seems normal.

## Mock 4: warehouse analytics

Set grain for orders, lines, payment events, returns and inventory. Avoid fan-out, choose SCD history rules, define correct revenue and dates, estimate high-concurrency queries, design aggregates and atomic publication. Explain why replacing a report's definition without versioning is a correctness incident.

## Final review

A complete answer states which requirements drove each choice, what the design cannot guarantee, how to measure results, and how to recover. Compare lower-scale and larger-scale alternatives. Use the [template](../system-design-template.md) and deeper case studies for practice. If a detail depends on engine semantics, say how you would verify it.

## Follow-up simulation: the requirement changes

The interviewer starts with “design clickstream analytics,” then adds that a premium dashboard must refresh in 30 seconds. Instead of replacing the entire design, identify the new constraint and which consumer products it affects. Retain the raw archival and batch-finalized reports; add or tune an incremental stateful path for provisional counts. Estimate peak events/sec, state horizon, sink update load, and catch-up capacity. Show event-time and dedup semantics.

Next, the interviewer says budget must fall by half. Ask which SLOs can change; do not remove reconciliation or access controls by default. Measure dominant cost drivers and explore incremental computation, smarter layout, preaggregation, resource isolation and retention aligned with purpose. Evaluate whether a 30-second dashboard applies to every user or only a high-value operational subset.

Finally, they introduce a malformed payload or a processor restart after a committed sink update. Walk the failure in sequence, explain why progress cannot advance too early, and show how a deterministic sink, transaction or durable contribution ID keeps the result correct. Specify operational detection and repair.

## Review an incomplete answer

“I'll use S3 for storage, Glue for ETL, Redshift for analytics and CloudWatch for monitoring” names reasonable roles but leaves the design underspecified. Ask what constitutes source completeness, how a repeated hourly load avoids duplication, what the fact grain is, how a late refund reaches affected reports, and which metric catches a missing input despite a green job. The stronger answer fills these contracts before adding new services.

## Scoring your own mock

Give yourself one point per category for evidence rather than terminology: explicit consumer SLOs; plausible peak/retention calculation; declared record grain and identity; time/version/correction semantics; dataflow and publication contract; failure/replay/backfill procedure; measurable correctness; security/governance; cost/operations; explicit trade-offs. Review any missing category afterward using the corresponding chapter. This rubric is for self-study, not a prediction of an interview outcome.
