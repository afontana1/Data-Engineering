# Case 01 — Banking data platform

[Case architecture diagram](README.md#01--banking-data-platform) · [System design framework](../README.md)

## Problem and requirements

A retail bank wants consolidated data from core banking, card processing, loans, CRM and mobile banking for finance, risk and customer analytics. Operational systems remain responsible for authorizing and posting transactions; an analytical platform must not be mistaken for the authoritative ledger or a transaction authorization service. Define which records represent committed postings versus authorizations, reversals, pending operations or settlements.

Assume 15 million transactions/day, 4 million active customers and 400 GB/day of total incoming data (including non-transaction feeds). The original workload calls for hourly batch processing and 30-minute dashboard refresh. Clarify the difference: an hourly extraction cannot guarantee new source data every 30 minutes. Propose hourly or more frequent publication for operational analytics and a daily reconciled close for finance, with provisional views explicitly marked.

The average transaction rate is about 174/sec, but total incoming volume is approximately 4.63 MB/sec averaged over a day. At a 10x short burst, capture and downstream systems need substantial headroom. Thirty days of raw retention means about 12 TB before compression, replicas and additional copies. History, backup, key retention, legal holds and restore requirements are separate decisions to confirm with authorized owners.

## Architectural walkthrough

Capture committed database changes with CDC where supported and extract other feeds in bounded batches, respecting production source capacity. Land original change envelopes and settlement-file manifests in a restricted lake. The separation between raw and canonical storage lets the team reproduce the exact inputs to a finance report after fixing business logic. In an AWS implementation, supported DMS or connector-based capture can feed S3 or a durable log; Glue/Spark can process data; Redshift can serve governed marts. Equivalent roles exist in Azure and other platforms.

Conform account, customer, product and currency identifiers with source-qualified keys; do not assume customer IDs are globally unique across core banking and CRM. Separate authoritative posting facts (one posted entry), payment settlement facts (one settlement event), balance snapshots (one account per business cutoff), and loan snapshots. A current balance is semi-additive across dates; adding yesterday's and today's balance is not revenue.

Money should use fixed-precision decimals and explicit currency. Convert only through approved rules and historical exchange rates. Model reversals as recognized events where the source ledger does so. A customer's current risk classification may differ from the classification at the time of a transaction; historical reporting may need effective-time dimension versions.

## Quality and publication

Set a business date, timezone and cutoff for each product. Capture source positions or manifests and reconcile the expected record groups against source control totals at compatible snapshots. The same number of postings does not prove correctness if amounts or currencies differ. For a ledger extract where debit/credit balance is a relevant source invariant, validate it at the intended journal/transaction grain, not across arbitrary filtered data.

A financially material discrepancy holds the affected report release and triggers the owner. Keep the last reconciled version visible with freshness status. An analyst can inspect a restricted exceptions queue without seeing broader personal information than necessary. Near-live metrics should be labeled provisional and should not be substituted for finalized finance.

## Reliability and restricted stewardship

Use read-only least-privilege source connections, workload identities, managed credentials and encrypted storage/transport. Classify restricted records and expose purpose-limited marts; avoid exporting unneeded contact details or payment credentials. Audit access and lineage, retain required versions under approved policy, and test restoration. Requirements depend on the applicable organization and jurisdiction; the architecture is not itself a certification.

If a batch fails after target commit but before updating progress, use logical batch identity and versioned/idempotent application to prevent duplication. If a CDC log segment is no longer retained, determine whether the raw archive covers the missing changes. A new snapshot may restore current state but cannot prove intermediate history was recovered. Reconcile impacted periods and inform data owners of gaps.

A daily close should have a declared deadline, source cutoff, quality release gate, and RPO/RTO. Track source commit-to-target lag, extraction coverage, reconciliation discrepancies, publish deadline, and downstream query availability. Backfill historical data using pinned source/currency/dimension versions without competing for resources needed to publish today's report.

## Trade-offs and interview follow-ups

| Choice | Reason and limitation |
|---|---|
| Hourly batch for stable finance inputs | Simpler bounded reconciliation, but delayed provisional insight |
| CDC for committed changes | Less source scan work; initial snapshot, retention and transaction order complexity |
| Dedicated warehouse for reporting | Predictable BI access; incremental load and duplicate storage costs |
| Controlled raw history | Supports audit/replay; sensitive retention and access risks must be governed |

**Challenge:** A posted debit is captured but its associated credit has not yet reached a downstream table. Explain whether your target preserves source transaction atomicity, and if not, how provisional reports avoid treating partial data as finalized. A strong answer specifies transaction metadata or snapshot boundaries, reconciliation and publication criteria.

**Challenge:** A reconciliation fails only for one currency after an exchange-rate update. Trace business definitions and rate versions before tuning infrastructure.

**Build:** Create a synthetic ledger with postings, settlements, reversals and customer region changes. Duplicate one event, introduce a late reversal, and remove one source partition. Show that incorrect totals never become a finalized report and that the corrected historical result can be reproduced.

## Deep dive: a reconciled reporting contract

Define three related data products rather than a single “transactions” table. An activity feed contains authorized source observations and supports provisional monitoring. A posted-entry fact represents ledger entries at a declared grain. A settlement fact represents external settlement outcomes at another grain. The finance product consumes a reconciled snapshot of relevant facts and identifies statement date, accounting cutoff, source bounds, currency and report version.

| Product | Grain | Example invariant |
|---|---|---|
| Ledger entry | Source/journal/entry identifier | Unique key, accepted currency and signed amount |
| External settlement | Provider/settlement event identifier | Reconcile statement amount and movement type |
| Balance snapshot | Account, currency, business cutoff | Exactly one snapshot per eligible account at cutoff |
| Finance release | Report version, business date | Expected inputs and reconciliation approval recorded |

Suppose the ledger contract uses debit and credit as separate positive fields and requires each committed journal to balance per currency. Use a gate similar to this only for the complete applicable journal scope:

```sql
SELECT journal_id, currency,
       SUM(debit_amount) AS debit_total,
       SUM(credit_amount) AS credit_total
FROM staged_posted_entries
GROUP BY journal_id, currency
HAVING SUM(debit_amount) <> SUM(credit_amount);
```

Separately validate non-null amounts, unique entry keys and complete journal membership; an empty or partially filtered population can mask defects. Some systems represent signed amounts or cross-currency accounting differently, so translate this illustrative rule to the actual source contract. Comparing arbitrary accounts or filtered subsets is not a legitimate balancing test.

A journal with an entry arriving late must not become part of a finalized release until its complete group or source-consistent snapshot is established. Record the release's input identifiers and currency-rate versions. If a stakeholder asks why a month changed after a correction, the difference should be traceable to a posting or reconciliation adjustment rather than the changing contents of a staging table.

## Recovery and sizing drill

Assume the hourly ingest has 16.7 GB of average data and a planned 30-minute completion window. The end-to-end payload processing rate is about 9.3 MB/sec, before peak, decompression and overhead. If processing capacity falls to 5 GB per half hour for a two-hour incident, accumulate backlog and estimate catch-up while new data continues. Choose capacity and recovery policy separately for the provisional feed and finalized close.

For disaster recovery, ask whether all committed source changes are replayable from archives and whether the warehouse can be restored within the business deadline. Backups alone do not prove RTO: test restoring metadata, data, access grants and dependency versions. Do not expose restricted production data in recovery tests without approval.

| Fault injected | Expected response | Evidence of success |
|---|---|---|
| One source statement is absent | Final release waits with explicit missing-input status | Manifest completeness and no new release |
| Same committed posting is replayed | Event identity prevents duplicate fact | Stable counts and debit/credit totals |
| Account dimension corrected retroactively | Rebuild relevant historical mapping and affected reports | As-of join and reconciliation |
| Warehouse publisher crashes after commit | Detect release ID or safe retry | Only one logical release |
| Privileged export request exceeds allowed purpose | Deny or request approved access | Audit/access decision record |

An interviewer may challenge why both history and a warehouse are necessary. The answer is workload-specific: retaining approved source observations supports replay and investigation, while warehouse marts provide controlled access and reporting concurrency. When obligations prohibit storing some raw fields, the ingestion contract must preserve only what is authorized and necessary. Optimize for a trustworthy record of financial data, not merely the highest ingestion rate.
