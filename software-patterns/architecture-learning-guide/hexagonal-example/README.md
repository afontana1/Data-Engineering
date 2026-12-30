# Hexagonal Architecture Example

## Core idea

Hexagonal Architecture describes the application as a core surrounded by **ports and adapters**.

```text
CLI adapter ---> PlaceOrder input port
                       |
                       v
                 application core
                  /            \
                 v              v
      OrderRepository port   PaymentGateway port
                 ^              ^
                 |              |
       in-memory adapter    fake-payment adapter
```

A **port** is an application-owned interface. An **adapter** connects a specific technology or delivery mechanism to that interface.

## Layout

```text
src/
├── domain/                 # business object
├── application/
│   ├── ports.py            # inbound and outbound ports
│   └── place_order.py      # use-case implementation
├── adapters/
│   ├── inbound/cli.py      # drives the application
│   └── outbound/           # driven adapters
└── bootstrap.py            # dependency injection / composition root
```

## What to notice

- The use case does not import the CLI, database adapter, or payment implementation.
- The inbound adapter calls an application-defined input port.
- Outbound adapters implement interfaces owned by the application.
- Tests can plug in in-memory or fake adapters without HTTP, databases, or vendors.
- Ports are phrased in application language, such as `save(order)` and `charge(amount)`, not vendor language.

## Run

```bash
python -m src.bootstrap
```

## Test

```bash
python -m unittest discover -s tests -v
```

## Typical use cases

- applications with several entry points, such as HTTP, CLI, queues, and scheduled jobs;
- systems integrating with payment providers, storage services, message brokers, or third-party APIs;
- codebases that need fast core tests;
- systems where infrastructure choices may change.

## Tradeoffs

Ports and adapters make dependencies explicit, but too many tiny interfaces can create ceremony. Create ports around meaningful application capabilities, not automatically around every class.
