# Python Architecture Learning Guide

This repository contains five small, runnable examples of the same business capability: **placing an order**.

Using one scenario makes the architectural differences easier to see. The examples use only the Python standard library, so no package installation is required.

## Repository layout

```text
architecture-learning-guide/
├── n-tier-example/
├── n-layer-example/
├── hexagonal-example/
├── onion-example/
├── clean-example/
└── run_all_tests.py
```

Each example contains:

- a `src/` package with runnable code;
- a `tests/` directory;
- a local `README.md` explaining the architecture, dependencies, and tradeoffs.

## The question each architecture answers

| Architecture | Main question |
|---|---|
| N-tier | Where do parts of the system run, and which network boundaries separate them? |
| N-layer | How is one codebase logically divided by responsibility? |
| Hexagonal | Through which ports can the outside world drive or be driven by the application? |
| Onion | How do we keep the domain at the center and force dependencies inward? |
| Clean | How do we separate entities, use cases, interface adapters, and frameworks? |

## Run all tests

From this directory:

```bash
python run_all_tests.py
```

## Run each demonstration

```bash
cd n-tier-example
python -m src.run_demo

cd ../n-layer-example
python -m src.main

cd ../hexagonal-example
python -m src.bootstrap

cd ../onion-example
python -m src.main

cd ../clean-example
python -m src.main
```

## What to compare

While reading the examples, look for four things:

1. **Runtime boundaries:** Does communication happen through function calls or network calls?
2. **Source dependency direction:** Which packages import which other packages?
3. **Technology knowledge:** Does business logic know about HTTP, SQLite, or a specific vendor?
4. **Translation boundaries:** Where are raw input dictionaries converted into application or domain objects?

## Important perspective

Hexagonal, Onion, and Clean Architecture overlap heavily. They are not three mutually exclusive implementation recipes:

- Hexagonal emphasizes **ports and adapters**.
- Onion emphasizes the **domain at the center** and inward-pointing dependencies.
- Clean emphasizes **policy levels**, especially the distinction between entities and use cases.

One production system can reasonably be described using all three ideas.
