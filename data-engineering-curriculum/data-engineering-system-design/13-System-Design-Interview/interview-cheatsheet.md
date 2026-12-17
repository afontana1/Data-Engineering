# Design comparison quick-reference

Use this for revision after studying the chapters. These are conditional decisions, not universal rules.

| Comparison | Core distinction |
|---|---|
| Batch vs streaming | Bounded intervals vs unbounded incremental data; freshness, state and finality |
| Kafka vs Kinesis-style service | Evaluate retained stream/partition interfaces, replay, ops and ecosystem |
| Snowflake vs Redshift | Warehouse choices differ in execution, isolation, platform integration, cost |
| Spark vs Hadoop | Spark is a compute engine; Hadoop commonly refers to an ecosystem including storage and processing |
| Glue vs EMR | Managed integration vs broader compute/runtime control; workload and operation matter |
| Glue vs Lambda | Distributed integration vs functions for bounded, appropriate tasks |
| Hot vs archive storage | Retrieval latency/charges, minimum duration and recovery requirements |
| IAM user vs role | Human or persistent identity vs assumable permissions/short-lived credentials |
| Delta vs Iceberg vs Hudi | Table metadata/commit and engine interoperability; evaluate specific workload, not labels |
| Data lake vs warehouse | Storage-centered fidelity/processing vs optimized governed analytical serving |
| CDC vs full load | Changes and history vs complete bounded snapshot; initial capture and deletes matter |
| ETL vs ELT | Transformation location/sequence; both need reliable commits and contracts |
| Partition vs bucketing | Partition pruning/layout vs hash-based placement; engine support differs |
| Repartition vs coalesce | Redistribution and balance vs commonly lower-cost partition reduction |
| Fact vs dimension | Business events/measures vs descriptive context, at declared grains |
| OLTP vs OLAP | Transactional writes/point lookups vs analytical scans/aggregation |
| Star vs snowflake | Direct denormalized dimensions vs normalized hierarchy |
| Airflow vs Step Functions | Dataset-oriented DAGs and backfill vs service-oriented state machines |
| Distribution vs sort key | Parallel row placement vs storage ordering/block elimination |
| Natural vs surrogate key | Business identity vs internal row/version identity |
| Broadcast vs shuffle join | Replicate safe small side vs redistribute data to match keys |

For each comparison, explain one situation favoring each side and the evidence you would measure. See the [full chapter index](../README.md) for depth.
