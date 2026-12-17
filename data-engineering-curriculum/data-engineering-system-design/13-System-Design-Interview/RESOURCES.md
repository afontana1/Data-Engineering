# Learning resources and further study

This guide is self-contained at a conceptual level. Use official documentation to verify implementation-specific APIs, supported features, limits and prices in your chosen environment. The following are starting points, not claims that a particular version behaves identically.

- [Apache Spark documentation](https://spark.apache.org/docs/latest/) — SQL, structured streaming, execution and tuning.
- [Apache Kafka documentation](https://kafka.apache.org/documentation/) — partitioning, producer/consumer semantics and configuration.
- [Apache Iceberg documentation](https://iceberg.apache.org/) and [Delta Lake documentation](https://docs.delta.io/) — table metadata, snapshots, schema and maintenance.
- [Apache Airflow documentation](https://airflow.apache.org/docs/) — DAGs, execution, schedules and operation.
- [AWS documentation](https://docs.aws.amazon.com/) and [Microsoft Learn Azure documentation](https://learn.microsoft.com/azure/) — service capabilities, security and deployment.

Books for deeper conceptual study: *Designing Data-Intensive Applications*, *Fundamentals of Data Engineering*, and *Spark: The Definitive Guide*. Read chapters on storage, replication, transactions, batch/stream processing and distributed execution alongside this repository.

For practice, use local SQL datasets or SQL exercise platforms (e.g. LeetCode, HackerRank and StrataScratch); develop Python and Spark experiments using synthetic data. Solve correctness exercises before optimizing. A useful reading habit is to write down the guarantee a system actually makes, the failure assumptions behind it, and a small test that would falsify a misunderstanding.
