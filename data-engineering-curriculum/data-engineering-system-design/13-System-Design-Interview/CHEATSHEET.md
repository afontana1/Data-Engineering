# Data engineering revision sheet

This quick reference is intentionally concise. Use the [course index](../README.md) for detailed conceptual explanations and examples.

| Concept | Essential reasoning |
|---|---|
| Bronze / silver / gold | Source fidelity and replay / canonical validated data / governed consumer products |
| Object vs table format | Parquet is a file encoding; table formats manage snapshot/file metadata and commit behavior |
| Grain | One record's exact meaning; prevents accidental double counting |
| Fact types | Transaction, periodic snapshot, accumulating snapshot, factless |
| SCD Type 1 vs 2 | Current overwrite vs separate historical versions with effective intervals |
| Batch progress | Stable logical interval and durable input manifest/cursor; publish before advancing |
| CDC | Establish snapshot/log boundary, capture operations, use version guards and delete policy |
| Stream partitions | Parallel logs and order within partition; key skew and group parallelism matter |
| Exactly-once effects | Boundary-specific guarantee requiring support from source, processing and sink |
| Event-time watermark | Bounded lateness/state policy, not proof that no more old events will arrive |
| DAG | Dependencies across tasks, logical run identity, reliable recovery |
| Quality | Schema, grain, completeness, business reconciliation; choose publication severity |
| Observability | Consumer freshness/validity plus operational signals and lineage |
| Security | Identity, least privilege, purpose-limited access, encryption, audit and retention |
| Cost | Measure unit cost while retaining correctness, security, freshness and recovery |

## SQL and distributed processing

WHERE filters rows, HAVING filters groups. Window functions preserve rows; GROUP BY collapses them. ROW_NUMBER chooses a unique rank only with deterministic ordering; RANK leaves gaps; DENSE_RANK does not. NULL is not equal to anything in ordinary comparison, and count(column) omits nulls. Compare grains before joining. Use plans and query metrics to decide optimization.

Spark transformations are lazy until actions. Narrow operations can process locally; wide operations often shuffle rows across partitions. Prune columns and partitions, use safe built-in expressions and join strategies, measure skew and spill, maintain appropriate file sizes and avoid collecting huge results at the driver.

## Service roles

| Role | AWS examples | Azure examples |
|---|---|---|
| Durable object storage | S3 | ADLS Gen2 |
| Integration and orchestration | Glue, Step Functions, MWAA | Data Factory, managed workflow tools |
| Distributed compute | Glue/Spark, EMR | Databricks/Spark |
| Event ingress/log | MSK, Kinesis | Event Hubs / Kafka ecosystem |
| SQL serving | Redshift, Athena | Synapse / compatible SQL engines |
| Monitoring and access | CloudWatch, IAM, key services | Azure Monitor, Entra ID, RBAC, Key Vault |

These are illustrative roles rather than exact service equivalents.

## Estimation and failure checklist

Average event rate = events/day / 86,400; peak = average × peak multiplier. Storage ≈ daily retained bytes × retention days × copy count, adjusted for compression/metadata/versions. Catch-up time ≈ backlog / (processing capacity - new input rate) while capacity exceeds input.

Before ending a design: declare source authority, grain, time, contracts, commit/progress, late/delete handling, quality gates, replay/recovery, SLOs, security boundaries, cost assumptions and alternatives. See the [design template](system-design-template.md).
