# 09 — Data quality and trustworthy publication

[Course index](../README.md) · [Previous: Performance](../08-Performance-Optimization/README.md) · [Next: Monitoring](../10-Monitoring/README.md)

A pipeline can complete successfully and still produce incorrect data. Quality engineering makes the semantic expectations of datasets explicit, detects violations, prevents unsafe publication, and records how defects were investigated and resolved. It is not only a collection of null checks: it is a reliability mechanism between data producers and consumers.

## 1. Quality dimensions and business meaning

Accuracy concerns agreement with reality or an authoritative reference. A transaction of $10 recorded as $1 is syntactically valid but inaccurate. Completeness asks whether required records and attributes are present. Uniqueness concerns one logical entity/event at its declared grain. Consistency asks whether representations agree across systems or rules. Validity concerns type, format, domain or allowed values. Timeliness measures whether data is sufficiently recent for its intended decision.

These dimensions interact. A table can be fresh but incomplete because a source chunk failed. A complete record count can hide swapped amounts or duplicated keys. A non-null phone number may be invalid. High quality depends on tests that correspond to business risks, not simply generic metrics.

| Data product | High-value rule | Why |
|---|---|---|
| Orders fact | Unique (order_id, line_id) | Prevents double counting |
| Payments | Settled totals reconcile to provider by currency/date | Detects missing or duplicated money movements |
| Customer dimension | Non-overlapping Type 2 intervals per customer | Preserves valid historical joins |
| Clickstream | Event types conform to contract; late rate tracked | Supports usable and transparent session metrics |
| Inventory snapshot | One SKU-location-day and valid availability logic | Prevents ambiguous stock states |

## 2. Data contracts and schema validation

A contract describes schema, key grain, units, nullability, compatibility expectations, freshness/completeness targets, owners and communication process. It establishes responsibility at the producer-consumer boundary. A schema registry can validate record structure but cannot prove a customer's payment amount is correct.

Changes should be assessed for structural and semantic compatibility. A new nullable field may be structurally safe. Changing a timestamp timezone or unit without changing type can break aggregation. Deprecate columns and provide migration time; use contract tests in CI against representative old/new data. A source team should not discover downstream impact through a failed 2 a.m. job.

## 3. Quality gates by layer

```mermaid
flowchart TD
    A["Source extracts and events"] --> B["Landing: manifest and schema checks"]
    B --> C["Silver: standardize, identity, validity checks"]
    C --> D["Gold: grain and business reconciliation"]
    D --> G{"Publication policy satisfied?"}
    G -->|Yes| P["Commit new trusted version"]
    G -->|No| H["Hold publication; retain last valid version"]
    B --> Q["Restricted quarantine"]
    C --> Q
    Q --> I["Triage, fix, authorized replay"]
    I --> C
    M["Metrics and quality history"] -.-> B
    M -.-> C
    M -.-> D
```

At ingestion, validate expected objects, sizes/checksums when supplied, schema compatibility, source bounds and arrival completeness. In silver, check identity, allowed values, consistent units, temporal validity and deduplication. In gold, test business invariants, joins and reconciled aggregates. A failing critical invariant should hold publication, while a minor known optional-field issue may produce a warning or agreed degraded output. Severity thresholds need data owners' approval.

A quarantine is not a trash folder. Record error reason, rule/version, source identity, logical run and restricted payload or pointer. Set an owner, retention, review and replay procedure. Publishing only valid rows may bias aggregates if rejected data are concentrated in a region or customer segment. Report coverage and distinguish complete from partial products.

## 4. Concrete checks with SQL

```sql
-- Duplicate keys at the declared grain.
SELECT order_id, line_id, COUNT(*) AS n
FROM fact_order_line
GROUP BY order_id, line_id
HAVING COUNT(*) > 1;

-- Required values; NULL is not handled by ordinary comparison filters.
SELECT COUNT(*) AS invalid_rows
FROM staged_orders
WHERE order_id IS NULL OR order_ts IS NULL
   OR amount IS NULL;

-- Referential integrity, including missing dimension values.
SELECT COUNT(*) AS orphan_facts
FROM fact_order_line f
LEFT JOIN dim_product p ON f.product_key = p.product_key
WHERE p.product_key IS NULL;
```

Range rules require domain context. Negative payment amounts may be invalid for a positive authorization but valid for a reversal event. Compare `amount < 0` only under the appropriate event type. A uniqueness constraint on order_id is incorrect for order-line grain. Ensure expected null behavior, currency, timezone, and type precision are tested.

For temporal history, test for overlapping effective intervals using a window function or matching versions. Simple current-row uniqueness does not detect overlaps from late corrections. Check that every historical fact resolves to exactly one required dimension version.

## 5. Reconciliation and completeness

