# 10 — Monitoring, logging and data observability

[Course index](../README.md) · [Previous: Data quality](../09-Data-Quality/README.md) · [Next: Security](../11-Security/README.md)

Monitoring describes whether a system behaves as expected; logging records structured evidence about what happened. Metrics, logs, traces, lineage and data quality observations together support observability: the ability to infer internal system behavior from its outputs. A data platform needs both infrastructure visibility and visibility into the data product itself. A successful job does not imply fresh, complete or correct data.

## 1. Separate control-plane and data-plane health

Control-plane signals include scheduled/running task state, failures, queue time, resource utilization, connector lag and worker heartbeats. Data-plane signals include expected input completeness, output freshness, key counts, null/duplicate percentages, source reconciliation and consumer usability. A warehouse may be online while its latest partition is missing; a pipeline can be late without an exception because a sensor is waiting on an absent file.

Infrastructure metrics expose CPU, memory, network, disk and saturation. Spark metrics add task duration, shuffle I/O, spill, executor loss and garbage collection. Streaming metrics add input/output throughput, backlog and watermark/state growth. Warehouse metrics include scan volume, query time, queue time, concurrency and failed loads. Tie these technical indicators to product-level objectives instead of alerting on every threshold.

```mermaid
flowchart TD
    S["Sources"] --> P["Ingestion and processing"]
    P --> T["Published datasets"]
    T --> U["Consumers"]
    S -.-> M["Metrics and logs"]
    P -.-> M
    T -.-> Q["Freshness and quality checks"]
    U -.-> Q
    M --> O["Observability store / dashboards"]
    Q --> O
    O --> A["SLO alert evaluation"]
    A --> N["Owner and incident channel"]
    L["Lineage and run metadata"] -.-> O
```

## 2. SLIs, SLOs and SLAs

A service level indicator (SLI) is a measured characteristic of a product. A service level objective (SLO) is a target over an observation window. An SLA is a formal service agreement with defined terms or consequences. A pipeline's “successful runs” SLI may not reflect the consumer's experience; base the main SLO on usable data.

For a daily finance mart, say the objective is to publish validated business-day data by 07:00 local time on 99% of scheduled business days in a quarter. “Published” means the expected source partitions reconcile and the committed version is queryable. For streaming analytics, define freshness as source event/commit time to first valid target visibility for eligible records, with a percentile target such as 95% within 60 seconds. Specify how late/offline events, clock skew, failed validation, and periods with no events affect measurement.

If there are 100 expected publication days and two miss the deadline, observed compliance is 98%. A 99% target permits one miss over that illustrative window. An error budget translates acceptable failures into operational decisions: prioritize reliability when consumed rather than declaring every delay equally catastrophic.

### Useful metrics and what they mean

| SLI | Example calculation | Interpretation |
|---|---|---|
| Freshness | now - latest validated source cutoff | How far the product lags expected source data |
| Publish deadline compliance | on-time validated publications / expected publications | Consumer availability by agreed deadline |
| Completeness | observed required units / expected units | Whether all required inputs or records arrived |
| Stream processing delay | sink visibility time - source event or commit time | End-to-end latency, not just processing time |
| Reconciliation | discrepancy count and amount by agreed grain | Trustworthiness of output |
| Recovery duration | restored valid publication time - incident detection | Ability to return data product to usable state |

Freshness measured from maximum event timestamp can be misleading when a single new event arrives while many older ones are missing. Pair it with coverage and oldest outstanding event/backlog information. For batch datasets, use expected logical intervals, not just file modification time.

## 3. Structured logs and correlation

Unstructured prints are hard to search across services. Use structured events with timestamps, pipeline ID, logical run ID, attempt, task, event name, input interval, records in/out/rejected, external compute job ID, output version, error classification and duration. Attach a trace or correlation identifier across API, extract, processing and publish boundaries where meaningful. Avoid logging every record: logs become expensive and expose sensitive data.

```json
{
  "level": "INFO",
  "event": "dataset_published",
  "pipeline_id": "daily_order_lines",
  "logical_run_id": "2026-01-04-v2",
  "attempt": 2,
  "input_manifest": "manifest-184",
  "rows_in": 6000000,
  "rows_out": 5999950,
  "rejected": 50,
  "output_version": "snapshot-42",
  "duration_s": 318
}
```

