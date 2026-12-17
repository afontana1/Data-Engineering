# AWS data engineering interview guide: architectural decisions

[Practice index](README.md) · [Course index](../../README.md)

AWS service familiarity is useful when attached to a requirement. The same roles can be implemented in Azure, another cloud or on-premises. Features, supported connectors, pricing and deployment limits depend on configurations and current documentation; this guide deliberately focuses on enduring concepts.

## 1. Object storage versus HDFS or warehouse tables

S3 decouples durable object storage from compute. HDFS-style deployments traditionally colocate distributed storage with a cluster and have different filesystem and data-locality properties. Object storage lets different engines access governed data without persistent dedicated compute, but object keys are not a multi-file transactional filesystem. Explain how table metadata and committed snapshots provide consistent reads and writes.

A lake can retain original records, files and event history. Redshift-style analytical warehouses provide optimized relational serving and concurrency. Athena-style query services can query compatible lake data directly and can be economical for intermittent scans. A warehouse may be justified by frequent predictable BI workloads, resource isolation and serving requirements. Do not automatically load every raw log into a dedicated warehouse.

## 2. Glue, EMR, Lambda and processing roles

Glue is commonly used for managed data integration, cataloging and Spark-style jobs; EMR-style managed cluster/runtime options offer more control over execution environments. Choose based on workload duration/shape, startup, scale, customization, operation and cost. A short metadata/control action might suit a function, but heavy sustained distributed transformation requires an appropriate compute engine. Verify service constraints for actual deployment.

A catalog makes table locations, schemas and metadata discoverable; a crawler can infer certain metadata but cannot establish business keys, correctness or ownership. Glue job bookmarks help track progress for supported sources and contexts, but a correctly designed sink must still avoid duplicates under retries and handle updates/deletes where required.

## 3. DMS, CDC and source impact

A full load plus ongoing replication can establish a target copy and capture supported database changes. DMS and other connectors require source configuration, permissions and log retention. Distinguish connector source progress from downstream target freshness. A snapshot and log handoff must avoid gaps and stale overwrites. Verify whether a target receives transactions, operation kinds, source positions and necessary fields.

For hourly current-state analytics, use versioned application and reconcile against source-consistent snapshots. Log-based CDC avoids repeated full reads but can add logging, retention and snapshot workload.

## 4. Orchestration and durable ingestion

Step Functions can coordinate service-based flows, state, branches and retries. Airflow/MWAA is often suitable for recurring dataset DAGs, interval management and backfills. Glue Workflows can suit Glue-oriented dependencies. Choose based on control-plane needs, not brand. A task that times out after its remote job commits must be safe to retry.

MSK/Kafka or Kinesis-style ingress can buffer streams with partitioned throughput and retained progress, but their delivery/partitioning/retention interfaces differ. Design event ID, ordering, raw archive, processing checkpoints and end-to-end sink semantics independently of service marketing.

## 5. Security and reliability

Explain a source-read workload role, restricted raw writer, silver/gold transform role and read-only BI access. IAM, bucket policies, key permissions and catalog/warehouse authorization must align; a view does not protect files if users can read the raw bucket directly. Use managed identity or appropriately scoped credentials/secrets, encryption and audit. CloudWatch-style monitoring is not a substitute for quality checks; CloudTrail records supported API activity, not business reconciliation.

A realistic interview answer includes source manifests, target commits, idempotency, quality gates, metrics and recovery. Describe what happens when S3 staging succeeds but the target job fails, when a consumer exceeds log retention, and when a secret rotates.

## 6. Cost and performance

For Athena-style scanned-data billing, reducing columns, date partitions and suitable file layouts can reduce bytes billed. Redshift-style compute costs depend on deployment and usage model; distribution/sort/layout, materialization and isolation affect workload efficiency. Glue/Spark costs depend on resources and runtime; improve skew and shuffle, prune scans, size workers, and avoid full reloads when reliable increments suffice.

Compare S3 storage lifecycle tiers with retrieval and recovery requirements. An archive is not free recovery. Measure total costs including staging, replica/version retention, requests, data movement and logs. Use representative benchmarks and approved pricing figures, not blanket claims that serverless is always cheaper.

## 7. Worked design drill

A retailer wants daily 500 GB warehouse output from a database and event log with a two-hour deadline. Propose a storage and processing path, then calculate at least 69 MB/sec average processing across the full window. Account for source read caps, validation and publication. Explain source snapshots versus CDC, staging and versioned sink output, catalog roles, BI workload isolation, monitoring and cost. Compare a simpler batch design with continuous processing if the freshness target becomes 60 seconds.

Ask follow-ups: what if input triples, one day is missing, the warehouse commit is acknowledged late, an analyst requests raw PII, or the organization changes region? Your answers should reason from contracts and constraints before naming a new service.

## 8. Failure-boundary follow-up

An orchestrator submits an ETL job and times out. The job finishes writing a warehouse batch despite the timeout. If the orchestrator submits another identical append without checking outcome, records duplicate. Show how a logical batch ID, external job reference, warehouse commit/version and deterministic merge or interval replacement make retry safe. SNS or CloudWatch alarms can notify an owner but cannot establish data correctness by themselves.

A source database is under high I/O pressure after a new full-extract job. The solution may be CDC, a bounded read-replica extract, smaller incremental ranges or source-owner scheduling, depending on source semantics and constraints. Verify current service support and required logging before deploying. Estimate snapshot and ongoing log retention capacity, and ensure production database health has precedence over analytical ingestion throughput.

For Azure comparison, identify ADLS, Data Factory, Event Hubs, Databricks, Synapse-style serving, Entra ID and Azure Monitor by role. Then explain where APIs and guarantees differ. This is more transferable than memorizing an equivalence table.
