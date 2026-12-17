# 02 — Data warehouse design

[Course index](../README.md) · [Previous: Data lake](../01-Data-Lake-Architecture/README.md) · [Next: Batch ETL](../03-Batch-ETL-Pipeline/README.md)

A data warehouse is a system designed to answer analytical questions consistently and efficiently across historical business data. Unlike an OLTP database that must quickly insert or update individual orders, a warehouse typically performs scans, aggregations, joins, and comparisons across many rows. The defining design decisions are semantic as well as physical: specify what each row represents, how facts describe events, how dimensions provide context, how changes are captured, and how the serving environment meets concurrency and freshness needs.

## 1. From operational transactions to analytical questions

The order application needs to find order 127 and change its status. Finance needs to compare net payment revenue by product category, region, and week across several years. The first operation benefits from normalized tables, selective indexes, and short transactions. The second benefits from curated, denormalized dimensions, columnar storage, compression, and parallel scans.

An analytical warehouse integrates domains so analysts do not have to understand the source systems individually. It can enforce common date definitions, currency handling and customer identities. A lake and warehouse are often complementary: the lake retains source fidelity and supports reprocessing; the warehouse provides optimized and governed SQL access. A warehouse can also be implemented over lakehouse tables if its engines satisfy the serving contract.

```mermaid
flowchart LR
    A["Operational databases and SaaS"] --> B["Raw landing and CDC"]
    B --> C["Staging and conforming"]
    C --> D["Dimensions"]
    C --> E["Facts"]
    D --> F["Dimensional warehouse"]
    E --> F
    F --> G["Data marts / semantic layer"]
    G --> H["Dashboards and ad hoc SQL"]
    I["Quality gates and reconciliation"] -.-> C
    I -.-> F
```

## 2. Grain before schema

The grain is the definition of one row in a fact table. Decide it before naming columns or creating foreign keys. For a sales fact, possible grains include one order, one order line, one payment, or one product per store per day. These are different business processes. If one order has three products and two payment attempts, a direct join between order lines and payments can produce six rows. Summing line revenue then silently doubles it.

A transaction fact at order-line grain could contain `order_id`, `line_id`, `order_date_key`, `product_key`, `customer_key`, `quantity`, `unit_price`, `discount_amount` and `line_amount`. The combination of order and line identifiers must be unique. Payment facts belong at payment-event grain. Compare the two through a carefully defined aggregation or allocation, not a naive row-level join.

Dimensions describe the context of the fact: product, business date, customer, geography, store. Facts are measured events or snapshots. A factless fact table can represent relationships or occurrences, such as student attendance or campaign eligibility, without a numeric measure.

### Measures and additivity

Revenue in a common currency is generally additive across relevant dimensions; account balances sum across accounts at a single instant but not across dates (semi-additive). A ratio such as average order value or margin percentage is non-additive. Store numerator and denominator so totals can be recomputed correctly. Averaging store-level percentages gives each store equal weight irrespective of volume.

Never equate a measure with a business definition solely by its column name. An order amount can be gross, net of discount, net of refund, including or excluding tax, authorized or settled. Write down the recognition event and time zone.

## 3. Star and snowflake schemas

```mermaid
erDiagram
    DIM_CUSTOMER ||--o{ FACT_ORDER_LINE : contextualizes
    DIM_PRODUCT ||--o{ FACT_ORDER_LINE : contextualizes
    DIM_DATE ||--o{ FACT_ORDER_LINE : contextualizes
    DIM_STORE ||--o{ FACT_ORDER_LINE : contextualizes
    FACT_ORDER_LINE {
        string order_id PK
        int line_id PK
        int customer_key FK
        int product_key FK
        int date_key FK
        int store_key FK
        decimal net_amount
        int quantity
    }
    DIM_CUSTOMER {
        int customer_key PK
        string customer_id
        string region
    }
    DIM_PRODUCT {
        int product_key PK
        string sku
        string category
    }
    DIM_DATE {
        int date_key PK
        date business_date
        string fiscal_period
    }
    DIM_STORE {
        int store_key PK
        string store_name
    }
```