DEBUG logs assist detailed diagnosis and may be too verbose for production; INFO describes normal transitions; WARN flags unexpected but nonfatal conditions; ERROR indicates failed actions. Severity levels do not replace business-impact classification. Hash or tokenize identifiers only if appropriate; even hashes can expose linkable personal data. Store restricted diagnostic payloads separately and apply retention/access policies.

## 4. Alert design

An effective alert is actionable, owned, scoped, and proportional to impact. An early warning can detect when a running pipeline's remaining critical path is unlikely to meet the deadline. A terminal failure alert should include the logical interval, failed stage, last trusted output, impact, relevant run links and safe first steps.

Single-threshold alerts are sometimes appropriate for critical invariants, but noisy metrics may need sustained windows, rate-based conditions, baselines or correlation. For example, high CPU is not inherently bad during a batch; high CPU plus growing queue time and missed publication deadlines is more actionable. Group repeated alerts by incident or dataset and suppress downstream cascade noise when an upstream dependency is already known to be broken.

Do not treat email notifications as incident ownership. Establish an on-call rotation or responsible team, escalation criteria, response targets and a route to stakeholders. Test alert delivery and runbooks with controlled failures.

## 5. Incident response

```mermaid
flowchart LR
    D["Detect and classify impact"] --> C["Contain: hold unsafe publication"]
    C --> I["Investigate logs, lineage and inputs"]
    I --> R["Repair or restore trusted version"]
    R --> V["Validate data and dependencies"]
    V --> N["Notify consumers and close"]
    N --> P["Post-incident actions"]
```

An incident starts with impact: which datasets and business decisions are affected? Determine whether the last valid data is safe to serve, whether stale data must be labeled, and whether a bad publication should be rolled back or restricted. Preserve evidence; avoid destructive debugging such as clearing checkpoints or deleting a table before understanding failure.

Investigate recent deployments, source delivery manifests, execution/stage metrics, quality outcomes and target commits. Confirm whether a rerun is safe. For a failure after partial work, check staging and published versions and the progress cursor. If a correction changes historical results, rebuild dependent materializations, inform consumers and verify the corrected data.

A blameless post-incident review records root and contributing causes, detection and recovery gaps, impact horizon, and owner/date for preventive actions. Measure time to detect and restore trusted data; “job started again” does not necessarily imply recovery.

## 6. Worked incident: an overdue revenue dashboard

At 06:20, the normal 80-minute orders extraction continues beyond two hours. The published mart still shows the prior day. Before the 07:00 deadline, an alert compares current task state and remaining critical path. Stage logs reveal the extract is repeatedly throttled by the database. Meanwhile refunds and rates are ready.

The on-call engineer checks source load with the owner, avoids increasing extraction concurrency blindly, and verifies the input cursor has not advanced. The dashboard remains on the last reconciled version with an explicit stale status. The extract resumes after rate limiting and publishes a complete manifest. The remaining tasks stage, reconcile and publish the intended business day. Consumers receive the delay and resolution time.

Track both the missed SLO and the source constraint. Potential remediation includes a read replica or CDC strategy, source load limits, optimized extraction, or adjusting source availability deadlines with stakeholders. Simply rerunning with ten times the workers risks harming the application.

## 7. Cloud implementation and observability architecture

AWS CloudWatch can collect supported service metrics and logs and evaluate alarms; SNS or notification integrations can route alerts. CloudTrail records supported AWS API/audit activity and is not the same as job application logs. Distributed tracing tools can help with service calls. Azure Monitor, Log Analytics and related alerting play similar broad roles. For data-product observability, add quality results, catalog lineage, dataset freshness and run/manifest metadata from orchestration and sinks.

Avoid high-cardinality metric labels such as every order_id; use logs or sampled traces for specific records under access controls. Keep metrics at useful time resolutions and retention periods. Separate dashboards for platform operations, dataset reliability and stakeholders. Aggregate metrics by environment, pipeline, dataset, stage and logical interval.

## 8. Practice and interview reasoning

**What metrics matter?** Begin with consumer freshness and correctness targets; add per-stage operational metrics to explain failure. A green job count cannot prove valid data.

**What if a pipeline fails?** Assess impact and last trusted version, check commits/cursors before making changes, distinguish transient from deterministic failures, recover safely, reconcile and communicate.

**Exercise.** Instrument a batch or streaming demo with structured logs, run IDs, counts, lag and publication timestamps. Simulate missing files, slow computation and duplicates. Define two product-level SLIs and alerts that distinguish a delayed run from incorrect output. Write a one-page runbook for each incident and test the recovery workflow without clearing progress arbitrarily.
