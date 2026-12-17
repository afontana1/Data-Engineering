# 08 — Performance optimization

[Course index](../README.md) · [Previous: Modeling](../07-Data-Modeling/README.md) · [Next: Data quality](../09-Data-Quality/README.md)

Performance optimization is the process of improving latency, throughput and resource efficiency while preserving correctness. Simply increasing workers may make a job more expensive without fixing a bottleneck. A data engineer should understand the execution model, measure where time is spent, form a hypothesis, change one relevant variable, and compare outcomes on representative inputs.

## 1. Distributed computation: jobs, stages and tasks

Spark evaluates DataFrame transformations lazily. Building a chain of filters, projections and joins constructs a logical plan; an action such as writing output or counting rows triggers execution. An optimizer analyzes the plan, applies legal rewrites, and selects physical operators. The scheduler breaks execution into jobs and stages, and tasks operate on partitions across executors.

A narrow transformation, such as mapping each input row or filtering, can generally process a partition without redistributing records across workers. A wide transformation, such as grouping by a new key or joining large datasets on an unaligned key, often requires a shuffle. Shuffle serializes, transfers, partitions and possibly sorts data, consuming memory, network and disk. A partition is a unit of execution, distinct from a storage/table partition.

```mermaid
flowchart LR
    A["File scan"] --> B["Filter and projection"]
    B --> C["Local partial aggregation"]
    C --> S["Shuffle by grouping key"]
    S --> D["Final aggregation"]
    D --> E["Write output files"]
    subgraph Stage1["Stage 1: tasks over input partitions"]
        A
        B
        C
    end
    subgraph Stage2["Stage 2: tasks over shuffled partitions"]
        D
        E
    end
```

A Spark driver coordinates execution and collects only appropriate small results. Executors perform tasks and hold execution/storage memory. Calling `collect()` on a huge dataset can exhaust driver memory. Too many tasks create scheduler overhead; too few create underused executors and potentially large partitions that spill. A slow job may involve CPU parsing, memory pressure, garbage collection, storage throughput, shuffle, source limits or a single skewed task.

## 2. Diagnose before changing resources

Start with the job's goal: a 20-minute completion deadline, a p95 warehouse query latency, or cost per processed TB. Compare current and healthy runs with similar input volume, source schema and output requirements. In Spark, inspect the physical plan and stage metrics, including input bytes, output rows, shuffle reads/writes, spill, task duration distribution, garbage collection, executor utilization and failed attempts. In SQL warehouses, inspect scan bytes/blocks, join strategy, data movement, cardinality estimates, queue time and execution time.

A useful diagnostic pattern is to find the longest stage, determine whether all its tasks are slow or just a few, and identify the dominant resource or wait. If one task runs 30 minutes while hundreds finish in seconds, adding more executors rarely removes the hot partition. If all tasks spend time reading millions of files, optimize layout. If the job is waiting in a resource queue, more efficient SQL may help capacity, but scheduling and isolation may be the immediate issue.

Record the baseline, input versions, engine/configuration and target metric. After tuning, compare correctness (unique keys, counts, business totals) as well as runtime. Faster incorrect output is not an optimization.

## 3. Read less data

Column pruning means reading only the columns needed by a query. Predicate pushdown means evaluating eligible filters closer to storage or the source, allowing the engine or format to skip records or blocks. Partition pruning excludes entire storage partitions when filters match their layout. Data skipping uses file/block statistics; ordering and clustering can make statistics more selective.

```python
from pyspark.sql import functions as F

orders = (
    spark.read.parquet("lake/silver/orders")
    .where((F.col("order_date") >= "2026-01-01") &
           (F.col("order_date") < "2026-02-01"))
    .select("order_date", "product_id", "net_amount")
)
orders.explain("formatted")
```

If order_date is a suitable partition column, the scan can prune dates; Parquet also supports projection and compatible predicate pushdown. Confirm the actual scan plan. A type cast, non-pushable UDF, or filter applied after an expensive computation can inhibit optimization. In SQL, avoid wrapping indexed or partitioned columns in expressions when an equivalent direct range predicate is possible, recognizing that some engines can rewrite expressions.

Parquet and ORC improve many analytic scans with columnar layout and compression. CSV may be necessary for interoperability, but repeated parsing wastes resources. Do not repeatedly infer schemas by scanning large sources; define and evolve a schema explicitly.

## 4. Partitioning, file size and shuffle parallelism

Input files and execution partitions do not have a fixed one-to-one relationship. Spark can split some files and combine smaller ones based on format and configuration. `repartition(n)` generally redistributes rows through a shuffle, useful when balancing or partitioning by a key. `coalesce(n)` generally reduces partitions without a full shuffle, potentially preserving unevenness and reducing upstream parallelism. Repartitioning unnecessarily before every join adds overhead; inspect whether the required distribution is already satisfied.

The right shuffle partition count should match workload volume, effective parallelism and target task sizes. For example, shuffling 400 GB across 200 partitions averages 2 GB per partition; 2,000 partitions average 200 MB. Neither is automatically optimal because skew, compression, executor memory and task overhead matter. Use measured task sizes and adaptive execution capabilities where available.

