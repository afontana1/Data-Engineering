# Case 08 — Multi-tenant SaaS analytics

[Case architecture diagram](README.md#08--multi-tenant-analytics) · [Security](../../11-Security/README.md) · [Cost](../../12-Cost-Optimization/README.md)

## Problem and requirements

A SaaS business serves 5,000 tenants. The analytics platform processes 50 million records/day and 100 GB/day, with hourly dashboard refresh. Average throughput is approximately 579 records/sec, payload about 2 KB/record; tenant distribution is unlikely to be uniform. One enterprise tenant may produce more data than hundreds of small tenants combined.

Each tenant must see only data authorized to it. The platform must support scoped historical reporting, configurable retention/access policy where required, recovery and reasonable cost attribution. Clarify whether cross-tenant aggregate products are permitted, whether tenants require dedicated encryption/compute/storage, and whether geographic or contractual requirements constrain shared resources. Avoid assuming every tenant has identical service levels.

## Trustworthy tenant context and model

Authenticate each producer and establish tenant context from verified credentials or authorized routing, not simply an untrusted tenant_id field. Validate incoming records against that context and include it in source-qualified identities, data contracts, lineage and audit. If order IDs are only unique within tenants, the key is (tenant_id, order_id), not order_id alone. Include tenant context in joins and deduplication keys; a join that crosses IDs from different tenants can create both incorrect metrics and data leakage.

Separate tenant-scoped facts (one tenant/event or tenant/order-line, for example) and tenant-scoped dimensions. Shared reference dimensions may be global only if their content is truly non-tenant-specific and the contract permits it. Views, exports, cache keys, query results, error messages and metrics must preserve the security boundary.

## Isolation patterns

| Model | Benefits | Trade-offs |
|---|---|---|
| Shared tables and compute | Low overhead for smaller tenants, efficient operation | Requires robust tenant-aware policies, keys, tests and resource controls |
| Shared engine, separate schemas or storage namespaces | Easier scoped permissions and maintenance for some cases | Thousands of objects and migrations can add operational burden |
| Dedicated database/storage/compute for selected tenants | Stronger resource and administrative separation | Higher fixed cost, deployment complexity and fleet maintenance |

A hybrid can place standard tenants in shared governed tables and provision dedicated environments for tenants with stronger isolation or performance obligations. Schema separation alone is not a guarantee against privileged access or infrastructure sharing. Enforce permissions at actual storage and query boundaries; prevent direct object access from bypassing row policies. Test authorized and denied paths.

Partitioning physically by tenant can hurt a 5,000-tenant feed if many tenants generate tiny files. A date-based layout with tenant clustering or dedicated namespaces for large tenants may balance pruning and file sizes. Physical layout is not security enforcement.

## Processing, resource fairness and serving

Ingest independently scoped events/manifests; preserve tenant metadata in bronze and validate schema/identity in silver. Build tenant marts by declared grains and publish consistent versions. Backfills and correction jobs must carry explicit authorized tenant scope; prevent accidentally rerunning all tenants due to a missing parameter. Enforce per-tenant rate limits, worker pools, query quotas and concurrency controls as needed. Separate fresh production workloads from large historical backfills.

Assume the largest tenant produces 30% of 100 GB/day. Equal-cost allocation across tenants would misrepresent actual resource consumption. Track attributable ingestion bytes, storage, compute and scans; allocate shared platform overhead through a clear policy. Monitoring should reveal noisy-neighbor effects without exposing other tenants' detailed data to a tenant-facing user.

## Failure and governance

If a producer sends another tenant's identifier, reject or quarantine it in restricted storage with appropriate controls. If a transformation unexpectedly joins across tenants, block publication, assess exposure using lineage and audit, notify authorized incident owners, and repair affected products. Treat isolation defects as security incidents, not merely quality warnings. A tenant-scoped backfill and restore must respect access, retention and deletion commitments.

Define SLOs by tier where applicable; monitor freshness and quality at tenant scope alongside fleet capacity. A global p95 can hide repeated failures for small tenants. Monitor skew, resource queues, cost per tenant/product, and denial/audit evidence. Use secrets/workload identities and separate administrative paths rather than shared credentials.

**Interview challenge:** A large tenant's backfill delays all smaller tenants. Explain isolation, fair scheduling, quotas, partition strategy and possible dedicated compute. Then explain how you verify another tenant cannot access data through raw files, cached queries or exports.

**Build:** Generate synthetic tenants with intentionally colliding order IDs and uneven volume. Implement tenant-aware keys and policies in your selected environment, including negative access tests. Simulate a scoped replay and resource contention. Verify aggregates do not cross tenant boundaries.

## Deep dive: keys, joins and denial tests

Assume two tenants each have an order with order_id 42. The fact key includes verified tenant_id and a business order identity. A product lookup may also be tenant-scoped. A join must include the tenant key even when product identity looks globally unique in test data.

```sql
SELECT f.tenant_id, f.order_id, d.product_name, f.net_amount
FROM fact_order_line f
JOIN dim_product d
  ON f.tenant_id = d.tenant_id
 AND f.product_id = d.product_id
 AND f.event_ts >= d.valid_from
 AND (f.event_ts < d.valid_to OR d.valid_to IS NULL);
```

This query illustrates correct relational scoping and historical matching, not an authorization mechanism. An actual data-layer policy must restrict the caller to authorized tenant contexts derived from trusted identity. Validate exactly one dimension version per fact. A row-filter enforced by a BI tool but bypassable in direct SQL is insufficient.

Test with deliberately colliding order, product and customer IDs across tenants. Verify no cross-tenant matches, no direct raw access, scoped export/download/cache behavior, and restricted error diagnostics. A query cache key should include the authorization scope and data version where relevant, so a cached result cannot cross tenant identities or serve an invalid historical version.

## Deep dive: isolation and workload fairness

The average tenant produces 10,000 records/day under the stated 50 million/day assumption, but suppose one large tenant contributes 30% of all records (15 million/day). Partitioning every tenant into identical compute slots may underutilize resources for small tenants and bottleneck the large one. Use actual per-tenant rates, query patterns and contractual tiers to choose shared vs dedicated resources.

For example, if a large tenant starts a one-year backfill, route it through a bounded backfill queue or dedicated resources. A product freshness SLO for other tenants should remain measurable and protected. Ensure rate limiting and quota accounting use verified tenant context. If a tenant has a specific residency or retention requirement, choose a physical separation strategy that supports it; sharing for cost savings is not sufficient reasoning.

| Operation | Tenant isolation verification |
|---|---|
| Write or replay | Authenticated/authorized tenant context, scoped input and target |
| Query | Data-plane row/column or dedicated resource permissions |
| Export/cache | Scope and security policy preserved outside query execution |
| Backup/restore | Correct tenant dataset and permissions, no unauthorized data restored |
| Deletion/retention | Scope includes derivatives and snapshots under approved policy |
| Operations dashboards | No leaking tenant-specific data to unauthorized callers |

An incident involving a cross-tenant join should hold or withdraw affected output, preserve restricted evidence and route to security owners. Assess which consumers actually received incorrect data and correct downstream copies under authorized procedure. An apparent “data quality” issue may carry security implications.

The most important interview distinction is that physical partitioning, schema names and tenant_id columns are organizational structures; actual enforcement comes from the complete identity, permission and data-access path. Explain the threat model and test negative cases rather than relying on a happy-path demo.
