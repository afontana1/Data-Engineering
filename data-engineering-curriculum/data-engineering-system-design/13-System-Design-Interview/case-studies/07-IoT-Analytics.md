# Case 07 — IoT telemetry analytics

[Case architecture diagram](README.md#07--iot-analytics) · [Streaming](../../04-Real-Time-Streaming/README.md)

## Problem and sizing consistency

A fleet of 100,000 devices sends temperature, status, power and other authorized telemetry every five seconds. Operators need recent device state and aggregate trends while engineering needs historical diagnostic data. Some devices disconnect or upload delayed batches; network arrival is not a reliable occurrence clock.

Nominal throughput is 100,000 / 5 = 20,000 events/sec if every device is active, or 1.728 billion/day. The original case assumes roughly 1 TB/day, implying about 579 bytes per event using decimal units. Higher serialized sizes or reconnect bursts increase the volume. At 1 KB/event, the nominal payload would be 1.728 TB/day. Distinguish nominal rate from peak: 20,000/sec is the steady rate under stated assumptions, not necessarily a true burst ceiling. Thirty days at 1 TB/day requires about 30 TB raw before compression/copies.

## Device ingestion and contracts

Devices send authenticated requests through an appropriate gateway or broker, with device identity, sensor ID, event time, sequence number or stable event ID, measurement type/unit and firmware/schema version. A device may restart and reset its sequence, so use an identity such as device, boot/session epoch and sequence if supported. Avoid deduplicating based solely on a timestamp because multiple sensors can report at the same time.

Use a partitioned durable log and key by device or another requirement-driven partition key. Uneven fleets or overloaded gateways create hot keys and reconnect bursts. Allow producers/gateways to buffer safely according to data-loss requirements and respect backpressure. Protect device credentials and isolate the ingestion trust boundary; one device must not impersonate another.

## State, time and physical design

Retain raw telemetry in object storage and process events using event-time windows. A current-state table keyed by device/sensor should reject stale replacements when authoritative ordering information indicates an older event. Historical telemetry fact grain may be one reading per device/sensor/sequence. Dimensions describe device model, location, calibration or ownership with effective history when required.

Store value and unit explicitly; inconsistent firmware may report different units or encode sensor error values. Normalize with approved conversion rules and retain provenance. For noisy measurements, range and rate-of-change checks may detect anomalies, but plausible abnormal values should not automatically be discarded; operational interpretation requires domain expertise.

Windowed aggregates (e.g., average/min/max readings per device per minute) reduce analytical scan costs but must handle missing samples, irregular sampling and late arrivals. A simple mean of measurements is not necessarily a time-weighted mean. Define missing device state and whether absence means offline, no event, or unknown. Raw telemetry allows later correction and analysis.

## Late arrivals, alerting and recovery

A device disconnects for two hours, then sends all buffered readings. The live dashboard might show the last known state with a stale label; incoming historical events should not overwrite a newer state incorrectly. Choose an online lateness horizon based on observed arrival distributions and memory/state constraints. Events outside the horizon can be reconciled into historical summaries via batch replay.

Alerts are keyed and governed so replay does not trigger repeated notifications. Track telemetry age, active device coverage, backlog, rejected/duplicate records, state size and output latency. A high average ingestion rate does not prove all devices are reporting; measure per-fleet expected coverage with meaningful exclusions for decommissioned or inactive devices.

Partition archived telemetry by a bounded date/hour strategy suited to queries and file sizes; partitioning by every device may generate too many small files. Storage retention and cold archive should reflect diagnostics and restore objectives. Preaggregate common fleet dashboards and retain needed detail.

**Interview challenge:** After reconnecting, a subset of devices emits a large batch and one log partition lags. Explain local buffers, key skew, partition parallelism, sink capacity and catch-up strategy; do not discard readings silently.

**Build:** Simulate devices with clock skew, sequence resets, missing measurements, offline bursts and duplicate sends. Produce latest state and hourly aggregates, compare event-time and arrival-time behavior, and test recovery after a stream crash.

## Deep dive: device sequence, calibration and event-time summaries

A temperature reading at 12:00 arrives at 12:10 after a more recent reading at 12:05. A latest-state table should not replace a valid newer reading solely because the old one arrived last. Use a source-authoritative sequence or event-time/version policy appropriate to the device contract. If device clock is unreliable or sequence resets, include authenticated device identity, sensor, boot/session epoch and sequence, then distinguish time of occurrence from arrival.

| Device | Boot epoch | Sequence | Occurred | Arrived |
|---|---|---:|---|---|
| D1 | A | 102 | 12:00 | 12:10 |
| D1 | A | 103 | 12:05 | 12:05 |
| D1 | B | 1 | 12:12 | 12:12 |

A simple numeric comparison of sequences would reject the legitimate new boot sequence 1. A boot identifier alone does not necessarily provide chronological order, so establish a trusted epoch ordering or use a validated server/device session protocol. Historical readings should be deduplicated by their stable identity and remain in their event-time window.

Measurement values need calibration/unit context. Firmware revisions may change units, scale or missing-value sentinels. A temperature reading should carry unit and schema/calibration context; standardization belongs in validated transformations. A time-series average from regularly sampled data is different from an average under sparse or irregular sampling. If time-weighted averages are required, define interpolation or hold-last-value rules with domain owners and bound gaps.

## Deep dive: files and reconnect burst sizing

At 100,000 devices and 20,000 events/sec nominal, a ten-minute outage affecting 10% of devices buffers approximately 1.2 million readings (10,000 devices × 600 sec / 5). If they all reconnect in the next 30 seconds, the catch-up alone is about 40,000/sec in addition to live traffic. Shape reconnect uploads or provision measured burst capacity, keeping required recoverability and device resource limits in mind. A partitioned ingress must handle key distribution, and processors/sinks must sustain actual workload.

Storing one separate object per device per minute would produce roughly 144 million objects/day under nominal device activity. This is usually unattractive for analytics because files are tiny and metadata/open overhead dominates. Batch or stream writers should group by bounded time partitions and suitable shard/layout parameters, then compact as needed. Queries for a fleet and time range may benefit from clustering by device while maintaining healthy file sizes.

| Failure experiment | Expected design response |
|---|---|
| Lost connection and delayed readings | Buffer if supported, mark live state stale, reconcile history |
| Duplicate upload after retry | Stable device/session/sequence identity prevents duplicate contribution |
| Device reset | New trusted session/epoch, no incorrect rejection of valid reset events |
| Firmware unit change | Contract handling and validation; no unreviewed mixed-unit aggregation |
| Gateway outage | Recover through durable input/archive under declared RPO |

The key architecture trade-off is how much individual telemetry to retain online versus archived and aggregated. A frequent dashboard may only need minute-level summaries, but diagnostics can depend on full-resolution history. Define retention by purpose and tested recovery, not merely file size.
