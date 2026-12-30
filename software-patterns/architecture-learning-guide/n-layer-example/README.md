# N-layer Architecture Example

## Core idea

N-layer architecture divides a codebase into **logical responsibility layers**. The layers can all run in one process and one deployment unit.

This example uses four layers:

```text
Presentation layer
        |
        v
Application layer
      /     \
     v       v
Domain    Data-access layer
  ^           |
  +-----------+
```

The data-access layer maps and stores domain objects; the application layer coordinates both.

The exact ordering varies by organization. Traditional layered systems commonly allow upper layers to depend on lower layers.

## Layout

```text
src/
├── presentation/     # converts user input and prints output
├── application/      # coordinates the place-order operation
├── domain/           # order model and business rules
├── data_access/      # repository abstraction and implementation
└── main.py           # composition and one-process entry point
```

## What to notice

- Everything runs in a single Python process.
- Package boundaries, not network boundaries, separate responsibilities.
- The presentation layer calls the application layer.
- The application layer uses the domain and data-access layer.
- The code is easy to follow for a straightforward CRUD or business application.

## Run

```bash
python -m src.main
```

## Test

```bash
python -m unittest discover -s tests -v
```

## Typical use cases

- internal line-of-business applications;
- administrative portals;
- CRUD-oriented systems;
- small and medium web applications;
- teams that want familiar technical separation without many architectural abstractions.

## Tradeoffs

Layering is simple, but it can degrade into pass-through code such as controller → service → manager → repository. Traditional downward dependencies can also let persistence concerns shape the application more than intended.
