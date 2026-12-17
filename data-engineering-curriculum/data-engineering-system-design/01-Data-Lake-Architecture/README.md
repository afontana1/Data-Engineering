# 01 — Data lake architecture

[Course index](../README.md) · [Next: Data warehouse design](../02-Data-Warehouse-Design/README.md)

A data lake is a storage-centered architecture for retaining and making accessible data from many sources. The central idea is to decouple the durable representation of data from any particular processing engine. Instead of forcing an operational database to answer historical analytical questions, or transforming every source directly into a warehouse schema, we retain sufficiently faithful source data and build curated products from it. S3 and ADLS Gen2 are common foundations because object storage scales independently of the compute that reads and writes it.

This chapter develops the distinction between files and tables, the purpose of layered architectures, file and partition design, ingestion boundaries, and the operational responsibilities that make a lake reliable rather than a collection of forgotten files.

## 1. Why a data lake exists

Imagine a retailer that runs PostgreSQL for orders, a CRM for customers, a payment provider for settlements, a Kafka cluster for clickstream events, and daily supplier spreadsheets. The order database is optimized for many short transactions; it is not a good place to repeatedly scan years of history. The CRM may overwrite an address, the payment API may only expose a limited history, and clickstream volumes may exceed the practical capacity of a warehouse load.

A lake gives each source an independent capture boundary. Data engineers can retain original event envelopes, extract timestamps, source versions, and checksums before applying business transformations. A later correction to the revenue definition can be applied to retained data without requiring the source systems to reconstruct history. Other consumers can create features or conduct research using records that never appear in a BI mart.

The lake is not automatically the system of record: that depends on the ownership and durability contract. It might store a copy of database changes, while the application database remains authoritative for the latest transaction. Also, retaining everything indefinitely is neither a privacy strategy nor a cost strategy. Define what to retain, why, and for how long.

## 2. Architecture and layer responsibilities

```mermaid
flowchart LR
    DB["Databases"] --> ING["Batch / CDC ingestion"]
    API["APIs and files"] --> ING
    EV["Events and devices"] --> LOG["Durable event log"]
    ING --> BR["Bronze: source-faithful data"]
    LOG --> BR
    BR --> QC["Parse, validate, deduplicate"]
    QC --> SI["Silver: canonical tables"]
    QC --> Q["Restricted quarantine"]
    SI --> TR["Business transformations"]
    TR --> GO["Gold: governed products"]
    GO --> WH["Warehouse / SQL serving"]
    GO --> ML["ML and exploration"]
    WH --> BI["BI and applications"]
    GOV["Catalog, lineage, contracts, access"] -.-> BR
    GOV -.-> SI
    GOV -.-> GO
```

A source layer produces data with source-specific semantics. Ingestion authenticates to sources, captures bounded extracts or streams, and attaches metadata that makes the result traceable. Storage preserves data independently of compute, while processing engines such as Spark or SQL perform conversions, joins, and aggregations. Serving provides a queryable interface with predictable latency and permissions. A single physical bucket may implement several layers, but security and ownership often justify separate logical or physical namespaces.

### The medallion pattern as a contract

Bronze, silver, and gold communicate levels of trust and purpose, not required products. Bronze should preserve source content and the fields needed to identify and replay it. For some sources, bronze contains untouched bytes; for others, it is a minimally transformed event envelope with the source payload and offsets. Appending new objects instead of modifying existing ones simplifies audit and replay, subject to retention, legal hold, and deletion policies.

Silver establishes a canonical representation. An order's amount might be stored as a fixed-precision decimal, timestamps normalized to UTC while retaining original offset if necessary, and multiple extracts deduplicated on source identity and version. Invalid records are routed to a controlled remediation process rather than silently discarded. Silver tables have explicit keys, schemas, and update rules.

Gold represents the consumer's view: order-line facts, customer lifetime spend, daily payment settlement totals, or a feature table. The same silver data can produce multiple gold products with distinct definitions and refresh requirements. Gold is not necessarily aggregated; a detailed, well-defined fact table is often the most useful serving product.

| Layer | Record identity | Typical write behavior | Principal consumer |
|---|---|---|---|
| Bronze | Source offset, extract ID, object checksum | Append or protected replacement under retention rules | Ingestion and replay jobs |
| Silver | Stable source/business key and version | Validated append or atomic merge | Data engineers and product builders |
| Gold | Declared business grain | Replace interval, incremental merge, or aggregate | Analysts, applications, models |

Layering costs additional storage and compute. A small stable dataset can use fewer layers if it remains reproducible and governed. Add boundaries when they isolate change, protect consumers, or enable a meaningful reuse pattern.

## 3. Object storage is not a relational database

