# PySpark interview guide: distributed reasoning

[Practice index](README.md) · [Performance chapter](../../08-Performance-Optimization/README.md)

PySpark exposes Spark's distributed computation model through Python. Its value is not that it is always faster than pandas; it can process workloads requiring distributed memory, CPU and I/O, with extra overhead. For small in-memory data, pandas or SQL may be simpler and faster. A good candidate explains what Spark executes where, and how to diagnose a problem quantitatively.

## 1. Lazy evaluation and the execution plan

Transformations create new logical datasets, while actions request materialization (write, count, collect, show, etc.). Spark builds a plan, applies optimization and chooses physical operators. Execution uses jobs, stages and tasks; stages are separated by dependencies such as shuffles, and each task handles a partition. The driver coordinates work and executors perform distributed computation. Avoid collecting a large result to the driver.

```python
from pyspark.sql import functions as F
sales = spark.read.parquet("synthetic/sales")
result = (
    sales.where(F.col("business_date") == "2026-01-05")
         .select("product_id", "amount")
         .groupBy("product_id")
         .agg(F.sum("amount").alias("total"))
)
result.explain("formatted")
# The write is an action; choose an authorized local test path.
result.write.mode("overwrite").parquet("synthetic/daily_totals")
```

Filters and projections can reduce scan work, grouping by product can require a shuffle, and output writes can create multiple files. Describe the actual plan rather than assuming an operator always behaves one way.

## 2. Narrow/wide dependencies and partitioning

A narrow dependency can generally compute output from local input partitions (filter/map). A wide dependency redistributes rows across workers (many groupings, repartitions and joins). Shuffle consumes network, serialization, sorting and disk/memory resources. A partition is not equivalent to a storage directory. Input split size and output file count depend on format, layout and configuration.

Repartition usually shuffles data and can increase/decrease partitions with improved distribution. Coalesce typically reduces partition count with less redistribution but may create uneven tasks. Choose based on data size and task metrics. Avoid coalesce(1) for large data. Adaptive execution and skew handling can change physical plans at runtime; inspect the executed plan.

## 3. Join strategies, skew and cardinality

Broadcast a small dimension when its in-memory footprint fits and the join supports the strategy. Shuffling large relations to match keys may be necessary otherwise. A sort-merge join groups/sorts matching keys, while hash alternatives have memory and size constraints. The optimizer needs accurate statistics and can use runtime adaptation where available.

A single skewed customer key may hold half the fact data. Inspect stage task duration distributions and shuffle bytes. If one task is vastly slower, reason about hot keys rather than increasing worker count alone. Preaggregation, separating hot keys or correct salting may help. Ensure replicated salted dimension records match exactly one shard for each fact record; validate counts.

```python
from pyspark.sql.functions import broadcast
# Assume products is unique by product_id and verified small enough.
joined = sales.join(broadcast(products), "product_id", "left")
```

If the dimension key is not unique, a join can inflate totals and shuffle output dramatically. Diagnose correctness before optimization.

## 4. Caching, data formats and memory pressure

Cache or persist when an expensive dataset is reused several times and fits the chosen storage policy. Materialization generally occurs during an action. Persistence options differ by Spark API/version. Caching consumes resources; unpersist when complete and do not cache everything. Parquet/ORC can enable column pruning, compression and statistics-based skipping. CSV parsing and schema inference add repeated cost.

Memory pressure appears in spill, garbage collection, executor loss or out-of-memory failures. Distinguish expected spill from pathological performance. Review task sizes, skew, join strategy, cached datasets, UDF serialization, and executor/driver resource configuration. More memory may be necessary, but blindly doubling resource size can waste spend.

Built-in SQL expressions are often more optimizable than arbitrary Python UDFs. Prefer built-ins where they express the required semantics, and benchmark alternatives. Avoid collecting data or writing row-by-row.

## 5. Streaming differences

Structured Streaming incrementally executes queries against an unbounded input. A checkpoint tracks source progress and relevant state for compatible recovery. Watermarks and time-bounded operations control retention of state. Side effects inside foreachBatch or external callbacks are not exactly-once automatically. Design a stable batch/event identity and idempotent or transactional sink.

Event time differs from processing time; delayed events may revise windows and sessions or require historical reconciliation. A watermark is not proof all old events arrived.

## 6. Production exercise: suddenly slow Glue/Spark job

A nightly 30-minute job takes three hours. Start with input volume/file count, schema/config/code changes and resource queue time. Open the executed plan and longest stages. Compare total scan, shuffle, spill and task distribution. Suppose a dimension grew beyond broadcast feasibility and one join key has 40% of rows. Reconsider join strategy, filter needed columns, handle skew safely, test dimension grain and measure baseline versus alternative.

Report p50/p95 task duration, total runtime, shuffle bytes, spill, worker-hours and correctness checks. Avoid treating a single successful run as proof under peak traffic.

## 7. Interview drills

Explain why a narrow filter may not initiate a job, when repartition helps rather than hurts, why broadcast has memory constraints, and whether reducing output files can serialize work. Predict how a many-to-many join changes row count. Code deterministic deduplication using row_number over authoritative versions. Compare built-in expressions to a Python UDF using plans and measurements.

For a capstone, generate a skewed synthetic dataset, intentionally create small files, and test two join plans and output layouts. Introduce a duplicate dimension key, detect the incorrect totals, fix the model, then tune performance.

## 8. Hands-on drill: file layout and shuffle experiment

Create a synthetic table with one date range, one large group and many small groups. Write it as CSV and Parquet in an authorized test location using similar-sized partitions. Compare projected filtered reads versus selecting all columns. Record the physical scan plan, bytes actually read and wall-clock time across multiple runs; avoid confusing warmed filesystem/cache effects with format efficiency.

Next join to a small dimension, measure shuffle for the optimizer-selected plan, then evaluate a safe broadcast plan where supported. Compare row counts and grouped totals. Introduce duplicate dimension keys and reproduce fan-out deliberately. Fix data uniqueness before tuning again.

Finally, configure different shuffle parallelism and write layouts, checking median and tail task time, spill, output file count and worker-hours. Explain where partitioning affects scan pruning versus where it affects shuffle computation. A 20-second speedup that increases total worker-hours might be justified only by a latency target. Keep all code/version/input assumptions in your benchmark record.
