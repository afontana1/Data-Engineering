# Data Engineering System Design: a conceptual learning guide

This repository teaches how to design, build, and operate analytical data systems. It is intended for data engineers, analytics engineers, software engineers entering the field, and engineers preparing for mid-level or senior system design interviews. It takes a technology-neutral approach to architectural principles, with AWS, Azure, SQL, Spark, and Kafka examples where they help make an idea concrete.

A production data platform is not simply a collection of services with arrows between them. It is a system that converts observations made by operational systems into trustworthy, discoverable, timely data products. Every design has to answer four questions: What information must survive? Who depends on the result? How will the system behave when something goes wrong? How much does it cost to meet those expectations? Those questions are the thread connecting the chapters.

## A mental model of the platform

```mermaid
flowchart LR
    A["Operational DBs"] --> B["Batch extract or CDC"]
    C["Applications and devices"] --> D["Durable event log"]
    B --> E["Raw landing and lake"]
    D --> E
    D --> F["Stream processing"]
    E --> G["Batch processing"]
    F --> H["Validated tables"]
    G --> H
    H --> I["Warehouse and data marts"]
    H --> J["ML and exploration"]
    I --> K["BI and semantic metrics"]
    L["Orchestration, contracts, security, observability"] -.-> B
    L -.-> F
    L -.-> H
    L -.-> I
```

The durable raw layer separates collection from interpretation. Ingestion captures source facts and metadata; compute interprets them, and serving systems expose a reliable representation for consumers. Batch and streaming are different scheduling and processing approaches, not mutually exclusive architectures. A source database may publish changes into a lake continuously while financial reporting is finalized in a daily warehouse batch.

The arrows represent contracts, not just connectivity. At each boundary, you should know the record identity, time semantics, replay policy, expected delivery guarantees, validation rules, ownership, and what constitutes a successful commit.

## How to use this repository

Read the chapters in order for a structured course, or follow links to investigate a particular production problem. Each chapter presents a mental model, architectural patterns, detailed implementation considerations, trade-offs, failure recovery, and practice questions. Work through the examples rather than memorizing tool names; reproduce the scenarios on a small local dataset and deliberately introduce failures.

For a first pass, use Chapters 1–7 to understand storage, ingestion, and modeling. Make a small end-to-end pipeline that writes order data from a source into a durable landing area and builds an analytical table. On your second pass, use Chapters 8–12 to measure its behavior, introduce corrupt data, create recovery procedures, and estimate cost. Chapter 13 combines the ideas into larger design exercises.

## Table of contents

| Chapter | What you will learn |
|---|---|
| [01 — Data lake architecture](01-Data-Lake-Architecture/README.md) | Object storage, table formats, layer contracts, layouts, replay and data ownership |
| [02 — Data warehouse design](02-Data-Warehouse-Design/README.md) | Dimensional modeling, history, serving patterns, load and query architecture |
| [03 — Batch ETL pipelines](03-Batch-ETL-Pipeline/README.md) | Extraction boundaries, deterministic batches, checkpoints, backfill and commit protocols |
| [04 — Real-time streaming](04-Real-Time-Streaming/README.md) | Partitioned logs, state, time, event ordering, delivery semantics and backpressure |
| [05 — Change data capture](05-CDC-Pipeline/README.md) | Log-based replication, snapshots, ordering, deletes, state reconstruction |
| [06 — Orchestration](06-Orchestration/README.md) | DAGs, scheduling, dependencies, retries, concurrency and operational recovery |
| [07 — Data modeling](07-Data-Modeling/README.md) | Grain, functional dependencies, relational and analytical models, business semantics |
| [08 — Performance optimization](08-Performance-Optimization/README.md) | Distributed query execution, scan reduction, joins, skew and measurement |
| [09 — Data quality](09-Data-Quality/README.md) | Data contracts, tests, reconciliation, anomaly detection and publication gates |
| [10 — Monitoring and logging](10-Monitoring/README.md) | Operational and data-plane observability, SLIs/SLOs, incident response |
| [11 — Security and governance](11-Security/README.md) | Trust boundaries, identity, access, classification, privacy, lineage and auditing |
| [12 — Cost optimization](12-Cost-Optimization/README.md) | Cost model, workload economics, storage/compute trade-offs, unit cost |
| [13 — System design interviews](13-System-Design-Interview/README.md) | Design framework, eight case studies, estimation, technical practice and design reviews |

## A running example: retail analytics

Throughout the guide, imagine a retailer whose application database contains customers, orders, order items, and payment records. Its web application emits click events. The analytics team wants trustworthy revenue, and marketing wants a recent view of customer activity. Finance needs historical reproducibility; privacy requirements constrain retention and access.

The operational order table tells us the current status of an order, not necessarily how that status evolved. Clicks can be duplicated, delayed, or received out of order. A financial report must handle refunds, partial payments, currency, and accounting cutoffs. Choosing a lake, warehouse, stream processor, or CDC connector alone does not solve any of these problems. The value of this guide is learning to connect technical mechanisms to those business requirements.

### Design vocabulary shared across chapters

| Term | Meaning in this guide |
|---|---|
| Grain | Exactly what one row or event represents. |
| Event time | When an event occurred in the business domain, as distinct from ingestion or processing time. |
| Idempotency | Repeating an operation for the same logical input has the intended effect once. |
| Checkpoint | Durable evidence of progress that allows a system to resume or replay safely. |
| Contract | Published schema, semantic constraints, ownership, compatibility and reliability expectations. |
| Freshness | How far the available data is behind the time it describes, measured against the consumer's needs. |
| Atomic publication | Consumers observe a complete successful version, rather than partially written data. |
| RPO / RTO | Maximum tolerable loss of recoverable data / maximum tolerable recovery time. |
| Lineage | Recorded relationships among inputs, transformations, versions, and outputs. |

## Technology choices

AWS examples use services such as S3, Glue, Athena, Redshift, DMS, MSK/Kinesis, Step Functions, MWAA, IAM and CloudWatch. Azure examples use ADLS Gen2, Data Factory, Databricks, Synapse, Event Hubs, Entra ID and Azure Monitor. These services are alternatives within an architectural role, not automatic one-to-one equivalents. The material avoids version-specific setup and current pricing; check official documentation for your environment before implementing.

SQL and Python examples are explanatory. Engine-specific features such as `MERGE`, snapshot commits, table formats, and streaming state have different support and syntax across systems. Pseudocode is identified, and example workloads and SLOs are design assumptions, not universal thresholds.

## Learning outcomes

By the end, you should be able to explain how a pipeline remains correct under retries and partial failures, size a system using rates and retention rather than vague scale claims, design models with explicit historical semantics, and justify trade-offs using measurable freshness, correctness, recovery, and cost. You should also know where to ask for more information before committing to an architecture.

Start with [Data lake architecture](01-Data-Lake-Architecture/README.md), or jump to the [learning roadmap](13-System-Design-Interview/ROADMAP.md) for a practice-oriented sequence.