In a star schema, each dimension is directly connected to the fact and typically contains denormalized descriptive attributes. For example, a product dimension may include brand, category, category family and product type. This allows a BI analyst to aggregate by any of these attributes using one dimension join.

A snowflake schema normalizes some dimension hierarchies into separate tables, such as product -> category -> department. It can reduce redundancy and centralize hierarchy management, but introduces more joins and makes some BI queries more complicated. Many warehouses choose a star for consumption while maintaining normalized reference data upstream.

```mermaid
flowchart LR
    F["Fact sales"] --> P["Product"]
    P --> C["Category"]
    C --> D["Department"]
    F --> U["Customer"]
    U --> CI["City"]
    CI --> ST["State"]
    ST --> CO["Country"]
    F --> DT["Date"]
```

A conformed dimension is shared consistently across multiple fact tables. A date dimension can serve order date, delivery date and refund date as role-playing dimensions. A degenerate dimension is an identifier retained directly on a fact, such as order number, without a separate descriptive table. A bridge table can represent many-to-many relationships, but allocation or deduplication rules must be explicit to prevent fan-out.

## 4. Three core fact table types

A transaction fact contains each discrete business event. It preserves detail and is useful for exploratory analysis; it can grow rapidly. A periodic snapshot describes a business entity at a regular interval (for example, daily inventory by SKU and warehouse). It answers questions about system state over time and intentionally represents the same entity on many dates. An accumulating snapshot follows a process through milestones: one row per fulfillment workflow with order, shipment and delivery dates updated over time. It is useful for measuring process duration but does not replace an event history.

| Question | Appropriate grain | Reason |
|---|---|---|
| What was sold yesterday? | One sale or order line | Preserves each transaction's amount |
| What stock was available last Friday? | One SKU-location-day | Represents state at the comparison date |
| How long does fulfillment take? | One order fulfillment lifecycle | Captures milestone relationships |

Choose facts by asking what can be observed and how it changes. Do not mix grains inside one fact merely because columns have similar names.

## 5. Slowly changing dimensions and time travel

A natural key identifies an entity in the business domain, such as customer ID. A surrogate key identifies a warehouse dimension row, which may represent a particular historical version of that entity. Natural keys can be reused or changed; source-system-qualified natural keys and identity mappings help integrate multiple sources.

Suppose customer C17 moves from West to East on April 1. Type 1 SCD overwrites the region and is appropriate for corrected descriptions or when only current context matters. Historical sales now appear under East, so it is unsuitable for reports requiring the region at time of purchase. Type 2 SCD inserts a new version and closes the previous version. Use half-open validity intervals `[valid_from, valid_to)` and prevent overlaps.

| customer_key | customer_id | region | valid_from | valid_to |
|---:|---|---|---|---|
| 101 | C17 | West | 2025-01-01 | 2025-04-01 |
| 204 | C17 | East | 2025-04-01 | NULL |

An order in February must link to key 101, even if it arrives after April. A current-region report can separately join the natural key to the current dimension version. A late historical correction may split a validity interval and require impacted facts to be re-keyed or a temporal view to be rebuilt.

```sql
-- Resolve the dimension as of the business event, not load time.
SELECT s.order_id, s.line_id, d.customer_key, s.net_amount
FROM staged_sales s
JOIN dim_customer d
  ON s.customer_id = d.customer_id
 AND s.order_ts >= d.valid_from
 AND (s.order_ts < d.valid_to OR d.valid_to IS NULL);
```

An inner join would drop unknown customers. In production, use validated joins and an explicit unknown or inferred dimension member if permitted, monitor unresolved keys, and resolve them when the dimension arrives.

Other patterns include Type 0 (preserve original value), Type 3 (keep a limited previous attribute), Type 4 (separate current and history tables), and hybrid Type 6 (combine historical versions with selected current and previous fields). These labels are useful shorthand, but requirements for historical and current reporting are more important than memorizing numbers. If both effective business time and the time your system recorded a fact matter, model bitemporal history explicitly.

## 6. Warehouse loading and incremental maintenance

Load source records into a staging area with extract provenance, validate them, conform identifiers and units, and load dimensions before resolving fact keys. A fact load should identify affected partitions or keys and publish a complete logical unit. Deduplicate repeated source records using stable identifiers and authoritative version/order, not arbitrary `DISTINCT`. A merge must present at most one unambiguous source row per target key.