Cloud object storage exposes named objects and metadata rather than conventional database pages or local file handles. An object key such as `bronze/orders/ingest_date=2026-01-05/run-184/part-0001.json` is an address, not a guarantee that a group of files is a complete dataset. Directory-like prefixes are useful for organization. Avoid assuming that a filesystem rename, multi-file write, or file listing provides an atomic table transaction.

Consider an engine writing twenty replacement files while another query is reading the old directory. If the writer removes old files first, the reader may see missing records. If it appends new files first, the reader may double-count. Failure midway produces an inconsistent dataset even though every individual object is valid.

An analytical table format introduces metadata that identifies which data files belong to a particular table version. The reader opens a consistent snapshot while a writer prepares new files and attempts to publish a new metadata version. Conflicting updates are detected according to the table format and catalog's commit protocol.

```mermaid
flowchart TD
    S1["Committed snapshot 41"] --> A["Existing files A and B"]
    W["Writer stages new files C and D"] --> V["Validate and prepare metadata"]
    V --> C{"Commit succeeds?"}
    C -->|Yes| S2["Committed snapshot 42"]
    C -->|No| R["Retry or reclaim orphan files safely"]
    S2 --> D["Files A, C and D"]
    Q["Concurrent reader"] --> S1
    Q2["New reader"] --> S2
```

Parquet is a *file format*, whereas Delta Lake, Apache Iceberg, and Apache Hudi are *table formats*. Table formats use data files plus metadata or logs to provide capabilities such as snapshot reads, schema evolution, and row-level changes, subject to engine and configuration support. A lakehouse uses this table abstraction to support reliable analytical workloads directly on lake storage. It does not automatically replace a dedicated warehouse: workload isolation, BI concurrency, and operational maturity still matter.

## 4. File formats and physical layout

CSV is readable and interoperable but lacks rich type information and requires parsers to scan textual rows. JSON supports nested and evolving data, making it convenient for event envelopes, but is verbose and can be expensive to scan. Avro encodes records with schemas and is useful for row-oriented event transport. Parquet and ORC store columnar data, which helps analytics read only requested columns and skip portions using statistics when supported.

For example, a query calculating the sum of order value by day needs only date and amount. In a columnar file the engine can often avoid reading email, product description and other fields. Similar adjacent values also compress well. Columnar encoding is less attractive when repeatedly retrieving or updating individual rows, a workload more suited to transactional stores.

### Partitioning and pruning

Partitioning groups data by a key such as business date or ingestion date. If queries filter one date out of 365 daily partitions, a compatible engine can skip most files; the actual savings depend on data distribution and layout. Choose a partition key from query patterns and operational update boundaries. Avoid high-cardinality keys such as customer ID if they create millions of tiny directories.

Ingestion date and business date answer different questions. Bronze can partition by arrival date to support replay and arrival monitoring, while silver can partition by event date for analytical filtering. Late records then update historical event partitions. If a table uses hidden or transformed partitioning, query predicates may be translated into partition filters by the engine.

```text
lake/
  bronze/orders/ingest_date=2026-01-05/run_id=184/...
  silver/order_events/event_date=2026-01-04/...
  gold/sales_daily/business_date=2026-01-04/...
```

An illustrative 200 GB/day feed split into 20,000 files averages 10 MB per file. Even a distributed engine must list, open, and schedule those files. Compaction can combine small data files into larger ones, for example targeting 128–512 MiB initially and tuning from metrics. Excessively large or uneven files can reduce parallelism. A file-size target is a measured operating parameter, not a law.

Partition pruning, column pruning, compression, sorting and clustering attack different costs. A sorted layout can improve min/max statistics without creating a new directory per value. All optimization jobs must preserve table consistency and respect snapshot retention.

## 5. Ingestion and time semantics

Batch ingestion captures data in discrete intervals. A database extract could query a half-open range of an update timestamp; an API job might persist pagination cursors; a file import can register a checksum or immutable delivery manifest. These boundaries matter because a retry must refer to the same logical data rather than replaying an arbitrary new source state.

Streaming ingestion uses a durable event log or another continuous source, with progress measured in partition-offset ranges or comparable tokens. It provides lower latency but requires handling duplicates, ordering, schema evolution, and consumer lag. CDC records often include a source log position, transaction information, and operation type so downstream consumers can reconstruct changes.

Store a stable ingestion identifier, the original event or extraction time, an ingestion timestamp, and source provenance. Event time is when the business event occurred; ingestion time is when the lake received it. A late click or corrected order may arrive days after its event time. Reprocessing by ingestion interval alone cannot fix a business-date aggregate unless the affected partitions are identified.

## 6. Schema evolution, discovery and publication