Output layout matters because tomorrow's read depends on today's write. Excessive per-task/per-key output creates small files. Compaction can combine them safely in compatible table formats. Do not force `coalesce(1)` on multi-terabyte output: it serializes a large write. Choose deliberate file sizes and partitioning independent of a desire for one convenient filename.

## 5. Join strategies and skew

A broadcast hash join sends a sufficiently small relation to workers processing a large relation. It can avoid shuffling the large side, assuming the join supports broadcasting and the broadcast fits memory with headroom. The in-memory size may exceed compressed file size; an forced broadcast of a large dimension can cause executor or driver failures.

A shuffle hash or sort-merge join exchanges records so identical join keys meet. Sort-merge joins can suit large inputs but require repartitioning and sorting when not already aligned. Optimizers choose strategies using estimates, statistics and runtime adaptation where supported.

```mermaid
flowchart LR
    subgraph Shuffle["Shuffle join"]
        A["Large orders"] --> X["Redistribute by key"]
        B["Products"] --> X
        X --> J["Join matching partitions"]
    end
    subgraph Broadcast["Broadcast join"]
        C["Large orders"] --> K["Local join on each worker"]
        D["Small products"] --> E["Replicate dimension"]
        E --> K
    end
```

Skew occurs when keys or partitions have very uneven volume. One unknown product/customer key may contain half the rows, forcing one reducer to handle disproportionate data. Inspect key frequencies and task duration/bytes. Treat nulls carefully; filtering unknown categories may change semantics. Options include separate processing for hot keys, preaggregation, adaptive skew splitting, or salting (adding a deterministic shard to a hot fact key and replicating the matching dimension rows across shards). Salting can increase work and accidentally duplicate records if not correctly designed.

```python
# Only if the dimension fits worker memory and the join semantics are correct.
from pyspark.sql.functions import broadcast
result = orders.join(broadcast(products), "product_id", "left")
```

Always validate dimension key uniqueness; an unexpectedly slow join might be a many-to-many modeling bug producing huge output. See [grain and fan-out](../07-Data-Modeling/README.md).

## 6. Caching and execution tuning

Caching/persisting a dataset can save repeated recomputation when multiple actions reuse it and the working set is appropriate. Materialization usually happens when an action runs; storage-level defaults depend on API and version. Caching a dataset used once adds allocation and serialization cost, and persistent caches consume memory that execution needs. Unpersist data when finished.

Prefer built-in SQL/DataFrame operations because optimizers understand them. Python UDFs can add cross-language serialization and hide semantics from optimization; use them only when necessary and test alternatives. Avoid repeated actions such as counts inside loops, row-wise writes, or driver-side transformations that bypass distributed execution. Right-size executors and workers based on CPU, memory, spill, concurrency and source constraints.

## 7. Warehouse optimization

Analytical engines often use parallel scans over columnar blocks. Reduce scanned rows and columns, filter early, and avoid unnecessary joins, sorts and full deduplication. Use `UNION ALL` when inputs can be concatenated without duplicate elimination. Inspect cardinality estimates and data distribution; stale statistics can lead to poor join plans. A materialized view or aggregate table can reduce repetitive work, provided its refresh and correctness contract is explicit.

In Redshift-style architectures, examine distribution skew and redistribution of joins, sort order/block filtering, queue time, and available compute. Statistics maintenance helps optimizers estimate cardinality. Vacuum/maintenance behavior and automation depend on engine and configuration; measure table health rather than scheduling expensive maintenance blindly. Warehouses that scale compute independently offer different levers for workload isolation. Concurrent dashboard and ETL loads might need separate resources or workload queues.

## 8. Worked optimization investigation

A daily 600 GB Spark job historically took 35 minutes and now takes 2 hours. Compare input volume, files, schema and code changes first. Suppose data volume grew by only 5%, but physical plans show the join between sales and product attributes changed from broadcast to sort-merge. Metrics show 800 GB shuffle writes and one partition processing 120 GB due to an “unknown” product category.

A plausible remediation is to validate product uniqueness, filter and project before the join, broadcast the legitimate small dimension if it fits, and handle unmatched keys separately without losing rows. If the dimension is too large, investigate adaptive join/skew handling or a balanced distribution. Then compare p95 task time, total shuffle bytes, spill, runtime and business totals with baseline. Separately compact the input files only if file-open overhead is measurable.

## 9. Practice and interview reasoning

**Why is Spark slow?** Explain that distributed systems have different bottlenecks: scan bytes, shuffle, skew, CPU, memory/disk spill and scheduler/source latency. Show evidence and propose targeted changes.

**Repartition vs coalesce?** Discuss shuffle, balance, parallelism and file sizes, not simply “increase vs decrease”.

**Exercise.** Generate a large fact with one heavily skewed key and a small dimension. Compare actual scan/shuffle plans with a full scan, filtered projection, shuffle join and safe broadcast. Then make the dimension contain duplicate keys and observe both output size and incorrect totals. Tune partitions and output sizes; document before/after runtime, shuffle, spill, row counts and cost assumptions.
