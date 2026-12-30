# Onion Architecture Example

## Core idea

Onion Architecture places the **domain model at the center**. Layers around it may depend inward, but inner layers must not depend on outer technical details.

```text
+--------------------------------------------------+
| Interfaces and infrastructure                    |
|   +------------------------------------------+   |
|   | Application services and ports          |   |
|   |   +----------------------------------+   |   |
|   |   | Domain entities and policies     |   |   |
|   |   +----------------------------------+   |   |
|   +------------------------------------------+   |
+--------------------------------------------------+

Dependency direction: outside ---> inside
```

## Layout

```text
src/
├── domain/            # innermost: entities and pricing policy
├── application/       # use-case orchestration and required ports
├── infrastructure/    # repository and payment implementations
├── interfaces/        # CLI delivery mechanism
└── main.py             # composition root
```

## What to notice

- The domain imports only Python standard-library modules.
- The domain contains behavior: items, totals, discount rules, and order submission.
- The application service coordinates the domain and declares infrastructure needs through ports.
- Infrastructure imports inward to implement those ports.
- The CLI is also outside the application core.

## Run

```bash
python -m src.main
```

## Test

```bash
python -m unittest discover -s tests -v
```

## Typical use cases

- domain-driven design;
- finance, insurance, healthcare, logistics, and billing;
- systems with durable business rules and replaceable infrastructure;
- modular monoliths with rich domain modules.

## Tradeoffs

A strong domain center protects business policy, but mapping between domain and persistence models can add work. Onion Architecture is often unnecessary for simple record-entry applications with little domain behavior.
