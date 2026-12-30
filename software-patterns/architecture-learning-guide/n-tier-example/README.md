# N-tier Architecture Example

## Core idea

N-tier architecture is mainly about **runtime and deployment boundaries**. Each tier can execute in a different process, container, machine, or network zone.

This example uses three separately executable tiers:

```text
Presentation tier (CLI client)
          |
          | HTTP
          v
Application tier (order API)
          |
          | HTTP
          v
Data tier (SQLite-backed data service)
```

The data tier is exposed as a tiny HTTP service only to make the process boundary visible in a standard-library demo. In production, the application tier might instead communicate with PostgreSQL, DynamoDB, or another managed data system through its native protocol.

## Layout

```text
src/
├── presentation_tier.py  # sends user requests to the application tier
├── application_tier.py   # validates input and performs order logic
├── data_tier.py          # owns persistence
└── run_demo.py           # starts the two server processes and invokes the client
```

## What to notice

- The presentation tier cannot access SQLite directly.
- The application tier owns business-oriented request validation.
- The data tier stores records but does not understand the user interface.
- Failures and latency can occur at each network boundary.
- This example says little about how code *inside* a tier should be organized.

## Run

```bash
python -m src.run_demo
```

The demo starts the application and data tiers as child processes, places an order through the presentation tier, lists stored orders, and shuts everything down.

## Test

```bash
python -m unittest discover -s tests -v
```

## Typical use cases

- browser → API servers → database;
- desktop client → application server → database;
- web server → business service → data service;
- systems that need independent scaling or network-security zones.

## Tradeoffs

N-tier deployment can improve scaling, isolation, and security, but introduces distributed-system costs: latency, partial failure, retries, observability, and operational complexity.