Row counts are useful but insufficient. Suppose the source delivered 10,000 events; 100 failed validation and 20 were identified as duplicate deliveries. The expected number of accepted unique rows might be 9,880 only if those categories are mutually exclusive and there are no intentional filters or one-to-many expansions. Define counts at each transformation boundary and explain how counts can change.

Financial reconciliation should compare meaningful sums at matching scope: same currency, recognition event, business date, source snapshot and statuses. A count can match while amounts differ. Control totals, distinct keys, per-group sums, and key-level diffs provide stronger evidence. Hash comparisons can help detect differences if rows are canonicalized consistently and source/target represent equivalent snapshots; they are not business validation.

```sql
-- Illustrative two-sided grouped comparison.
WITH s AS (
  SELECT business_date, currency, SUM(settled_amount) AS total
  FROM source_payment_snapshot
  GROUP BY business_date, currency
), t AS (
  SELECT business_date, currency, SUM(settled_amount) AS total
  FROM fact_payment
  GROUP BY business_date, currency
)
SELECT COALESCE(s.business_date,t.business_date) AS business_date,
       COALESCE(s.currency,t.currency) AS currency,
       s.total AS source_total, t.total AS target_total
FROM s FULL OUTER JOIN t
  ON s.business_date=t.business_date AND s.currency=t.currency
WHERE s.total IS NULL OR t.total IS NULL OR s.total <> t.total;
```

For exact currency decimals, require equality where the business expects it. Where rounding or conversion differs, document tolerance and reconciliation process. Always validate required amount non-nullness separately, since sum ignores nulls.

## 6. Profiling and anomaly detection

Profiling summarizes observed properties such as null percentages, distinct counts, distribution of values, min/max timestamps, row counts and quantiles. It helps establish expectations for unfamiliar sources. Rules detect known violations; anomaly detection identifies departures from normal behavior without requiring an exact threshold for every situation.

A daily order volume dropping 50% could indicate a missing feed, a holiday, or a business decline. Compare relevant day-of-week and seasonal baselines, source-specific counts, and business context. A new product launch may legitimately change distributions. Statistical anomalies are signals for investigation, not automatic proof that data is wrong.

Quality metrics should distinguish truly absent data from no expected activity. Freshness can use latest business event time or expected batch publication; an event stream for rare activities may be idle without being broken. Track pipeline arrival and source heartbeat independently. Low-volume groups require careful thresholds to avoid alert noise.

## 7. Testing strategy and cost

Unit tests cover pure transformation logic: currency precision, dedup ordering, timezone conversions and SCD resolution. Integration tests exercise source connectors, schemas and target transaction behavior with realistic fixtures. End-to-end tests verify the product across boundaries, including retries, partial failures, late data and reconciliation. Contract tests run when producers or consumers change.

Tools such as dbt tests, Great Expectations, Deequ-style checks or cloud quality services can express and record tests. Choose based on the execution context and rule complexity; no library automatically knows business semantics. At scale, scanning an entire table for every rule can be expensive. Validate new partitions and affected keys for incremental jobs, run targeted cross-boundary checks for duplicate keys or historical constraints, and schedule deeper reconciliations based on risk. Approximate metrics may be sufficient for profiling, not for critical uniqueness or financial checks.

## 8. Worked defect investigation

The revenue dashboard rose 27% after a pipeline release. Operational metrics are green. Start by comparing input extract counts and source settlement totals over matching intervals, then inspect stage counts and the transformation diff. Suppose a join to product category changed from one current record to all historical versions. A single order line now matches two versions, inflating revenue.

A critical grain test on gold facts would have held publication. Repair the join to select the dimension as of event time; rebuild affected partitions with pinned inputs and transformation version. Compare counts, key uniqueness, old/new totals, and source reconciliation. Publish a validated corrected version and notify affected consumers of the time range and meaning of the change. Add a temporal join/overlap test and a release fixture reproducing the bug.

Quality recovery is not complete when a job turns green. Correct downstream aggregates, document lineage, assess decisions already made with erroneous data, and verify all dependent products have rebuilt or been informed.

## 9. Practice and interview reasoning

**How do you handle bad records?** First classify the failure and impact. Quarantine and continue only under an agreed completeness policy; fail critical datasets when partial correctness would mislead. Preserve provenance and support controlled reprocessing.

**How do you prove quality?** Combine schema and grain tests, business invariants, source reconciliation, observability and ownership. No single count or “100% passed” score proves truth.

**Exercise.** Build a dataset with missing files, null keys, duplicates, unknown products, overlapping customer history, and valid reversal events. Implement tests with explicit severities. Try publishing when one source is incomplete; prove the last trusted version remains visible. Fix the errors and reprocess only affected data, then document quality coverage and what the checks cannot establish.
