# Data system design template

Use this template for a case study or a real design discussion. Replace assumptions with measured figures and stakeholder-confirmed requirements when possible.

## Business context and scope

Who consumes the data? Which decision will it support? What is the authoritative source, and what is outside our scope? Which business definitions and time semantics must we confirm?

## Functional and nonfunctional requirements

Write observable requirements: source types, data products, required operations and history; freshness, correctness, availability, concurrency, RPO, RTO, privacy, retention and budget. Define each SLI and its measurement window. Record assumptions separately from commitments.

## Capacity and economics

| Input | Assumption/evidence | Calculation or result |
|---|---|---|
| Events/day and size | | |
| Average and peak rate | | |
| Raw/curated daily growth | | |
| Retention, replicas and versions | | |
| Recovery throughput and outage | | |
| Serving concurrency and query size | | |
| Compute, storage, transfers and overhead | | |

Estimate peak traffic, catch-up capacity and the critical path, not simply average volume.

## Architecture and data contracts

Embed a Mermaid diagram directly in the relevant Markdown README. Explain each component's contract and failure responsibility. Describe source consistency, partition keys, event/business time, grain, schema compatibility, source progress, raw manifests and ownership. Identify authoritative and derived products.

## Storage, computation and serving

Explain layout and table formats, transformations, history, publication protocol, consumer latency/concurrency, and alternatives. Walk one normal record, one duplicate, one correction and one delete. Specify whether data is provisional or finalized.

## Reliability and operational model

| Failure | Detection | Safe recovery | Expected effect |
|---|---|---|---|
| Incomplete source | | | |
| Crash before publication | | | |
| Crash after commit before checkpoint | | | |
| Late event or schema change | | | |
| Extended outage / lost source history | | | |

Define backfill scoping, quality gates and business reconciliation, monitoring/SLIs, alert ownership, runbook, and rollback/correction procedure.

## Security and governance

Draw trust boundaries. Describe identities, least privilege, data classifications, storage/network protection, purpose-limited serving, lineage, audit, retention/deletion and tested backup restoration. Identify required reviews.

## Decisions and open questions

| Decision | Alternatives | Rationale and downside | Revisit trigger |
|---|---|---|---|
| | | | |

List unresolved requirements, benchmarks, assumptions needing validation and the smallest useful implementation. Conclude with what you would change at one-tenth and ten-times scale.