Schema-on-read means interpretation can occur when a reader accesses stored data. Schema-on-write means constraints or a representation are applied before publication. A real lake usually combines both: minimally interpreted bronze and strongly governed silver/gold tables. Neither eliminates validation.

Adding a nullable column is often compatible but can still surprise a downstream consumer using positional columns. Changing cents to dollars is a semantic breaking change even if the data type stays the same. Renaming, removing or reinterpreting fields requires a migration plan, versioned contract, dual publishing where appropriate, and consumer coordination.

A catalog maps a logical table name to its storage location, schema, format and related metadata. A governance system defines who may access data and for what purpose. Lineage records which sources and transformation versions built a published table. Without these capabilities, consumers cannot tell whether `sales_final_v7` is fresh, trustworthy or even owned.

Publication should occur only after validating schema and invariants, preparing the complete table update, and atomically committing the version where supported. Record the input bounds, write outcome, output version and quality findings. Orchestration must not mark a batch complete before the durable commit succeeds.

## 7. Worked design: a retail lake

Assume 250 GB of retained raw data per day and 30 days of hot raw retention. Before compression, replication, object versions and metadata, that is 7.5 TB of raw hot storage. If silver data averages 40% of the raw volume after conversion and is retained for 90 days, it adds approximately 9 TB. Gold size depends on grain, history and aggregates. Size each dataset separately rather than multiplying daily volume by one arbitrary retention policy.

A nightly order extract lands files with a manifest listing the expected objects and source bounds. CDC continuously lands payment changes. Click events are stored with event IDs and log coordinates. The canonical orders table merges source changes by primary key and version. Silver payments expose pending, settled and reversed payments, with reconciliation to provider totals. Gold revenue uses agreed accounting cutoffs rather than blindly summing every order status.

A crash after preparing files but before commit leaves staged files, not a published partial table. A crash after commit but before checkpoint advancement may cause the interval to repeat; the target must recognize the same logical batch or apply deterministic replacement. If source data is older than the retained raw horizon, a replay may require an authorized archive restore or fresh source extract.

## 8. AWS and Azure realization

On AWS, S3 stores the objects, Glue or a managed Spark environment processes them, the Glue Data Catalog can expose table metadata, and Athena can query compatible tables. Redshift may serve stable high-concurrency BI workloads. In an Azure-oriented design, Data Factory can coordinate extraction, ADLS Gen2 stores files, Databricks or another Spark engine transforms them, and Synapse or an appropriate SQL serving layer supports analytics. Event Hubs, MSK/Kinesis or Kafka can furnish a streaming ingress.

The design decision is not which logo to use. Assess source connectivity, supported table format and concurrency, catalog interoperability, data locality, security, compute cost, and your team's operational skills. Confirm actual compatibility of reader and writer versions before choosing a format.

## 9. Failure modes and design decisions

| Symptom | Likely underlying issue | Design response |
|---|---|---|
| Old report cannot be reproduced | Raw data expired, overwrite lost history, or logic version missing | Govern retention and retain versioned inputs and transformation metadata |
| Same files counted twice | Non-idempotent retries or indiscriminate directory scans | Manifest-based input selection and committed table versions |
| Scans become expensive | Too many tiny files, weak pruning, or unnecessarily wide scans | Measure plans, compact and redesign layout |
| Consumers disagree on revenue | No shared business contract | Govern definitions and publish canonical products |
| Restricted records persist in snapshots | Deletion policy ignored old versions or derived tables | Trace and execute governed deletion across data layers |

A lake becomes a data swamp when storage grows without a trusted discovery, ownership and quality process. Naming conventions help, but they do not establish semantic correctness. See [data quality](../09-Data-Quality/README.md) and [security and governance](../11-Security/README.md) for the cross-cutting policies.

## 10. Practice and interview reasoning

**Why not put everything in a warehouse?** A warehouse excels at governed relational analytics; raw events, files, and replay workloads may benefit from storage-compute separation. A lake alone may not provide the same serving predictability. Choose based on workload and operational needs, and explain when the two coexist.

**Why not partition by customer?** Ask whether common queries filter customer, the number and skew of customers, and the typical files per partition. A date layout plus clustering can produce better file sizes for large histories.

**How would you rebuild yesterday's report?** Identify the declared input snapshot or extract bounds, code version and dimensions, then create a new validated version of only the affected output. A report should not change silently because today's customer state differs.

**Exercise.** Generate 100,000 synthetic orders and split them into one-day, hourly, and per-customer layouts. Convert to Parquet, query seven days of data, compare files opened and bytes read, and document the trade-off. Add a late order and simulate a job crash after staging. Your design is complete when you can explain why the corrected table contains each order exactly once and how a reader avoids a partial view.
