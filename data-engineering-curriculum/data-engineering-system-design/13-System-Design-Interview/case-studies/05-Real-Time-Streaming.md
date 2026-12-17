# Case 05 — Real-time transaction event processing

[Case architecture diagram](README.md#05--real-time-streaming-platform) · [Streaming chapter](../../04-Real-Time-Streaming/README.md)

## Problem and workload

A commerce platform needs near-real-time operational metrics for transaction events and alerts when certain business thresholds are exceeded. Historical results must be auditable. This is an analytics and monitoring design; it is not the authoritative payment execution or authorization system. Specify whether alerts are informational, and how duplicate or revised signals should be handled.

Assume 50 million events/day, peak 25,000/sec, average event size 2 KB. Average rate is about 579/sec; payload averages 100 GB/day and peak throughput may reach 50 MB/sec. The large peak-to-average ratio means capacity planning must account for burst duration and acceptable lag. A three-day payload retention horizon is about 300 GB or 900 GB with three replicas before compression and overhead.

Set an illustrative target of p95 event-to-output latency below 30 seconds for eligible events during expected peak load, and specify a recoverable archive horizon. Estimate the state cardinality and duration separately from broker storage. A two-hour window with unique IDs at peak could require keeping many millions of entries; benchmark actual rates, encoded state and retention.

## Data path and processing

Producers publish events with stable IDs, account/entity keys, event type, source version if relevant, occurrence time and schema version. When event publication must reflect a database commit, an outbox/CDC pattern avoids inconsistent writes to two separate systems. Kafka or another partitioned durable log buffers events and supports separate consumers for archive, processing and auditing.

Stateful stream processing validates records and updates rolling aggregates by business key/time window. A partition key must balance required per-entity order with volume distribution. A hot account or unknown key may need a different aggregation strategy compatible with semantics. Event time defines business windows; processing time describes system activity. Watermarks bound late-data state. Preserve raw events for data beyond that horizon.

A low-latency sink serves the latest aggregate by stable key/window and version. Use a supported transactional commit or idempotent upsert. If aggregation output is a count representing a whole window, replacing it deterministically can avoid repeated increments on replay. If sink updates are incremental, a durable contribution ID or transaction protocol is needed.

## Reliability of alerts

Do not send an irreversible or externally visible side effect directly from a replayable callback and assume the processor's checkpoint guarantees exactly-once delivery. Instead, write a durable alert intent keyed by a stable business alert ID, then use a delivery worker with its own idempotency and status handling. Define suppression, cooldown, late revision, escalation and ownership semantics for each alert.

When a worker crashes after committing offset data but before receiving acknowledgment, check the sink protocol and checkpoint state; reprocessing should produce the same logical output. Protect source offsets until output has become durable. Checkpoints and state must survive worker replacement according to the engine's recovery requirements. Changing partitioning or state schema can require a deliberate migration and replay plan.

## Capacity and backpressure scenario

During a promotion, rate rises to 25,000/sec while the processor sustains 18,000/sec. In ten minutes backlog grows by 4.2 million events. If input returns to 5,000/sec and capacity remains 18,000/sec, theoretical catch-up takes about 323 seconds (5.4 minutes), excluding overhead. If the freshness SLO cannot tolerate that delay, scale before peaks, reduce per-event cost, improve partition distribution or increase sink throughput.

Inspect broker lag, oldest event age, processor batch time, state size, spill, retry rate, and sink commit latency. Adding consumers beyond partition parallelism may not help. A slow target may be the actual constraint; buffering and controlled degradation are preferable to silently losing events.

## Serving, cost and practice

Continuous processing incurs cost even at low traffic depending on deployment. Evaluate managed log/processor services versus operational effort, retention and recovery. Archive columnar historical data; compare live aggregates with a reconciled batch using equivalent business definitions.

**Interview challenge:** The dashboard is behind while CPU utilization is low. Investigate partition count, hot keys, sink throttling, state checkpoints, network, source-read constraints, and consumer rebalances, rather than assuming more CPU fixes lag.

**Build:** Generate peak bursts and duplicate/out-of-order events; measure delay and backlog. Write a repeatable aggregate and durable alert intent with idempotency. Kill the processor after sink commit, restart, and reconcile the output against a batch computation.

## Deep dive: deterministic aggregates and side effects

A streaming aggregate might expose one row per entity and sliding five-minute window, identified by entity ID and window end. If output mode emits complete updated values, an idempotent sink can replace the existing value under an authoritative processing/version boundary. If the sink receives deltas, replaying a delta twice changes the total incorrectly. Name which output mode and sink contract you are using.

Assume a processor computes a window with $500 settled volume then receives a late $25 event. The new complete value is $525. Writing $525 a second time is safe for this key if version ordering prevents an earlier $500 overwrite. Writing “+25” a second time yields $550 unless the delta has a unique contribution identity or shared transaction mechanism. This is why exactly-once effects require reasoning about the output representation.

Alerts differ from mutable aggregates. If a threshold signal is emitted once and later a correction drops the volume below the threshold, decide whether to send a resolution/retraction or preserve the historical alert. Use an intent record with alert identity, rule version, entity/window and status. A notification worker sends using supported idempotency controls and records outcomes; when its acknowledgment is ambiguous, consult the destination's receipt/identity mechanism rather than blindly resending.

## Deep dive: capacity and time-bound state

Suppose each event belongs to one of 2 million active entities and a rolling window retains one counter per entity per minute for ten minutes. A rough upper-bound model is 20 million counter entries if every entity is active in every minute; at an illustrative 80 bytes/entry, ~1.6 GB raw state before engine overhead, index/checkpoint overhead and copies. Actual occupancy depends heavily on activity distribution. Dedup state, joins and per-event storage add separate costs.

For streaming joins, bound the allowed time relationship. Joining transactions with a secondary stream of outcomes indefinitely can retain unbounded unmatched records. If outcomes normally arrive within two minutes but some take hours, define an online join interval and a later reconciliation path. Track unmatched events and state age, and do not claim that watermark expiration proves an event never matches.

A deployment that changes the state schema may not be compatible with an existing checkpoint. Run a controlled migration or parallel pipeline with its own state and output namespace where appropriate; compare results and lag before switching. A new checkpoint reading “latest” can skip required history; a new checkpoint reading “earliest” can duplicate effects unless outputs are isolated or replay safe.

| Load and fault test | Observable result |
|---|---|
| Peak burst exceeds normal capacity | Backlog grows predictably; age alert triggers before unacceptable delay |
| Hot entity dominates one partition | Per-partition lag exposes skew even if global rate looks healthy |
| Processor dies after sink write | Replay produces no duplicate contribution or alert intent |
| Sink throttles | Backpressure and queue behavior visible; do not advance progress prematurely |
| Late data exceeds state horizon | Reconcile through archive under published revision policy |

For cost, compare always-on peak capacity against autoscaling with warm headroom and buffering. A 30-second SLO during a sudden burst may require pre-provisioning or efficient processing; a five-minute SLO might tolerate slower catch-up. Test representative latency percentiles, including sink completion, not simply broker consumption rate.
