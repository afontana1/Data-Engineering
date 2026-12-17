# 12 — Cost optimization and workload economics

[Course index](../README.md) · [Previous: Security](../11-Security/README.md) · [Next: System design interviews](../13-System-Design-Interview/README.md)

Cost optimization aligns the money and operational effort spent by a data platform with the value and reliability of its products. It is not a race to the smallest bill: processing more slowly could violate a business deadline, aggressive data expiration could prevent recovery, and eliminating quality checks could create costly errors. The aim is to meet correctness, security, recovery, freshness and latency requirements with the simplest economically sustainable architecture.

## 1. Build a cost model before choosing services

A data system's cost includes storage, storage/API requests, ingestion and networking, compute, orchestration, warehouse queries, monitoring, backup/replication, licenses and operational effort. Some charges depend on provisioned time, some on consumed compute, some on bytes scanned, and others on data transfer or request counts. Cloud pricing depends on region, contract, service tier and time, so the following examples use deliberately hypothetical rates rather than vendor prices.

For a monthly estimate, calculate the unit drivers separately:

```text
storage cost = average billable GB-month × storage rate
processing cost = worker-hours or compute units-hours × rate
scan cost = billed bytes scanned × rate per TB
transfer cost = billable transferred GB × rate
request cost = operation count × charge per operation
platform cost = sum of these plus licenses, backups and operational overhead
```

Distinguish decimal GB/TB from binary GiB/TiB where pricing units differ. Use compressed measured data volume rather than raw input assumptions for steady-state estimates. Account for temporary staging, snapshot-retained files, copies, replicas, logs and catalogs. A 30-day retention estimate is not the same as the first month after launch; storage grows until the retention horizon fills.

| Cost driver | Evidence to collect |
|---|---|
| Storage | Bytes by layer, classification, retention, replicas, object versions |
| ETL | Runtime, worker count/type, attempts, data processed |
| Streaming | Broker retained bytes, partition/compute settings, peak throughput |
| Warehouse | Query frequency, concurrency, runtime, scanned bytes, idle compute |
| Transfer | Source/target region, cross-zone or cross-region paths, egress |
| Observability | Log ingestion, metric cardinality, retention, query volume |

## 2. Storage layout, compression and lifecycle

Columnar formats and compression can reduce both stored bytes and scanned bytes. If a source feed is 200 GB/day of JSON and validated Parquet averages 60 GB/day, the reduction is 70%. But bronze may still retain the original files for replay and audit. Saving silver bytes does not remove raw storage automatically.

A date partition can allow typical queries to scan just their time range, reducing query cost and runtime. Too many fine-grained partitions or tiny files increase listing, object requests, scheduling and metadata work. Compaction consumes compute and produces new file versions, sometimes temporarily increasing storage; compare maintenance cost with repeated query savings.

Data lifecycle policies can transition infrequently accessed objects to cheaper storage classes or remove them after an approved period. Cooler tiers may have retrieval charges, minimum-duration charges or restore delays. A cheap archive is a poor choice for data needed to recover within one hour if restore cannot meet that objective. Evaluate retention requirements, actual read frequency, restore procedures, snapshot expiration and approved deletion policies together.

## 3. Compute economics and right-sizing

A provisioned cluster charges for available resources over time; a serverless/on-demand model may charge based on consumed resources or requests according to its service. Serverless can be efficient for intermittent jobs but not necessarily for steady high-utilization workloads. Provisioning can offer more predictability or control but risks idle spend and maintenance burden. Compare measured duty cycle, startup delay, concurrency, throughput and operational overhead.

Right-sizing is choosing enough resources to meet the target without waste. Suppose a job uses 20 hypothetical workers for 60 minutes: 20 worker-hours. Doubling to 40 workers reduces runtime to 40 minutes, which consumes 26.7 worker-hours. It is faster but costs about 33% more at the same unit rate. If the deadline requires 45 minutes, this may be justified; otherwise diagnose skew, I/O and shuffle first.

Auto-scaling can align resources with variable demand, but it requires workload characteristics that benefit from scaling and sensible limits. Scaling latency, minimum capacity and stateful processing constraints matter. Set idle timeouts for interactive clusters when appropriate, and avoid repeatedly cold-starting services for workloads whose latency requirements cannot tolerate it. Spot/preemptible capacity may suit fault-tolerant tasks with checkpoints and fallback, but interruption risk must be accounted for.

## 4. Incremental processing and serving economics

Incremental processing avoids unnecessary repeated reads when only a fraction of data changes. CDC or reliable source bookmarks can identify changed inputs, while affected-key/partition recomputation limits target work. Glue job bookmarks may track progress for supported sources; an idempotent target and complete change semantics are separate design responsibilities.

Scan-oriented query services charge according to their model, so partition pruning, column selection and efficient formats can materially reduce cost. Warehouse service models differ: some charge for provisioned or active compute; reducing scan volume may lower runtime and capacity needs instead of directly lowering per-query bill. Avoid assuming that an optimization from Athena pricing applies exactly to Redshift, Snowflake, Synapse or Databricks.