If a report needs reproducibility, record the source snapshot, transformation code version, and warehouse load version. An atomic warehouse transaction or supported table snapshot can publish an update without exposing half a day of revenue. Large loads may stage new tables and swap pointers; exact implementation depends on the database's transaction and DDL semantics.

Late-arriving facts may be merged into an older date partition, while late dimensions may need inferred keys or deferred publication. Corrections and refunds should use a deliberate policy: either update the relevant facts with history or create reversal events. Do not apply the same payment both as an original sale and a net settlement.

## 7. Physical architecture and query performance

Warehouse engines commonly use columnar storage and massively parallel processing. Compute nodes scan separate data blocks, perform local work, exchange data when required by joins or grouping, and combine partial results. Distributed joins can be costly when data with matching keys reside on different nodes.

For a Redshift-oriented design, distribution controls how rows are placed across compute slices. A key-based layout can colocate frequently joined large tables, an all-replicated small dimension can avoid movement at the expense of storage and maintenance, and even/automatic layouts can suit other workloads. Skewed distribution keys leave one worker doing most work. Sort order can improve block elimination and certain joins. These decisions are workload- and engine-dependent; other warehouses implement clustering, partitions, files and compute differently.

Partitioning limits scan scope, sorting and clustering organize blocks, and indexing is a database-specific access structure. No single technique substitutes for the others. Materialized views cache precomputed query results to reduce latency at the cost of refresh work and potentially stale data. Specify whether consumers need live base-table data, an explicitly refreshed view, or a consistent snapshot across multiple marts.

Concurrent BI users and large ELT jobs can compete for resources. Separate workloads through compute isolation, workload management, query limits, refresh schedules or independent serving clusters, depending on the service. Measure p95 query latency, queue time, rows returned and scanned bytes; median alone can conceal overloaded dashboards.

## 8. Worked example: retail revenue mart

Assume 2 million orders/day with an average of three lines, so the order-line fact receives 6 million rows/day. If the compressed average row size is 80 bytes (an estimate to validate), the fact grows about 480 MB/day before metadata, indexes, snapshots and other tables. Three years contains roughly 6.57 billion rows. A dashboard that queries one week versus all years has very different scan and concurrency costs.

Define net merchandise sales as line amount less discounts, and refunds as a separate event measure. Aggregate both at common business-date and product grain before joining. A date dimension encodes fiscal periods. Product and customer dimensions preserve the required historical attributes using SCD Type 2. A daily aggregate can accelerate executive dashboards but must reconcile to detailed facts.

```sql
SELECT d.business_date,
       p.category,
       SUM(f.net_amount) AS net_sales_before_refunds,
       SUM(f.quantity) AS units
FROM fact_order_line f
JOIN dim_date d ON f.date_key = d.date_key
JOIN dim_product p ON f.product_key = p.product_key
WHERE d.business_date >= DATE '2026-01-01'
  AND d.business_date < DATE '2026-02-01'
GROUP BY d.business_date, p.category;
```

Use this result only for a definition that excludes refunds; a finance-ready net revenue product must incorporate settlement/refund rules, currency conversion, and recognition policy. SQL can be syntactically correct while answering the wrong question.

## 9. Architecture trade-offs and practice

**Star vs snowflake?** Favor analytical simplicity when repeated joins dominate consumption. Normalize a hierarchy if it has its own lifecycle or integrity requirements; publish a consumer-facing star if appropriate.

**Why a surrogate key?** It decouples source identity from warehouse version identity, preserves historical context, and enables an unknown member. It does not automatically resolve ambiguous cross-system identities.

**Why not aggregate everything?** Detailed facts enable new questions and reconciliation. Aggregate only selected high-value workloads with a known refresh and lineage contract.

**Exercise.** Model orders with multiple lines, partial payments and refunds. Create customer versions around a region change, including a late-arriving February order. Write tests that ensure unique fact grain, non-overlapping dimension intervals and reconciled revenue. Query as-of-sale region and current region and explain why the answers differ. Then design a daily aggregate and explain how one late refund invalidates it.
