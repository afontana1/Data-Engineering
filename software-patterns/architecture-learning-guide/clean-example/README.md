# Clean Architecture Example

## Core idea

Clean Architecture separates code by **policy level**. Inner code contains durable business rules; outer code contains delivery and technology details.

```text
+--------------------------------------------------+
| Frameworks and drivers: CLI, in-memory database  |
|   +------------------------------------------+   |
|   | Interface adapters: controller,          |   |
|   | presenter, repository adapter            |   |
|   |   +----------------------------------+   |   |
|   |   | Use case: PlaceOrderInteractor   |   |   |
|   |   |   +--------------------------+   |   |   |
|   |   |   | Entity: Order            |   |   |   |
|   |   |   +--------------------------+   |   |   |
|   |   +----------------------------------+   |   |
|   +------------------------------------------+   |
+--------------------------------------------------+

Source dependencies point inward.

## Layout

```text
src/
├── entities/             # enterprise/domain business rules
├── use_cases/            # application-specific policy and boundaries
├── interface_adapters/   # controllers, presenters, data mappers
├── frameworks/           # runtime, database, concrete gateway
└── main.py                # composition root
```

## Request flow

```text
raw input dictionary
      |
      v
PlaceOrderController
      |
      v
PlaceOrderRequestModel
      |
      v
PlaceOrderInteractor
      |
      +--> Order entity
      +--> OrderGateway boundary
      +--> OutputBoundary
               |
               v
         PlaceOrderPresenter
               |
               v
           view model
```

## What to notice

- The controller translates transport-shaped data into a request model.
- The interactor contains application-specific orchestration.
- The entity contains business invariants and calculations.
- The presenter translates the use-case response into a view model.
- The use case depends only on boundaries it owns, not on concrete storage.
- The concrete gateway lives in the outer framework layer and imports inward.
- Framework code appears only at the outer edge and composition root.

## Run

```bash
python -m src.main
```

## Test

```bash
python -m unittest discover -s tests -v
```

## Typical use cases

- long-lived systems with many explicit use cases;
- applications supporting multiple delivery mechanisms;
- teams that want clear controller, interactor, presenter, and gateway roles;
- codebases where framework-independent tests are important.

## Tradeoffs

Clean Architecture makes boundaries highly visible, but a literal implementation can create many classes and data models. The extra ceremony is valuable only when the boundaries protect meaningful complexity or volatility.
