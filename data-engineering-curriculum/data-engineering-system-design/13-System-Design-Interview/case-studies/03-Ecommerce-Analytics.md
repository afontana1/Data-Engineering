# Case 03 — E-commerce analytics

[Case architecture diagram](README.md#03--e-commerce-analytics) · [Warehouse](../../02-Data-Warehouse-Design/README.md) · [Modeling](../../07-Data-Modeling/README.md)

## Problem and assumptions

An online retailer needs a trusted analytical view of sales, refunds, customer behavior, fulfillment and inventory. Assume 8 million registered customers, 2 million orders/day, 250 GB new mixed-source data/day, 30 TB historical data, and hourly dashboard refresh. At three lines per order, the order-line fact grows by around six million rows/day. Average mixed payload throughput is roughly 2.9 MB/sec; one hour of accumulated data averages about 10.4 GB, but promotions introduce peaks and source systems may deliver larger batches.

Clarify whether an order represents gross merchandise value, paid revenue or finalized settlement. An item placed in a cart is not a purchase; a submitted order may cancel; a single order can contain multiple products, discounts, partial refunds and currencies. Finance, marketing and product users may need distinct metrics. Agree grain, time zone, cutoff and business definitions.

## Ingestion and models

Capture orders, items and payments through reliable incremental extraction or CDC; land supplier catalogs and partner settlement files by manifest. Preserve source positions, arrival time and schema versions. Conform sources in silver: stable order/item keys, product/customer identity mapping, amount precision, currency, status and dates. An AWS realization might use S3, Glue/Spark and Redshift; an Azure architecture can use ADLS, Databricks/Data Factory and SQL serving. Technology selection comes after choosing the data model.

| Table | Grain | Key measures / timing |
|---|---|---|
| fact_order_line | One ordered line/version policy | Quantity, gross, discount, line net |
| fact_payment_event | One recognized payment movement | Authorized or settled amount with type |
| fact_refund | One refund movement | Refund amount and event date |
| fact_inventory_snapshot | SKU-location-business date | Quantity at cutoff |
| fact_fulfillment | One shipment or fulfillment lifecycle | Milestone timestamps |
| dim_customer / product | One effective entity version | Region, segment, category, effective interval |

A product moved from category A to B last month. A historical order should join the category at its event time if sales-by-original-category is the requirement. Type 2 dimensions preserve that context; a current-category view can provide a different valid question. A late dimension is handled with an agreed unknown/inferred member and later correction rather than losing the fact silently.

## Preventing business-grain errors

For one order with two items ($30 and $70) and two settlement movements ($60 and $40), joining facts directly on order_id yields four rows. Summing either measure gives $200 rather than $100. Aggregate each fact to the common comparison grain before joining, or model a validated allocation of payments/refunds to order lines if reporting at SKU grain requires it. Do not proportionally allocate without business approval.

Daily inventory balances are semi-additive. Average order value should be total eligible revenue divided by distinct eligible orders, not the simple average of store averages. Revenue in multiple currencies cannot be added directly; define a conversion policy and rate date, and reconcile in original currency first where needed.

## Process, serve and scale

Run hourly intervals with stable source cursors and complete manifests. Apply version-aware changes in silver and identify affected business dates. Build/rebuild only impacted fact partitions and gold aggregates. Refunds may arrive weeks after a sale; a return metric by refund date differs from restated sales for the original sales date. Publish definitions separately and document revision policies.

Partition large tables by commonly filtered dates, choose clustering/sort/distribution based on query plans and join patterns, use columnar formats and compact small files. High-concurrency dashboards may benefit from a materialized daily product/store aggregate, while analysts retain detailed facts. Reserve compute or workload controls so a historical promotion backfill cannot starve live hourly reports.

## Trust and recovery

Reconcile counts and currency-level amounts to source snapshots; test fact keys, dimension intervals and unresolved dimensions. If a category dimension unexpectedly contains two active rows, hold affected publication to avoid fan-out. Raw data and pinned versions allow replay. A retry after a commit must safely recognize already published output; a failed quality check keeps the last valid version with stale status.

Use restricted raw customer access, purpose-specific views, tenant/role policies where appropriate, encrypted storage and audit records. Monitor freshness at business date, count/reconciliation differences, schema compatibility, query latency and cost per dashboard refresh.

**Interview challenge:** Sales reports rose after a dimension migration, but source orders did not. Investigate join cardinality, effective interval overlap, duplicate events and amount definitions before adding compute. Explain how tests and reconciled releases detect the issue.

**Build:** Implement the tables above in a small SQL engine. Model partial payment, two shipments, refund, and category change. Show correct daily measures, no fan-out, historical and current category reports, and how a late return updates the right aggregate.

## Deep dive: product definitions and temporal corrections

Build a metric specification before implementing the mart. “Daily sales” may mean ordered merchandise net of discounts on order date. “Collected revenue” may mean settled payment movements on settlement date. “Net sales after refunds” could be refunded on refund date or restated against original sale, depending on recognition policy. These can differ legitimately. Include the metric owner, numerator/denominator, time zone, statuses, currency treatment, exclusions and revision policy.

| Record example | Intended grain | Reporting treatment |
|---|---|---|
| O1, line 1, SKU-A, $30 | Order line | Ordered merchandise on order date |
| O1, line 2, SKU-B, $70 | Order line | Another ordered line, not a separate order |
| P1, O1, $60 settled | Payment event | Settlement-date movement |
| P2, O1, $40 settled | Payment event | Separate settlement |
| R1, P2, $10 refund | Refund event | Refund-date or original-sale adjustment per contract |

A warehouse release may calculate order-level comparison without multiplying line and payment facts:

```sql
WITH merchandise AS (
  SELECT order_id, currency, SUM(line_net) AS order_net
  FROM fact_order_line GROUP BY order_id,currency
), settlement AS (
  SELECT order_id,currency,SUM(signed_settled_amount) AS collected
  FROM fact_payment_event GROUP BY order_id,currency
)
SELECT m.order_id,m.currency,m.order_net,s.collected
FROM merchandise m
LEFT JOIN settlement s
  ON m.order_id=s.order_id AND m.currency=s.currency;
```

These amounts may legitimately differ due to taxes, shipping charges, refunds, pending payments, discounts or recognition timing. A data quality rule should model expected reconciliation components rather than blindly fail every mismatch. For order-level discounts allocated to lines, define a deterministic rounding/residual policy and ensure allocated sums equal source amounts.

If the dimension's category changed on May 1 but a March sale is corrected in June, determine whether the correction should rejoin the dimension as of March or use an already assigned valid version. Type 2 overlaps and missing intervals require separate tests. One approach to restating a historical product is to locate affected fact keys and rebuild relevant aggregates using authoritative event-time definitions and a release-specific input snapshot.

## Deep dive: scaling and release behavior

At six million lines/day and an assumed compressed 80 bytes per row, detail fact storage grows by about 480 MB/day, separate from 250 GB/day mixed raw ingest. Three years accumulates roughly 526 GB of that hypothetical fact alone, or 6.57 billion rows; verify both row size and real retention. Query concurrency, joins and scan patterns matter more than total storage alone.

A dashboard that scans 30 days of detailed fact every hour may benefit from a daily conformed aggregate, refreshed only for affected business dates. Product-specific aggregates must support refunds and dimension behavior correctly. Keep detail for drilldown and reconciliation. Choose a warehouse serving layout based on measured join distribution and common predicates; dashboards with high concurrency may need isolated compute from ELT.

| Fault/change | Required result |
|---|---|
| Promotional peak raises orders 10x | Capture safely; prioritize hourly readiness and scale measured bottleneck |
| Source replays previous hourly extract | Staging identity and upsert/partition replacement prevent duplicates |
| Late refund affects past date | Recompute the defined reporting product and communicate restatement |
| Overlapping product dimension intervals | Hold affected gold output, repair interval, test fact resolution |
| Warehouse is unavailable | Preserve source/raw progress, recover safely and catch up |

A strong design walkthrough mentions users: later historical corrections may change a metric already discussed by an executive. Preserve release metadata and provide revision visibility, rather than silently changing a dashboard with no explanation.
