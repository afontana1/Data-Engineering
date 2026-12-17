# Data engineering learning roadmap

[Course index](../README.md) · [System design practice](README.md)

Use this roadmap as a flexible progression rather than a prerequisite checklist. Every phase has an output demonstrating understanding. Adapt pace to existing skills.

| Phase | Study | Demonstrate |
|---|---|---|
| 1 — Foundations | SQL joins/window functions, Python, Git, Linux, basic database transactions | Load a small order dataset and reproduce expected SQL results, including nulls and duplicates |
| 2 — Models and storage | [Lake](../01-Data-Lake-Architecture/README.md), [warehouse](../02-Data-Warehouse-Design/README.md), [modeling](../07-Data-Modeling/README.md) | Declare grain, design a star and historical dimensions; compare file layouts |
| 3 — Reliable ingestion | [Batch](../03-Batch-ETL-Pipeline/README.md), [orchestration](../06-Orchestration/README.md) | Build bounded, idempotent batches with manifests, publish gates and retries |
| 4 — Change and time | [Streaming](../04-Real-Time-Streaming/README.md), [CDC](../05-CDC-Pipeline/README.md) | Process event-time windows and source changes; replay duplicate/late events safely |
| 5 — Scale and operations | [Performance](../08-Performance-Optimization/README.md), [quality](../09-Data-Quality/README.md), [monitoring](../10-Monitoring/README.md) | Diagnose skew, enforce reconciliation, define SLOs and run failure experiments |
| 6 — Governance and economics | [Security](../11-Security/README.md), [cost](../12-Cost-Optimization/README.md) | Threat model, role policies, retention/recovery and a measured cost estimate |
| 7 — Architecture | [Case studies](case-studies/README.md), [practice](interview/README.md) | Present, defend and revise a complete design with assumptions and trade-offs |

Start with a local relational engine and small synthetic datasets. Add PySpark for distributed-processing concepts and a local or managed event log only when needed. For cloud study, map each architecture role to AWS and Azure alternatives; avoid memorizing services as a substitute for understanding. Learn the cost, access and teardown implications before creating cloud resources.

The capstone is a reproducible data product. Show the inputs, model, transformation logic, logical run identity, quality checks, commit protocol, recovery test, monitoring, security assumptions and estimated cost. Then scale the design on paper by 10x. Explain which decision changes first and why.
