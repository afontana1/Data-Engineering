# Case 06 — Healthcare analytics platform

[Case architecture diagram](README.md#06--healthcare-analytics) · [Security and governance](../../11-Security/README.md)

## Problem and scope

A healthcare organization wants analytics across 120 hospitals and clinics, supporting operational reporting, resource utilization, and appropriately authorized analytical use. Assume 6 million patients, 50 million historical medical records, and 250 GB/day of new or changed data, with hourly incremental refresh. Thirty days of raw data at that rate is around 7.5 TB before compression or copies. Data varies in structure and sensitivity, from encounter records and appointments to clinical terminology and other authorized feeds.

First ask who needs which result and why. An operational bed-utilization dashboard, finance report, and patient-level analysis require different attributes, access, historical fidelity and freshness. A centralized analytical platform is not a substitute for clinical care systems or clinically validated decision-making. Confirm required standards, source constraints, purpose, retention, residency and disclosure policies with authorized domain and compliance owners; no generic architecture proves regulatory compliance.

## Ingest and identity

Source systems may provide database changes, controlled file deliveries or authorization-scoped healthcare APIs. Capture source record IDs, versions, amendment/deletion metadata and event timestamps. An API response may reflect a later revision of an encounter, not the original observation; retain approved history when the use case requires it. Avoid loading entire record payloads if only specific approved fields are needed.

Identity is a central modeling challenge. Patient identifiers can be local to each hospital. A source-qualified key prevents accidental collision, while a restricted patient identity mapping can integrate records only under validated matching policy and authorization. Incorrectly linking different patients compromises both accuracy and privacy. Keep uncertain matches separate for qualified review.

## Data model and temporal semantics

Potential facts include one encounter, appointment, procedure, claim movement or observation event, each with precise keys and time semantics. Hospital/facility, provider, date and approved patient attributes can be governed dimensions. An encounter may involve multiple diagnoses, procedures and providers, requiring associative fact/bridge tables or separate facts. Joining them directly at encounter ID can multiply counts.

For bed occupancy, model snapshots or occupancy intervals with admission/discharge timestamps and agreed definitions. Do not count all admissions as occupied beds at a single time. Corrections to clinical records may be recorded after event time; depending on reporting needs, preserve valid-time and recorded-time versions and clearly distinguish corrected from original representations.

## Restricted data architecture

Retain authorized raw data in a restricted storage zone with controlled workload identities, encrypted connections and storage, managed credentials, audit evidence, and approved access paths. Canonical tables should separate direct identifiers or sensitive lookup mappings where possible. Purpose-limited marts expose only required fields; row/column policies and controlled BI exports prevent bypass through alternate data interfaces. De-identified or tokenized datasets require a qualified privacy assessment; removing names alone does not prove anonymity.

Catalog classification, data owners, lineage and retention enable impact analysis and approved deletion/restriction procedures. Consider data in historical snapshots, backups, quarantine, logs, caches and exported reports. Test recovery without reintroducing data that should remain restricted. In cloud terms, S3 or ADLS plus managed transformation and SQL serving can implement these roles, subject to service authorization, configuration and organizational obligations.

## Quality and operations

Validate source manifests, expected facility coverage, key uniqueness, terminology/version mappings, valid temporal relationships and reconciled encounter counts. Rules must respect the actual healthcare domain; a null discharge date may legitimately represent an ongoing encounter. Do not apply blanket null rejection without business context. If one facility feed is delayed, report coverage or hold publication depending on the product's policy.

Measure per-facility arrival, rejected records, unresolved identity mappings, refresh lag, access/audit coverage and restore readiness. Use carefully scoped diagnostic data; do not expose patient details in logs or alert messages. Separate quality incidents from access/security incidents and follow organizational response procedures.

**Interview challenge:** A patient appears under two hospital-local IDs. Explain why joining by name or automatically combining records is risky. Propose a governed mapping approach with source-qualified IDs, provenance and review.

**Build:** Use fully synthetic encounter and appointment records across several facilities. Add a late encounter amendment, multiple procedures and a missing facility feed. Implement a grain-safe utilization report, restricted view, quality gate, and lineage-based correction/replay plan.

## Deep dive: operational report grain and corrections

Consider a facility-utilization product. A raw encounter source may contain one row per encounter change, an appointment source may contain canceled/rebooked appointments, and a procedure source may contain multiple procedures per encounter. Define an analytic encounter table at source-qualified encounter ID, with admission and discharge business timestamps and a version history. A facility utilization snapshot has a different grain: facility, defined resource type and cutoff.

An example occupancy query for a single cutoff is:

```sql
SELECT facility_id, COUNT(*) AS active_encounters
FROM canonical_encounter_as_of_version
WHERE admitted_at <= :cutoff
  AND (discharged_at > :cutoff OR discharged_at IS NULL)
GROUP BY facility_id;
```

This illustrates an interval count only. A clinical/operational owner must confirm encounter eligibility, transfers, bed allocation, concurrent encounters and source completeness before interpreting it as occupancy. It would be incorrect to equate active encounters automatically to occupied beds without the relevant resource relationship. Keep separate facts for encounters and resource allocation where the domain requires them.

A discharge timestamp recorded late can change a past cutoff. The product needs a revision policy identifying whether reports reflect what was known then or corrected effective-time truth. A bitemporal representation can distinguish both. For a partial facility feed, calculate expected coverage and make missing facilities visible; do not interpret incomplete totals as a genuine drop in utilization.

## Deep dive: purpose-limited access and recovery

Draft a role-to-data matrix before deploying. A platform ingestion service may need source credentials and write access to the restricted raw zone. A validated identity service requires mapping access; most reporting transformations should use an approved pseudonymous identifier instead. Facility operations users may need their authorized facility totals, while an approved central analyst may require cross-facility aggregates. None automatically needs unrestricted raw clinical records.

| Access path | Design check |
|---|---|
| Direct file query | Does storage permission bypass governed SQL projection? |
| Cached query or downloaded report | Is scope preserved after query execution? |
| Quarantine and failed task logs | Are sensitive fields minimized and access restricted? |
| Backup restoration | Do restored grants, retention controls and restrictions match policy? |
| Derived analytical data | Is classification reviewed rather than inferred from absence of names? |

For a 250 GB/day feed processed hourly, average batch size is about 10.4 GB. Peak source activity, large encounter amendments and facility delivery schedules can create larger intervals. A source outage should preserve trusted historical reports, distinguish missing data from no activity and provide a controlled replay. Use source IDs and versions to prevent duplicate encounters after restart.

Inject a late correction, duplicate encounter, overlapping identity mapping and unauthorized facility query in a synthetic test environment. Verify temporal behavior, distinct grain and denial logs. A compliance review may require evidence beyond technical testing; work with relevant qualified owners. Data retention and privacy handling are policy decisions, not defaults inferred from the use of encryption.
