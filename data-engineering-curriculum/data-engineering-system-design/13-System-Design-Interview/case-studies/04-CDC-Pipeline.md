# Case 04 — High-volume change data capture

[Case architecture diagram](README.md#04--cdc-replication) · [CDC chapter](../../05-CDC-Pipeline/README.md)

## Problem and sizing

An enterprise source database is 5 TB. Each day it receives 8 million new records, 3 million updates and 500,000 deletes. Analysts need an hourly current-state replica and, for selected entities, change history. A full hourly extraction would logically scan up to 120 TB/day plus transfer and load costs, and could harm transaction processing. With 11.5 million change events/day, mean rate is about 133 events/sec; if each change envelope averages 1 KB, about 11.5 GB/day payload before logging/replication overhead. Actual peak transaction rate and row sizes must be measured.

Ask whether the target needs cross-table transaction consistency or only eventual per-key state. A current-state replica may collapse changes within an hour; a historical SCD or audit product must retain all material intermediate versions. Clarify deletion semantics, replicated columns, source impact limits, and maximum outage/replay horizon.

## Snapshot and ongoing capture

Use log-based capture appropriate to the source engine, such as a supported DMS or Debezium-based design. Enable and retain the required transaction log information with source-owner approval and restricted credentials. Establish a consistent snapshot and known log position, preserving changes that occur during the initial read. The connector's snapshot protocol should provide a gap-free handoff; do not simply scan before enabling CDC.

A 5 TB initial copy at sustained 100 MB/sec payload throughput takes around 13.9 hours idealized, before source throttling, validation and sink overhead. The source log must remain recoverable through snapshot and any interruption; monitor its growth and avoid endangering source disk capacity. Parallel snapshot chunks need consistent boundary or connector-specific reconciliation guarantees.

Store raw changes durably with table name, source-qualified record key, operation, source position/event index, transaction ordering data, schema version and after/before fields as available. Keep independent checkpoint state for capture and target apply.

## Target update protocol

Stage changes and validate ordering metadata and identity. For current state, select the newest authoritative event per key, and apply it only if newer than the target's version. For history, preserve each valid event in source order, deduplicate delivery attempts using source event identity, and construct effective intervals where required. A change event is not necessarily a full after-image; reconstruct missing fields according to connector semantics.

Consider row A at sequence 10 (insert), 11 (update), 12 (delete). If event 11 is delivered again after event 12, a physical delete without retained latest-version metadata can resurrect A. Maintain a tombstone or durable latest-version state tied to the governed deletion policy. Avoid preserving deleted personal payload merely to maintain a sequence.

When multiple source tables belong to one transaction, a downstream per-key partition log may expose temporary inconsistency. If consumers require atomic cross-table state, buffer and apply source transaction groups or publish a consistent reconciled snapshot. State that requirement explicitly.

## Failure recovery and validation

An apply worker commits an hourly range but fails before registering progress. It restarts with the same input range; version guards or an idempotent transactional write prevent duplicate effects. A stalled connector may lose recoverable log positions if retention expires. Assess archived changes, reinitialize current state from a new consistent snapshot if necessary, and declare any lost historical interval rather than pretending a refresh reconstructs it.

Schema changes need migration handling and registry/catalog updates. Type widening, added fields and primary key changes can have different impacts; test actual connector behavior. Track source commit lag, log retention headroom, capture and apply offsets, target lag, duplicate/stale event counts, connector resource use and reconciliation by stable key range at matched snapshots.

## Trade-offs and exercises

Timestamp polling is simpler for reliable low-risk feeds, but cannot generally observe deletes or all intermediate changes. Log capture adds source logging and connector operational work, pays initial snapshot cost, and preserves a stronger change history. Choose target merge or append according to product requirements.

**Interview challenge:** The snapshot row with status pending arrives after a log event with status shipped. Explain how snapshot boundaries and source versions prevent regression. Then address failure across a source transaction with related records in multiple tables.

**Build:** Write a change generator and two sinks: a current-state replica and append-only history. Inject duplicate changes, out-of-order deletes, schema additions and a deliberate missing sequence (where the source contract permits gap detection). Reconcile against the expected source state and describe how to rebuild safely.

## Deep dive: reasoning with source positions

Use a small example to avoid vague exactly-once claims:

| Arrival order | Entity | Source sequence | Operation | Target visible result |
|---:|---|---:|---|---|
| 1 | A | 10 | Insert pending | A pending |
| 2 | A | 12 | Update shipped | A shipped |
| 3 | A | 11 | Update paid, arrives late | A remains shipped |
| 4 | A | 13 | Delete | A absent; latest sequence retained |
| 5 | A | 12 | Duplicate replay | A remains absent |
| 6 | B | 20 | Insert active | B active |

The current-state replica uses the newest version; the history product must still retain legitimate sequence 11 even though it arrived after sequence 12 if the contract supports source ordering reconstruction. Do not deduplicate by entity key alone in history. If a connector exposes opaque positions instead of numeric per-key versions, use its documented comparison and ordering mechanisms.

An illustrative staging query isolates current-state candidates:

```sql
WITH ranked AS (
  SELECT *,
    ROW_NUMBER() OVER (
      PARTITION BY source_system, entity_id
      ORDER BY source_seq DESC, event_index DESC
    ) AS rn
  FROM staged_changes
)
SELECT source_system,entity_id,source_seq,event_index,operation,payload
FROM ranked
WHERE rn=1;
```

This assumes a meaningful sequence/event_index ordering and a validated full payload for current state. For the target merge, compare the complete authoritative position tuple, retain tombstone/order metadata and advance progress only after successful commit. If the source does not provide full after-images, reconstruct state with the appropriate ordered operations rather than applying only the last patch.

## Deep dive: gap recovery and source operational impact

Imagine the source capture process is down for eight hours while the database changes at peak. A retained log horizon of six hours is insufficient; the connector cannot resume seamlessly from the old position. First determine whether the source has archived log segments and whether the raw change archive covers missing ranges. Do not reset the offset to “latest” just to restore freshness. If gaps cannot be repaired, a new consistent snapshot can rebuild current state but may leave incomplete history. Document missing coverage and affected reports.

A 5 TB source snapshot may compete for database I/O and maintain transaction history. Establish read/snapshot resource limits and monitor source replication slots or log retention with its owners. If initial copying takes 14 hours and the connector buffers ongoing changes, provision recovery capacity to catch up while new changes continue. A two-hour apply outage with average 133 events/sec creates roughly 958,000 events; with 500/sec processing and 133/sec ongoing arrival, ideal drain time is about 44 minutes.

| Test | What to verify |
|---|---|
| Change occurs during initial snapshot | Correct post-boundary state, no gaps or stale overwrite |
| Same source event appears twice | Retain one logical history record |
| Delete followed by stale insert | Target does not resurrect deleted entity |
| Schema changes during replay | Registry/contract versions and parse behavior are correct |
| Target unavailable longer than retention | Explicit gap detection, controlled snapshot/archive recovery |

For an hourly current-state dashboard, compare source and target at compatible snapshots or version boundaries and measure changes missing or unapplied by source range. For history-dependent reporting, verify operation counts and ordering metadata where the connector contract allows. Reconciliation requires more than a generic count of present rows.
