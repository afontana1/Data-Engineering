# Technical and scenario interview practice

[System design chapter](../README.md) · [Course index](../../README.md)

Treat interviewing as an explanation and debugging exercise, not an exercise in reciting definitions. Begin with the conceptual chapters, then answer these questions aloud. A strong answer defines the idea, gives an example, describes a failure mode, and explains what you would measure or test. When asked about a service or API, make clear what behavior is engine-dependent.

```mermaid
flowchart LR
    A["Conceptual chapter"] --> B["Explain without notes"]
    B --> C["Solve a tiny example"]
    C --> D["Inject a failure or edge case"]
    D --> E["Explain recovery and trade-offs"]
    E --> F["Time-boxed mock interview"]
    F -.-> A
```

## Recommended sequence

| Guide | Demonstrate that you can... |
|---|---|
| [SQL](sql-interview-questions.md) | Explain query semantics and fix fan-out, temporal joins and null handling |
| [PySpark](pyspark-interview-questions.md) | Read execution plans, diagnose skew and choose safe optimization |
| [AWS](aws-interview-questions.md) | Explain service boundaries, source impact, recovery and economics |
| [Scenario questions](scenario-based-questions.md) | Diagnose incidents by evidence, protect correct publication and recover safely |
| [System design](system-design-interview.md) | Scope, estimate, design, evaluate failures and communicate trade-offs |

## How to practice

Use a synthetic or properly authorized dataset, not production personal information. Start by writing the expected result for a small example on paper. Then write SQL or code, compare actual results, and deliberately include duplicates, late events, nulls, schema changes, overlapping intervals or failed commits. For cloud topics, you can design and estimate without provisioning billable services; if experimenting, set budgets, cleanup procedures and least-privilege roles.

A mock interview should end with a reasoned recommendation that is conditional on requirements. A good response to uncertainty is “I would verify the actual physical plan and measure X,” rather than claiming a universal rule about optimization. Ask a peer to challenge your assumptions.

### Self-review criteria

Can you define the exact grain? Does the answer hold on retry? What happens when an input is missing, duplicated, or delayed? Which metric detects the failure? Which decision depends on scale or engine implementation? Which trade-off or limitation have you acknowledged? Apply these questions to every practice answer.