Repeated queries can justify serving aggregates or materialized views. Suppose 1,000 daily queries each scan 20 GB of detail, totaling 20 TB/day. A precomputed aggregate scanned at 200 MB/query totals 0.2 TB/day, excluding refresh. If its refresh reads 100 GB/day, the combined scan is roughly 0.3 TB/day. Benefits depend on correct metrics, query compatibility and refresh cost. Do not materialize thousands of rarely used variants: each adds storage, compute, staleness and ownership burden.

```mermaid
flowchart LR
    R["Raw arrivals and changes"] --> I["Reliable incremental selection"]
    I --> F["Efficient columnar tables"]
    F --> Q["Pruned detail queries"]
    F --> A["Selective aggregate refresh"]
    A --> B["Frequent dashboard queries"]
    M["Measure cost, freshness, correctness"] -.-> I
    M -.-> Q
    M -.-> B
```

## 5. Data movement and workload placement

Transfer charges and bandwidth limits can arise when data crosses network boundaries, regions, services or providers, depending on deployment and pricing. Keeping compute near data often reduces transfer time and cost. Avoid unnecessary cross-region copies, duplicate extracts and repeatedly moving full datasets between a lake and warehouse.

Multi-region replication is valuable for certain disaster recovery or locality requirements, but increases storage, network and operational costs. Choose RPO and RTO first, then a replication or backup solution that satisfies them. A mandated locality boundary may prevent moving workloads to a cheaper region; respect privacy and security requirements.

## 6. Worked monthly estimate and comparison

Consider a hypothetical pipeline that receives 200 GB raw/day, retains 30 days of raw data, and creates 60 GB/day of silver data retained for 90 days. Gold and staging data add an estimated 1,000 GB on average. At steady state, raw capacity is 6,000 GB, silver 5,400 GB, total 12,400 GB before replicas and extra retained snapshots.

Use illustrative rates: $0.02/GB-month storage, $0.12/worker-hour, $5/TB scanned and $0.06/GB billable transfer. Suppose compute uses 30 worker-hours/day, query scan volume is 3 TB/day and transfer is 500 GB/month. Assuming 30 days:

| Item | Calculation | Monthly example |
|---|---|---:|
| Storage | 12,400 × $0.02 | $248 |
| Transformation | 900 worker-hours × $0.12 | $108 |
| Query scanning | 90 TB × $5 | $450 |
| Transfer | 500 GB × $0.06 | $30 |
| Subtotal | Excludes requests, warehouse capacity, logs, overhead | $836 |

If partition/column pruning cuts query scans by 75%, query cost becomes $112.50/month under these rates, reducing the subtotal to $498.50 if all else stays equal. If compaction adds $30/month, the new subtotal is $528.50, still a $307.50 reduction. Validate with actual billing and usage, including cache behavior and any discounts. These numbers are not an estimate for a real vendor configuration.

The model shows how to prioritize optimization. Storage is material but query scanning dominates this hypothetical workload. In a 24/7 streaming system with modest queries, broker and compute costs could dominate instead.

## 7. FinOps and operational feedback

```mermaid
flowchart TD
    A["Attribute spend to product / workload"] --> B["Measure unit cost and SLOs"]
    B --> C["Identify largest avoidable driver"]
    C --> D["Test technical change"]
    D --> V{"Correctness and SLOs maintained?"}
    V -->|Yes| E["Adopt and track savings"]
    V -->|No| R["Revert or redesign"]
    E --> B
    R --> C
```

Tag and label resources with owner, environment, workload and cost center where supported. Allocate shared platform costs using a defensible driver such as scan bytes, CPU time, storage or ingestion volume, rather than pretending shared overhead is zero. Track unit metrics such as cost per million events processed, cost per TB transformed, cost per dashboard refresh and cost per published data product.

Budgets and anomaly alerts reveal unexpected spend, but a higher bill may reflect legitimate business growth. Compare cost per unit alongside overall cost and SLO performance. Investigate cost spikes using recent code/configuration changes, input growth, query patterns, retained versions, log cardinality and runaway retries. Avoid stopping critical production systems automatically just because a budget threshold passes without an agreed response policy.

AWS implementations may optimize S3 lifecycle/layout, Glue or Spark job sizing, Athena scans and Redshift workload usage. Azure/Databricks-oriented environments may optimize cluster job sizing, auto-termination, ADLS layouts and query serving. Actual prices, tier limits and billing terms should be checked at deployment. The transferable principles are measure, reduce wasted work, isolate workloads, and evaluate trade-offs.

## 8. Practice and interview reasoning

**How would you reduce Athena-style query costs?** Explain scan pricing, pruning, columnar formats, compression and selective aggregates, then confirm actual bytes billed. Avoid universal claims about warehouse pricing.

**How do you reduce Spark cost?** Optimize data scanned, joins, skew, partitions, file layout, repeated computation and resource sizing; track worker-hours per input unit and preserve correctness.

**Exercise.** Build a spreadsheet or notebook model for a 1 TB/day feed with raw, silver, gold, replication and queries. Compare daily full scans to reliable incremental processing, provisioned compute to intermittent jobs, and hot to archival storage under a stated RTO. Vary peak load, retention, query count and failure/retry rate. Recommend an architecture that satisfies a declared freshness deadline and document the assumptions driving cost.
