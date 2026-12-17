# SQL interview guide: reasoning from rows to results

[Practice index](README.md) · [Modeling chapter](../../07-Data-Modeling/README.md)

SQL interviews assess whether you understand relational semantics, not just syntax. Work from a known grain, describe the result of joins and filters, and test edge cases. Use small hand-written examples to prove your result before optimizing.

## 1. Logical query evaluation, WHERE and HAVING

SQL's logical processing order is broadly FROM/JOIN, WHERE, GROUP BY and aggregate computation, HAVING, SELECT/window expression processing as defined by the engine, DISTINCT, ORDER BY and limiting. Physical engines are free to reorder legal operations while preserving results. WHERE filters input rows before aggregation; HAVING filters groups after aggregation.

```sql
SELECT customer_id, SUM(amount) AS total
FROM payments
WHERE status = 'settled'
GROUP BY customer_id
HAVING SUM(amount) >= 1000;
```

This asks for customers with at least 1000 in settled payments in the selected scope. Filtering the amount in WHERE would instead exclude small payments before summing. If different currencies exist, the result is misleading without grouping or conversion.

## 2. Joins, cardinality and NULL

An inner join returns matches; a left join retains rows from the left even when right columns are null. A full outer join includes unmatched records from both sides, useful for reconciliation. A cross join forms all combinations. Joins do not guarantee one output row per left row; a many-to-many join expands results.

A filter on the right side of a left join in WHERE can eliminate unmatched rows, effectively changing its semantics. Put a right-side condition in ON when unmatched left rows must remain.

```sql
SELECT o.order_id, p.payment_id
FROM orders o
LEFT JOIN payments p
  ON o.order_id = p.order_id AND p.status = 'settled';
```

A left join can still produce multiple rows per order. Aggregate at order grain before joining when appropriate. NULL represents unknown/absent value and comparisons involving NULL commonly evaluate UNKNOWN. Use IS NULL explicitly. COUNT(*) counts rows, COUNT(column) counts non-null values, COUNT(DISTINCT column) counts distinct non-null values. NOT IN can produce surprising UNKNOWN results if the subquery contains NULL; NOT EXISTS is often clearer for anti-joins.

## 3. Window functions and deterministic deduplication

Windows compute a value across related rows without collapsing them. PARTITION BY defines groups, ORDER BY defines order, and frames define which rows participate. ROW_NUMBER gives a unique number per partition (ordering ties must be resolved for deterministic selection); RANK leaves gaps after ties; DENSE_RANK does not. For scores 100, 100, 90, ranks are 1,1,3 and dense ranks 1,1,2.

```sql
WITH versions AS (
  SELECT *,
         ROW_NUMBER() OVER (
           PARTITION BY order_id
           ORDER BY source_version DESC, event_id DESC
         ) AS rn
  FROM order_changes
)
SELECT order_id, status, source_version
FROM versions
WHERE rn = 1;
```

Use an authoritative per-key source version and a stable tie-breaker; detect conflicting same-version payloads. Do not pretend DISTINCT chooses the newest record. If no stable ordering exists, ask for additional source metadata.

A running total needs explicit order and frame. Ordering by date alone may not distinguish same-day transactions, so aggregate daily totals first or add a unique sequence. A ROWS frame counts rows; RANGE can group peers depending on engine semantics. For moving averages, a seven-row frame is seven rows, not necessarily seven calendar days when dates are missing.

## 4. Historical joins

For Type 2 customer history, join an order timestamp into the half-open dimension interval, not the current row. Then validate exactly one matching historical version. An overlapping interval can duplicate orders; a missing interval may drop them if inner-joined.

```sql
SELECT f.order_id, c.region
FROM fact_orders f
LEFT JOIN dim_customer c
  ON f.customer_id = c.customer_id
 AND f.order_ts >= c.valid_from
 AND (f.order_ts < c.valid_to OR c.valid_to IS NULL);
```

A data engineering interviewer may ask how to test this join. Construct orders immediately before and at a change boundary, unmatched customer IDs, and overlapping versions. Verify key counts, resolved version selection and null handling.

## 5. CTEs, aggregation and distinct counts

A CTE names a query expression and can clarify staged logic. Whether it is materialized, inlined or reused is engine-dependent. A CTE does not inherently improve speed. UNION ALL concatenates rows, while UNION removes duplicates at additional comparison/sort/hash cost; use UNION only when deduplication is the intended semantics.

Monthly unique users are not the sum of daily unique users. Maintain detail/membership or use an approved approximate distinct method with an error contract. Average percentages need appropriate weights; compute total numerator divided by total denominator. Protect division by zero explicitly using NULLIF or engine-equivalent logic.

## 6. DML, keys and database design

DELETE removes qualifying records; TRUNCATE typically removes all rows using engine-specific semantics; DROP removes an object definition. Transaction rollback, triggers and privileges vary by database, so do not claim universal behavior. Normalization mitigates update anomalies; star and snowflake structures facilitate analytical consumption. Primary keys define identity, foreign keys constrain relationships, and surrogate keys can identify versions.

Indexes can speed selective access at storage/write-maintenance cost in engines that implement them. Warehouses and lake engines may depend more on columnar scans, partitions, clustering, statistics and parallel distribution. Query plans and observed costs, not generic “add indexes”, guide optimization.

## 7. Practical exercises and expected reasoning

**Top three products per category:** aggregate sales at product/category grain, then rank within category. Decide whether to include ties (RANK/DENSE_RANK) or exactly three rows (ROW_NUMBER with stable tie-break).

**Detect missing daily feeds:** join an expected calendar and source list to observed complete manifests and find missing combinations. Do not assume a date with no rows signifies absence if legitimate zero activity is possible.

**Find duplicate payments:** group by stable payment event ID and inspect conflicting payload/version. Reconcile amounts by currency and settlement date; avoid removing distinct legitimate attempts.

**Compare current and historical region revenue:** use as-of dimension joins for historical region, and a separate current lookup for current region. Explain why both can be correct.

Practice these queries with examples that contain nulls, duplicate keys, one-to-many relationships, empty groups, late facts and mixed currencies. A strong SQL answer gives the intended result, the reasoning, the edge cases, and a plan-based measurement of performance.

## 8. Practice drill: compare facts without fan-out

Use two order-line rows O1/A/$30 and O1/B/$70 and two payment rows O1/P1/$60 and O1/P2/$40. Manually enumerate the direct join rows and show that totals double. Then independently aggregate lines and payments to order/currency before joining. Add a second order with no payments and decide whether zero and null mean the same thing to the report. Introduce a partial refund and choose its event or recognition date according to an explicit metric definition.

For a performance follow-up, inspect the query's actual plan on a larger synthetic version. Does it scan unneeded rows and columns, multiply records before grouping, redistribute data across nodes, or sort large intermediate results? Compare solutions on both correctness and measured resource use. Ask which database supports indexes, partitions or clustering instead of assuming the same optimization applies everywhere.
