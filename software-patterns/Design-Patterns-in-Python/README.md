# Design Patterns in Python

A hands-on learning guide to reusable software design ideas, illustrated through 24 standalone examples in Python. The goal is not to memorize class diagrams or force a pattern into every program, but to recognize recurring design problems, understand the trade-offs of different solutions, and learn how to express those solutions naturally in Python.

## What are design patterns?

A **design pattern** is a named, reusable approach to a recurring software design problem. It describes how responsibilities can be distributed among objects, functions, or components so that a system is easier to understand, change, and maintain. A pattern is a conceptual blueprint, not a particular library, algorithm, or piece of code that must be copied verbatim.

For example, imagine an application that supports several payment providers. Putting every provider's logic into one large conditional makes adding a new provider increasingly difficult. The Strategy pattern offers another approach: define a common payment operation, provide independent implementations, and let the application delegate to the chosen implementation. The same idea applies to sorting policies, pricing rules, and text formatting.

Patterns give developers a shared vocabulary. Saying that a class is an Adapter communicates both its intended responsibility and why it exists. They also make design decisions more explicit: which parts should change independently, which details should remain hidden, and where dependencies should point.

### Why use design patterns?

- **Maintainability:** isolate responsibilities so a change in one part of a system has fewer unintended effects elsewhere.
- **Extensibility:** introduce new implementations or behaviors without repeatedly editing unrelated code.
- **Loose coupling:** depend on a stable contract rather than a particular implementation when that flexibility is useful.
- **Reusability:** reuse a proven design idea across otherwise unrelated problems.
- **Testability:** replace collaborators with simpler implementations and test behavior independently.
- **Communication:** use familiar names to explain design intentions and trade-offs during development and code review.

These benefits are not automatic. A pattern can introduce indirection, extra objects, more interfaces, and additional concepts for future maintainers. A straightforward function or conditional is often the better choice until there is a real reason to separate responsibilities. Patterns are tools for managing complexity, not a measure of code quality by themselves.

### Categories of design patterns

The classic *Design Patterns: Elements of Reusable Object-Oriented Software* by Erich Gamma, Richard Helm, Ralph Johnson, and John Vlissides (the **Gang of Four**, or GoF) organizes 23 patterns into three categories. This repository covers 19 of those patterns (some in Python-adapted forms), plus five related patterns or idioms. It is not an implementation of the complete GoF catalog.

| Category | Main concern | Question to ask |
| --- | --- | --- |
| Creational | Object creation | How should objects be created, configured, copied, or shared? |
| Structural | Object and component relationships | How can components fit together without becoming unnecessarily dependent on one another? |
| Behavioral | Collaboration and responsibility | How should behavior be selected, delegated, coordinated, or communicated? |
| Additional patterns and Python idioms | Architectural coordination, absent objects, wrapping, and language-level techniques | What other reusable approaches solve the problem naturally? |

The GoF classification places Flyweight under structural patterns. This guide also distinguishes a simple factory from the GoF Factory Method, and treats Blackboard, Null Object, Wrapper, Closure, and the simple factory as additional concepts rather than claiming they are separate GoF patterns.

### Design patterns in Python

Many classic patterns were described using class-oriented languages. Python often needs less scaffolding to express the same intent. In this project, look for the following language features:

| Python feature | Why it matters | Examples in this repository |
| --- | --- | --- |
| First-class functions and `Callable` | Functions can be passed around as interchangeable behavior instead of requiring a class for each behavior. | Strategy, Chain of Responsibility, Closure |
| Duck typing and `typing.Protocol` | Collaborators can satisfy a structural interface without inheriting from a common implementation. Protocol annotations help static type checkers; they do not generally enforce contracts at runtime. | Abstract Factory, Bridge, Observer, State |
| `dataclass` | Reduces repetitive code for data-bearing objects and collaborators. | Composite, Command, Prototype |
| Composition | An object holds and delegates to other objects; behavior can vary independently of inheritance. | Adapter, Bridge, Proxy |
| Decorators and closures | Functions can wrap other functions and capture configuration. | Decorator, Closure, Memento |
| Generators and iteration protocol | Traversal is supported directly by the language. | Iterator |
| `functools.cache` and `copy.deepcopy` | Standard-library tools can express sharing and copying without custom infrastructure. | Flyweight, Prototype, Memento |

Prefer the simplest Python implementation that preserves the pattern's intent. A class, protocol, function, or even a small dictionary can be sufficient depending on the problem.

## Table of contents

- [Getting started](#getting-started)
- [Creational patterns](#creational-patterns)
  - [Abstract Factory](#abstract-factory)
  - [Prototype](#prototype)
  - [Singleton](#singleton)
- [Structural patterns](#structural-patterns)
  - [Adapter](#adapter)
  - [Bridge](#bridge)
  - [Composite](#composite)
  - [Decorator](#decorator)
  - [Facade](#facade)
  - [Flyweight](#flyweight)
  - [Proxy](#proxy)
- [Behavioral patterns](#behavioral-patterns)
  - [Chain of Responsibility](#chain-of-responsibility)
  - [Command](#command)
  - [Iterator](#iterator)
  - [Memento](#memento)
  - [Observer](#observer)
  - [State](#state)
  - [Strategy](#strategy)
  - [Template Method](#template-method)
  - [Visitor](#visitor)
- [Additional patterns and Python idioms](#additional-patterns-and-python-idioms)
  - [Simple Factory](#simple-factory)
  - [Blackboard](#blackboard)
  - [Null Object](#null-object)
  - [Wrapper](#wrapper)
  - [Closure](#closure)
- [Choosing the right pattern](#choosing-the-right-pattern)
- [Suggested learning path](#suggested-learning-path)
- [Practice exercises](#practice-exercises)
- [Check the examples](#check-the-examples)
- [Further reading](#further-reading)

## Getting started

The examples require **Python 3.12 or newer** and use only the standard library. No package installation is required. Python 3.12 is the minimum because some modules use modern generic and type alias syntax.

From the repository root, check your Python version and run any example as a module:

```shell
python --version
python -m src.strategy
python -m src.command
```

You can also execute the files directly, for example `python src/visitor.py` (or `python .\src\visitor.py` in PowerShell). Every example has a guarded `if __name__ == "__main__":` demonstration, so importing it does not execute the demo.

To get the most out of each section:

1. Read the problem and imagine how you would solve it without the pattern.
2. Open the linked source file and identify its participants and their responsibilities.
3. Run the example and compare its behavior with the explanation.
4. Change or extend one implementation. Notice which other code must change, and which code stays untouched.
5. Consider the trade-offs: would this approach still be worthwhile in a smaller or larger application?

The examples are intentionally independent and small. They teach the core design ideas rather than providing production-ready implementations. The use cases below are general illustrations, not extra capabilities already implemented in the repository.

---

## Creational patterns

Creational patterns control how objects come into existence. They are useful when construction involves choices, configuration, copying, or lifetime management that clients should not have to handle directly.

### Abstract Factory

**Source:** [`src/abstractfactory.py`](src/abstractfactory.py) · **Run:** `python -m src.abstractfactory`

**Intent and purpose:** Provide an interface for creating families of related or compatible objects without exposing their concrete classes to the client. An abstract factory represents a whole product family, not just a single product.

**Problem it solves:** When several objects must work together, constructing them independently can lead to incompatible combinations. Imagine a cross-platform UI that accidentally combines Windows-style buttons with macOS-style menus. A platform factory can supply the matching components while the application remains unaware of their concrete implementations.

**How it works:** The client receives a factory that exposes creation operations for each product type. Concrete factories implement those operations consistently for their respective families. The client works with the returned products through their expected interfaces.

**In this repository:** `PetFactory` defines `get_pet()` and `get_food()`. `DogFactory` creates a `Dog` and returns dog food; `CatFactory` creates a `Cat` and returns cat food. `PetShop` accepts any `PetFactory`, calls its methods, and uses the `Pet` protocol's `speak()` operation. `get_factory()` selects a factory, optionally using a supplied random number generator. Food is represented as a string here, rather than a separate product hierarchy.

**Common use cases:** Cross-platform widget toolkits, families of database-specific components, environment-specific infrastructure, and matching game assets or themes.

**Benefits and shortcomings:** Keeps product selection in one place, encourages consistent families, and makes switching a family straightforward. However, adding a new type of product (for example, `get_toy()`) can require changing every factory. Factories may also multiply the number of classes for a small problem.

**Related patterns:** [Simple Factory](#simple-factory) centralizes creation of a single product; the classic Factory Method uses a creator's overridable creation operation. Abstract factories can themselves use factory methods or [Prototype](#prototype) to produce objects.

### Prototype

**Source:** [`src/prototype.py`](src/prototype.py) · **Run:** `python -m src.prototype`

**Intent and purpose:** Create new objects by copying an existing, configured object rather than rebuilding its configuration from scratch.

**Problem it solves:** Some objects have expensive initialization, many configuration options, or nested state. Repeating constructor calls and configuration steps is tedious and may lead to inconsistent results. A prototype provides a starting point that clients can clone and customize without knowing every detail of construction.

**How it works:** A prototype exposes a cloning operation that returns another object with the appropriate state. The design must decide whether nested data is shared (shallow copy) or copied (deep copy), and how changes to the clone are applied.

**In this repository:** `Prototype.clone()` uses `deepcopy(self)` and then applies named changes with `setattr`, rejecting unknown attributes. `Point` inherits this method and contains coordinates and a mutable `tags` list. Cloning a point with `x=10` and appending to the clone's tags leaves the original list unchanged. The method does not automatically re-run constructor validation after applying overrides.

**Common use cases:** Game entity templates, document templates, preconfigured test fixtures, configuration variants, and copying complex in-memory structures.

**Benefits and shortcomings:** Simplifies duplication and preserves existing configuration. Deep copies can consume significant time and memory, duplicate data that should be shared, and fail or behave unexpectedly for resources such as locks, sockets, or file handles. Copying is not a substitute for validating invariants.

**Python perspective:** `copy.copy`, `copy.deepcopy`, and `dataclasses.replace` offer different copying semantics. `dataclasses.replace` is often simpler for dataclasses, but does not independently deep-copy every field.

**Related patterns:** [Memento](#memento) copies state to restore an existing object rather than to create a new working object; [Flyweight](#flyweight) shares common state instead of duplicating it; [Abstract Factory](#abstract-factory) can create objects from stored prototypes.

### Singleton

**Source:** [`src/singleton.py`](src/singleton.py) · **Run:** `python -m src.singleton`

**Intent and purpose:** Ensure that a class has a single shared instance within a defined scope and provide a way to access it.

**Problem it solves:** Some resources or services are intended to have one owner or shared identity. If unrelated parts of a program create their own instances, they may duplicate initialization or hold inconsistent state. The Singleton pattern centralizes instance creation.

**How it works:** The class controls allocation and retains the instance so subsequent requests return it instead of allocating another. The exact lifetime and scope matter: one instance in a Python interpreter is not one instance across every process or machine.

**In this repository:** `Singleton.__new__()` stores an instance in a class variable and returns it on later calls for the demonstrated class. The second implementation, `Borg`, gives distinct objects the same `__dict__`. The demo compares identity with `is` and observes shared `value`: the Singleton shares identity, while Borg shares state. Borg is a related monostate idiom, not the same guarantee as Singleton.

**Common use cases:** A deliberately process-local service registry, a shared configuration object, or a coordinator with a clearly defined lifecycle. These are possible uses, not requirements to implement every such service as a singleton.

**Benefits and shortcomings:** Centralizes access and avoids accidental duplicate instances in the intended scope. It also creates hidden dependencies and global mutable state, complicates tests and lifecycle management, and can cause concurrency problems. The example does not guarantee thread-safe initialization or robust singleton behavior across subclass hierarchies. Repeated construction can also re-run `__init__` in classes that define it.

**Python perspective:** A module-level object or an explicitly constructed dependency passed to clients is frequently simpler and easier to test. Use a singleton only when shared identity is actually required.

**Related patterns:** [Flyweight](#flyweight) may share many objects, usually one per key, rather than a single global instance. A factory can manage object lifetime without exposing a global singleton.

---

## Structural patterns

Structural patterns describe how components are composed, how interfaces fit together, and how existing behavior can be reused without tightly coupling clients to implementation details.

### Adapter

**Source:** [`src/adapter.py`](src/adapter.py) · **Run:** `python -m src.adapter`

**Intent and purpose:** Convert the interface of an existing object into an interface a client expects, allowing otherwise incompatible components to work together.

**Problem it solves:** A legacy class or external library may already provide the behavior you need, but with a different method name, argument format, or result format. Changing the third-party code or rewriting all clients is often unnecessary or impossible.

**How it works:** An adapter implements the target interface and delegates to the existing object (the adaptee), translating calls and results as needed. A client depends on the target interface rather than the adaptee's original interface.

**In this repository:** `Adaptee.specific_request()` provides an existing operation. `Adapter.request()` translates the expected method name into that operation. `UppercasingWriter` wraps a `TextIO` stream and forwards `write()` after uppercasing the text. The first example is a direct interface adapter; the second is also decorator-like because it preserves the write interface while changing behavior. The caller retains ownership of the underlying stream.

**Common use cases:** Legacy system integration, third-party SDK wrappers, converting between data models, and adapting external APIs to a project's internal contracts.

**Benefits and shortcomings:** Reuses existing implementations, isolates integration details, and reduces changes to clients. Translation adds complexity and may lose information when the interfaces have different semantics. An adapter cannot manufacture functionality the adaptee lacks. It should also clearly document ownership and error handling.

**Related patterns:** [Facade](#facade) simplifies a subsystem rather than making an interface compatible; [Decorator](#decorator) adds responsibilities while retaining an interface; [Bridge](#bridge) intentionally separates dimensions of variation in a design; [Wrapper](#wrapper) is the general mechanism many of these patterns use.

### Bridge

**Source:** [`src/bridge.py`](src/bridge.py) · **Run:** `python -m src.bridge`

**Intent and purpose:** Separate an abstraction from its implementation so that both can vary independently.

**Problem it solves:** When a design has two independent dimensions of variation, inheritance can create a combinatorial explosion. For example, adding multiple shapes and multiple rendering backends could require a subclass for every shape/backend combination. Composition separates these two choices.

**How it works:** An abstraction contains a reference to an implementation interface. The abstraction handles higher-level operations and delegates implementation-specific work to the selected backend. New abstractions and new implementations can be introduced without defining every possible combination as a class.

**In this repository:** `Circle` owns geometry (`x`, `y`, and `radius`) and resize behavior. `DrawingAPI` defines the rendering contract. `DrawingAPI1` and `DrawingAPI2` are interchangeable backends that print different representations. `Circle.draw()` delegates to its injected backend. The demo uses both backends; negative radii and resize factors are rejected. Only one shape abstraction is implemented, but additional shapes could extend the design.

**Common use cases:** Graphics rendering, platform-independent UI components, storage backends, device-independent controls, and separating high-level services from implementation-specific drivers.

**Benefits and shortcomings:** Avoids a proliferation of subclasses, enables independent evolution, and makes implementation substitution easier. The extra abstraction layer may be unnecessary when only one implementation exists and no independent variation is expected. A poor backend contract can also leak implementation details into the abstraction.

**Related patterns:** [Adapter](#adapter) reconciles interfaces that already differ; Bridge is about designing independent variation. [Strategy](#strategy) also uses delegation but focuses on interchangeable algorithms rather than two evolving dimensions. [Abstract Factory](#abstract-factory) can help assemble compatible abstraction/implementation combinations.

### Composite

**Source:** [`src/composite.py`](src/composite.py) · **Run:** `python -m src.composite`

**Intent and purpose:** Represent part-whole hierarchies as trees and allow clients to treat individual objects and groups of objects through a common interface.

**Problem it solves:** Tree-like structures often contain both individual elements and containers. Without a common interface, client code must repeatedly distinguish leaves from groups and manually traverse nested structures.

**How it works:** A component interface defines operations common to both leaves and composites. A leaf performs the operation directly; a composite stores children and delegates the operation to them, potentially recursively.

**In this repository:** `Component` defines `perform()`. A `Leaf` prints its name, while `Composite` holds a list of components and calls `perform()` on each child. A composite can contain another composite, so the demo prints `first` and `nested` without the caller needing special traversal logic. Child management (`add()` and `remove()`) belongs only to the composite, not the shared protocol.

**Common use cases:** File and folder trees, UI layouts, organization charts, scene graphs, nested menus, and groups of tasks or permissions.

**Benefits and shortcomings:** Simplifies recursive operations and makes new component types easy to integrate. A common interface can be too general when leaves and containers need different capabilities. Very deep recursion may hit Python's recursion limit, and cycles can cause infinite traversal unless prevented. This example does not enforce acyclic ownership or single-parent relationships.

**Related patterns:** [Iterator](#iterator) can traverse a composite structure; [Visitor](#visitor) can perform multiple type-specific operations over its elements; [Decorator](#decorator) wraps a single component to add behavior, whereas a composite aggregates multiple components.

### Decorator

**Source:** [`src/decorator.py`](src/decorator.py) · **Run:** `python -m src.decorator`

**Intent and purpose:** Add responsibilities to an existing object or callable without modifying its underlying implementation or creating a subclass for every combination of behaviors.

**Problem it solves:** Cross-cutting concerns such as logging, timing, caching, or authorization appear in many operations. Duplicating them inside each operation mixes unrelated responsibilities and makes future changes harder. Wrapping existing behavior lets these concerns remain separate and reusable.

**How it works:** The classic object-oriented Decorator exposes the same component interface and holds a wrapped component. It performs extra work before or after delegating. Python function decorators use a closely related wrapping technique: a decorator receives a callable and returns a replacement callable. Python's `@` syntax itself is broader than the GoF pattern; not every use of it is a GoF Decorator.

**In this repository:** `time_this()` returns `decorated()`, which measures elapsed time using `perf_counter()`, invokes the original function, and prints timing in a `finally` block even when the call raises an exception. `@wraps(function)` preserves metadata and the `__wrapped__` reference. Generic parameters preserve the callable's type signature for type checking. The `count()` function remains focused on counting.

**Common use cases:** Instrumentation, memoization, validation, retry logic (when safe), authorization checks, and adding optional capabilities to objects.

**Benefits and shortcomings:** Enables reusable, composable behavior without deep inheritance. Stacking wrappers can make the actual call flow less obvious; ordering matters, and side effects may interact. Function wrappers may also require extra care for asynchronous functions and generators, whose work happens at different times. This example times a synchronous call.

**Related patterns:** [Closure](#closure) is the language mechanism used here to retain the original function. [Proxy](#proxy) primarily controls access; [Adapter](#adapter) changes the expected interface; [Wrapper](#wrapper) describes the general delegation mechanism.

### Facade

**Source:** [`src/facade.py`](src/facade.py) · **Run:** `python -m src.facade`

**Intent and purpose:** Provide a simplified, high-level interface to a complex subsystem.

**Problem it solves:** Clients may need to coordinate several low-level components in a particular order to perform one common task. Repeating that knowledge throughout an application creates unnecessary coupling and makes workflow changes expensive.

**How it works:** A facade exposes convenient operations and coordinates the underlying components internally. Clients can interact with the facade without needing to know every subsystem detail. A facade does not necessarily prevent advanced clients from accessing individual components when appropriate.

**In this repository:** `Computer.start()` coordinates `CPU`, `Memory`, and `HardDrive`. It freezes the CPU, reads data from the drive, loads memory, jumps to a position, and executes. The client makes one call instead of knowing this sequence. The hardware operations are illustrative stubs; the facade is not a real computer boot implementation.

**Common use cases:** Service-layer APIs, initialization and shutdown workflows, media processing pipelines, SDK entry points, and coordinating multiple subsystems behind a convenient interface.

**Benefits and shortcomings:** Reduces coupling to subsystem internals, centralizes common orchestration, and makes frequent operations easier to use. A facade can become a large, overly powerful object if every responsibility is placed inside it. A simplified interface may also omit advanced options, and error handling across multiple operations still needs careful design.

**Related patterns:** [Adapter](#adapter) targets compatibility with an expected interface; a facade primarily simplifies access. [Proxy](#proxy) stands in for a specific service and controls access. An [Abstract Factory](#abstract-factory) may help construct the components a facade coordinates.

### Flyweight

**Source:** [`src/flyweight.py`](src/flyweight.py) · **Run:** `python -m src.flyweight`

**Intent and purpose:** Reduce memory consumption by sharing common state across many fine-grained objects.

**Problem it solves:** Large collections may contain thousands or millions of objects that duplicate the same information. Keeping a separate copy of identical, unchanging state wastes memory when those objects could instead refer to a shared representation.

**How it works:** Separate **intrinsic state** (shared, typically immutable data) from **extrinsic state** (data specific to each usage or context). A flyweight factory or cache returns an existing shared object for a matching key rather than constructing another equivalent object.

**In this repository:** `GeneticPattern` is a frozen, slotted dataclass representing shared genetic code. The `@cache`-decorated `pattern_for(code)` returns a cached pattern for each code. `FamilyMember` retains its own name and family ID and references a shared `GeneticPattern`. Two members with code `ATAG` hold the same genetics object, as demonstrated by an identity comparison with `is`.

**Common use cases:** Text glyphs, repeated textures or meshes in games, interned symbols, immutable configuration values, and large collections containing repeated metadata.

**Benefits and shortcomings:** Can reduce memory usage substantially when intrinsic state repeats frequently. It adds lookup and state-separation complexity, and the savings may be negligible when most keys are unique. Shared mutable objects can introduce unintended changes across clients. `functools.cache` is unbounded, so the example retains cached patterns until cleared or the interpreter exits. Measure memory before optimizing and consider bounded caching or explicit lifecycle management when appropriate.

**Related patterns:** [Singleton](#singleton) limits identity to one instance; Flyweight shares potentially many instances indexed by distinct keys. [Prototype](#prototype) duplicates configured objects rather than sharing their common state. A [Simple Factory](#simple-factory) can manage flyweight creation and reuse.

### Proxy

**Source:** [`src/proxy.py`](src/proxy.py) · **Run:** `python -m src.proxy`

**Intent and purpose:** Provide a substitute for another object that controls how clients access the real object.

**Problem it solves:** Direct access to a service may be expensive, remote, restricted, or require additional policy checks. Clients should be able to use the expected service interface without managing those concerns themselves.

**How it works:** The proxy implements the same service contract, holds or obtains a reference to the real service, and decides when or how to delegate operations. Common variants include virtual proxies (lazy initialization), protection proxies (access control), remote proxies, and caching proxies.

**In this repository:** `Arithmetic` defines four operations. `Math` implements them, and `SafeMathProxy` forwards addition, subtraction, multiplication, and ordinary division. For a zero denominator, it intercepts the call and returns positive infinity instead of allowing division to raise an exception. This is an intentionally simplified policy, not a mathematically general treatment of division by zero: `0/0` and negative numerators would also return positive infinity.

**Common use cases:** Lazy loading of expensive resources, permission checks, caching remote responses, rate limiting, and service clients that hide remote communication.

**Benefits and shortcomings:** Centralizes access policy and can keep clients independent of resource lifecycle or transport. Extra indirection adds overhead and can hide network failures or latency. If a proxy changes observable behavior, document that difference to avoid surprising clients that expect the original contract. A security proxy must not leave alternative unprotected access paths.

**Related patterns:** [Decorator](#decorator) usually adds responsibilities, whereas Proxy primarily mediates access; [Adapter](#adapter) translates interfaces; [Facade](#facade) simplifies a subsystem. [Wrapper](#wrapper) is a broader technique used by proxies.

---

## Behavioral patterns

Behavioral patterns focus on communication, algorithms, and the distribution of responsibilities. They help keep collaborating components independent while giving their interactions a clear structure.

### Chain of Responsibility

**Source:** [`src/chainofresp.py`](src/chainofresp.py) · **Run:** `python -m src.chainofresp`

**Intent and purpose:** Pass a request through a sequence of handlers, allowing each handler to decide what work it is responsible for rather than binding the sender to a specific handler.

**Problem it solves:** Request processing often involves several independent rules or possible recipients. A large method that knows every rule becomes difficult to extend and test. A chain lets each rule focus on its own concern and allows the processing order to be configured independently.

**How it works:** Handlers share a common request interface. In the classic form, each handler processes a request or forwards it to the next handler; a chain may stop when one handler accepts the request. A related pipeline form lets multiple handlers process the same request in sequence.

**In this repository:** `Garage` holds a list of callables accepting a `Car`. `handle_fuel()`, `handle_km()`, and `handle_oil()` each inspect and conditionally modify the car. `handle_car()` invokes all handlers in registration order. A default car receives fuel, an inspection, and oil. This is the pipeline-style variant: no handler returns a signal that stops processing, and the handlers do not hold references to their successors.

**Common use cases:** Request middleware, validation and transformation pipelines, logging handlers, event propagation, support escalation, and authorization workflows.

**Benefits and shortcomings:** Individual handlers are easy to add, reorder, remove, and test. However, behavior can become order-dependent, tracking which handler did what can be difficult, and some chain designs may leave a request unhandled. In this example, exceptions interrupt the sequence and earlier changes are not rolled back. Define stopping rules and error handling explicitly.

**Related patterns:** [Command](#command) encapsulates an action as an object; [Decorator](#decorator) layers behavior around another operation; [Strategy](#strategy) generally selects one interchangeable algorithm rather than running a sequence of handlers.

### Command

**Source:** [`src/command.py`](src/command.py) · **Run:** `python -m src.command`

**Intent and purpose:** Encapsulate a request or operation as an object so that it can be executed, stored, queued, logged, or reversed independently of the caller that initiated it.

**Problem it solves:** A button, job scheduler, or command history should not need to know the details of every action it invokes. Direct method calls are hard to store as meaningful units of work, particularly when an application needs undo and redo.

**How it works:** A command contains the action's parameters and any necessary receiver or state. An invoker executes the command through a common interface. The receiver performs or holds the actual application state. An undoable command also records enough information to reverse the action.

**In this repository:** `Command` defines `execute()` and `undo()`. `Document` is the receiver, and `AppendText` stores the text to append plus the document's previous text. `CommandProcessor` is the invoker: it maintains executed and undone stacks. Running a new command clears the redo stack; undo moves a command to the undone stack, and redo executes it again. The demonstration changes `Hello world` to `Hello` and back to `Hello world`.

**Common use cases:** Text editors, drawing applications, GUI actions, job queues, workflow orchestration, and undoable game operations.

**Benefits and shortcomings:** Decouples action initiation from execution and provides a natural way to manage history. It introduces extra objects and can consume considerable memory if every command stores large snapshots. Not every action can be undone: sending an email or making an external payment may require a compensating action instead. The example assumes controlled sequential edits and separate command instances for history entries; it does not persist commands or provide distributed transaction guarantees.

**Related patterns:** [Memento](#memento) can capture pre-command state for undo; [Composite](#composite) can group several commands into a macro command; [Strategy](#strategy) encapsulates interchangeable algorithms, while Command represents a particular action request with its context.

### Iterator

**Source:** [`src/iterator.py`](src/iterator.py) · **Run:** `python -m src.iterator`

**Intent and purpose:** Provide sequential access to elements of a collection or data source without exposing how those elements are stored or generated.

**Problem it solves:** Clients should not have to understand whether a collection is backed by an array, linked structure, tree, file, or generated sequence. A consistent traversal interface lets the collection control iteration while the client focuses on processing elements.

**How it works:** An iterator maintains traversal state and produces the next element on demand. In Python, `iter()` obtains an iterator and `next()` advances it; exhaustion is signaled by `StopIteration`. An iterable can supply an iterator without itself being one. A `for` loop uses this protocol automatically.

**In this repository:** The example first iterates over a tuple and then uses `numbers(stop)`, a generator that delegates to `range(stop)` with `yield from`. The generator produces integers lazily and rejects negative bounds when iteration begins. For `numbers(5)`, it produces `0` through `4` without constructing a list of those values.

**Common use cases:** Streaming large files, paginated API results, database cursors, tree traversal, processing large datasets, and lazy or potentially infinite sequences.

**Benefits and shortcomings:** Hides representation details and can reduce memory usage by producing values on demand. Iterators are commonly single-pass; consuming one may leave it exhausted. Lazy computation also delays errors and side effects until values are requested. Mutation of the underlying collection during traversal may cause inconsistent behavior or exceptions, depending on the implementation.

**Python perspective:** Prefer built-in iteration, generator expressions, and generator functions before implementing custom `__iter__()` and `__next__()` methods. An iterator is not necessarily a collection, and it does not have to support indexing or `len()`.

**Related patterns:** [Composite](#composite) provides hierarchical structures that iterators may traverse; [Visitor](#visitor) separates operations over elements from their representation. Traversal order and the operation performed during traversal are separate design decisions.

### Memento

**Source:** [`src/memento.py`](src/memento.py) · **Run:** `python -m src.memento`

**Intent and purpose:** Capture an object's internal state so that it can be restored later, ideally without exposing or compromising the object's encapsulation.

**Problem it solves:** Undo, checkpoints, and failed operations often require returning objects to a previous valid state. Scattering knowledge of every internal field across client code makes restoration fragile when an object changes.

**How it works:** In the classic pattern, an originator creates a snapshot (memento) of its state and knows how to restore it. A caretaker stores the memento without needing to manipulate the snapshot's internals. Snapshots can store full copies or a more compact representation as long as they support restoration.

**In this repository:** `Memento.capture()` makes a deep copy of `vars(target)` and `restore()` replaces the object's attribute dictionary contents. `Transaction` captures snapshots of one or more targets, refreshes them on `commit()`, and restores them on `rollback()`. The `@transactional` decorator snapshots an instance before invoking its method; if an `Exception` is raised, it restores the snapshot and re-raises the exception. `Counter.increase()` demonstrates rolling back an invalid negative value.

**Common use cases:** Editor undo histories, game checkpoints, in-memory configuration rollback, simulation snapshots, and restoring state after a failed validation.

**Benefits and shortcomings:** Centralizes state restoration and can protect against partial changes. Full deep copies may be costly, and restoring one object may not restore all external references or related objects. The example directly inspects `__dict__` rather than strictly preserving classic originator encapsulation; it requires compatible objects with copyable state, does not support all slotted objects, and cannot reverse external effects such as file writes or database changes. It is not an ACID database transaction.

**Related patterns:** [Command](#command) records actions and can use a memento for undo; [Prototype](#prototype) copies objects to create new instances rather than restore an existing identity; [Decorator](#decorator) supplies automatic rollback behavior in this implementation.

### Observer

**Source:** [`src/observer.py`](src/observer.py) · **Run:** `python -m src.observer`

**Intent and purpose:** Establish a one-to-many relationship in which interested observers are notified when a subject publishes an event or changes state.

**Problem it solves:** When an event affects multiple components, directly calling every dependent component makes the event producer tightly coupled to its consumers. Adding another consumer then requires editing the producer. Observer allows consumers to subscribe independently.

**How it works:** A subject exposes registration and notification operations. Observers implement a common notification contract. The subject keeps track of registered observers and invokes them when an event occurs. Observers can generally subscribe and unsubscribe during the application's lifetime.

**In this repository:** `Listener` defines `notify(event)`. `Subject` maintains listeners, registers them by identity (not equality), unregisters them, and notifies a tuple snapshot of the listener list. `NamedListener` prints received events. The demo registers listeners A and B and sends `hello` to both. Iterating over a tuple allows registration changes during notification without changing that particular traversal.

**Common use cases:** GUI event listeners, model/view updates, application domain events, monitoring, reactive systems, and notification mechanisms.

**Benefits and shortcomings:** Decouples event producers from specific consumers and supports dynamic subscriptions. Hidden dependencies and event cascades may be difficult to debug. The example invokes listeners synchronously and in registration order; slow listeners delay the publisher, and an exception can prevent later listeners from receiving the event. Strong references to listeners may keep them alive unless they unsubscribe. Production systems may need weak references, error isolation, concurrency, or asynchronous delivery.

**Related patterns:** Publish/subscribe extends similar ideas through brokers or channels and may be asynchronous. [Blackboard](#blackboard) coordinates knowledge sources through shared state; [Command](#command) can represent work triggered by an event. The classic Mediator pattern centralizes complex interactions between peers rather than merely broadcasting notifications.

### State

**Source:** [`src/state.py`](src/state.py) · **Run:** `python -m src.state`

**Intent and purpose:** Allow an object to change its behavior according to its current internal state by delegating state-dependent operations to state objects.

**Problem it solves:** Objects with many modes or lifecycle stages can accumulate repeated conditionals checking their current status. As the number of operations and transitions grows, these conditionals become harder to maintain and can allow invalid combinations of behavior.

**How it works:** A context holds a reference to its current state. State implementations provide behavior appropriate to that state. Transitions replace the current state when an event occurs. Depending on the design, the context, the states, or a separate transition table controls which transitions are valid.

**In this repository:** `Radio` has two `BandState` instances, AM and FM, implementing the `RadioState` protocol. Each holds its own cyclic iterator of stations. `Radio.scan()` delegates to its current state, and `toggle()` delegates the transition to the opposite band. Both state objects persist, so returning to AM resumes its previous station position rather than starting over. The states use the same concrete class with different data.

**Common use cases:** Order lifecycles, document approval workflows, traffic lights, connection state machines, game character modes, and device interfaces.

**Benefits and shortcomings:** Localizes state-specific behavior and can make transitions explicit. A design with many states may introduce many objects or classes, and transitions scattered across implementations may be difficult to audit. This demo has only two tightly connected states; a larger application may benefit from a transition table or formal finite-state machine. Simple modes may need only an enum and a few conditionals.

**Related patterns:** [Strategy](#strategy) looks structurally similar but represents an algorithm choice rather than a changing lifecycle state; [Memento](#memento) can preserve state for restoration; [Observer](#observer) can notify other components of transitions.

### Strategy

**Source:** [`src/strategy.py`](src/strategy.py) · **Run:** `python -m src.strategy`

**Intent and purpose:** Define a family of interchangeable algorithms or policies and allow a client to select one without changing the code that uses it.

**Problem it solves:** A class responsible for a task may also need to support several different ways of performing that task. Putting every algorithm inside the class introduces conditional logic and mixes business behavior with algorithm selection.

**How it works:** A context depends on a common strategy interface and delegates a variable operation to the chosen strategy. Strategies can be selected at construction time or replaced later. In Python, functions are often sufficient when the strategy has little or no internal state.

**In this repository:** `Strategy` is a `Callable[[str], str]` type alias. `Formatter` holds a callable and delegates `format()` to it. The default is `str.casefold`, and the demo replaces it with `uppercase` and then `titlecase`, producing `hello world`, `HELLO WORLD`, and `Hello World` for the same input. No strategy class hierarchy is necessary.

**Common use cases:** Pricing and discount policies, sorting or ranking rules, compression, authentication methods, routing algorithms, data formatting, and choosing a calculation method.

**Benefits and shortcomings:** Isolates algorithms, makes them independently testable, and permits new strategies without changing the context. The client or configuration still has to choose the correct strategy. A shared interface must be meaningful across alternatives, and overusing strategies for tiny differences may introduce unnecessary abstractions. Stateful strategies may require lifecycle or concurrency considerations.

**Related patterns:** [State](#state) delegates behavior according to an evolving internal state; [Template Method](#template-method) varies steps through inheritance rather than swapping a composed algorithm; [Bridge](#bridge) separates independent abstraction and implementation dimensions; [Closure](#closure) is a convenient way to build configured strategies.

### Template Method

**Source:** [`src/template.py`](src/template.py) · **Run:** `python -m src.template`

**Intent and purpose:** Define the skeleton of an algorithm in a base class while allowing subclasses to implement or customize selected steps without rewriting the overall sequence.

**Problem it solves:** Several related workflows may have the same high-level structure but different details. Duplicating the full workflow in each class risks inconsistent validation, sequencing, and maintenance. A template method centralizes what should remain stable and exposes the parts that vary.

**How it works:** A base class implements a template method that calls primitive operations in a defined order. Some operations may be abstract, while others have defaults or optional hooks. Subclasses supply the variable steps; the base class controls the algorithm's flow.

**In this repository:** `Game.play()` validates the player count, initializes the game, cycles through turns until `is_finished()` returns true, and returns `winner()`. `Game` declares the abstract operations `initialize()`, `make_play()`, `is_finished()`, and `winner()`. `FirstToThree` implements the rules by incrementing the current player's score until one reaches three. `play(2)` returns player index `0`. The subclass does not need to duplicate the turn loop.

**Common use cases:** Data import workflows, test framework setup and teardown, report generation, game loops, and processing pipelines with a fixed sequence of customizable steps.

**Benefits and shortcomings:** Reuses a consistent workflow, prevents duplicated orchestration, and makes customization points clear. Inheritance tightly couples subclasses to base-class assumptions, and a base class with too many hooks can become fragile. A subclass that fails to reach a termination condition could also keep this example's loop running indefinitely. Python does not inherently prohibit overriding the template method.

**Related patterns:** [Strategy](#strategy) favors composition and runtime substitution; Template Method favors inheritance and a fixed algorithm skeleton. The classic Factory Method (contrasted with [Simple Factory](#simple-factory)) can be a creation step inside a template method. [Facade](#facade) may also coordinate steps, but it does not require subclass hooks.

### Visitor

**Source:** [`src/visitor.py`](src/visitor.py) · **Run:** `python -m src.visitor`

**Intent and purpose:** Separate operations performed on a family of object types from the object types themselves, making it easier to add new operations without editing every element class.

**Problem it solves:** A stable object structure, such as a syntax tree, may need many independent operations: evaluation, validation, formatting, optimization, or code generation. Putting every operation on every node class distributes related logic across the whole hierarchy.

**How it works:** A visitor defines operations appropriate to each element type. The classic GoF version uses `accept(visitor)` on elements and type-specific visitor methods, commonly achieving double dispatch. Python can also dispatch directly based on the runtime type of an argument using `singledispatchmethod`, as this example does.

**In this repository:** `Constant`, `BinaryExpression`, and `EchoStatement` are frozen dataclass node types. `CodeGeneratorVisitor.visit()` dispatches to registered handlers based on node type. Constants emit `push` instructions; binary expressions recursively visit both operands and then emit the operator; echo statements visit their expression and emit `print`. Unsupported nodes and operators raise explicit errors. The demo for `echo 2 + 3` emits:

```text
push 2
push 3
+
print
```

**Common use cases:** Compilers and abstract syntax trees, static analysis, document processing, serialization, expression evaluation, and transformations over structured data.

**Benefits and shortcomings:** Keeps each operation cohesive and leaves existing node classes unchanged when adding new visitors. Conversely, introducing a new node type may require updating many visitors. Visitors can become coupled to internal element representation, and recursive traversal can be problematic for deeply nested or cyclic structures. This is an educational code generator, not a complete compiler or interpreter.

**Related patterns:** [Composite](#composite) provides tree-like structures commonly visited; [Iterator](#iterator) focuses on traversal, while Visitor focuses on type-specific operations; [Strategy](#strategy) swaps algorithms with a shared contract without necessarily dispatching over different element types.

---

## Additional patterns and Python idioms

Not every reusable design technique belongs to the Gang of Four catalog. The examples in this section cover a creational technique, an architectural pattern, a behavioral pattern, a structural technique, and a language idiom. They are valuable in their own right and often complement the classic patterns.

### Simple Factory

**Source:** [`src/factory.py`](src/factory.py) · **Run:** `python -m src.factory`

**Intent and purpose:** Centralize object creation and selection behind a single callable or class method so clients do not need to know the details of construction.

**Problem it solves:** When multiple clients construct objects according to the same configuration or selection rules, those rules can become duplicated. A factory provides one location for defaults, validation, construction, and selection, leaving clients to request the product they need.

**How it works:** A factory accepts information describing the requested product, chooses how to construct it, and returns the result. Selection can be based on a conditional, dictionary, registry, or other configuration. A simple factory is a common creational technique, but it is not a separate pattern in the GoF catalog.

**In this repository:** `PizzaFactory.create_pizza(pizza_type)` looks up a price in the `_menu` dictionary and returns a frozen `Pizza` dataclass with a name and a `Decimal` price. Asking for `Hawaiian` creates a pizza priced at `11.50`; an unknown pizza type raises a `ValueError`. All menu entries use the same `Pizza` class, so the factory selects configuration rather than distinct product subclasses. `Decimal` is useful here because it represents decimal monetary amounts without the usual binary floating-point representation error.

**Common use cases:** Building configured API clients, constructing objects from application settings, selecting parsers for input formats, creating domain objects with standard defaults, and mapping identifiers to implementations.

**Benefits and shortcomings:** Centralizes construction and validates requests consistently. As the set of construction rules grows, the factory may accumulate dependencies and become a maintenance bottleneck. A factory that only forwards arguments to a trivial constructor may add little value. A registry or injected factory callable can be preferable for independently developed extensions.

**Related patterns:** The GoF **Factory Method** defines a creation operation that subclasses can override to determine which product to instantiate. Despite its name, `create_pizza()` is not that inheritance-based pattern: it is a simple class-method factory. [Abstract Factory](#abstract-factory) creates families of related products, while [Prototype](#prototype) creates products through cloning. A factory may also manage shared objects for [Flyweight](#flyweight).

### Blackboard

**Source:** [`src/blackboard.py`](src/blackboard.py) · **Run:** `python -m src.blackboard`

**Intent and purpose:** Coordinate multiple independent knowledge sources that incrementally solve a problem through a shared workspace, known as a blackboard. It is generally considered an architectural pattern rather than a GoF behavioral pattern.

**Problem it solves:** Some problems cannot be solved effectively by one fixed algorithm or a predetermined sequence of stages. Different specialists may have partial information, and one specialist's progress may create opportunities for another. Directly connecting every specialist to every other one makes the system difficult to extend.

**How it works:** A blackboard stores the current problem state and intermediate results. Knowledge sources inspect the state and contribute when they are applicable. A controller determines which sources may act and when the problem is sufficiently solved. The specialists collaborate indirectly through the shared state.

**In this repository:** `Blackboard` tracks problems, suggestions, progress, contributions, and experts. `Student`, `Scientist`, and `Professor` implement the `Expert` protocol. Each contributes according to its own eligibility rule and random values. For example, the professor is eager only when the number of problems exceeds 100. `Controller.run()` repeatedly visits experts, stops when it observes 100% progress, and raises an error if it exhausts the round limit. The demo uses `random.Random(42)` for reproducibility. This is a simplified simulation of collaborative problem solving, not a general AI solver.

**Common use cases:** Expert systems, sensor fusion, speech recognition, collaborative planning, and problems requiring several independent analysis or inference techniques.

**Benefits and shortcomings:** Knowledge sources can be added or changed without directly coupling them to each other. The design can support incremental solutions when the best sequence of steps is not known in advance. However, shared state can become a bottleneck, scheduling policies can be difficult to design, and conflicting contributions or failure to converge require explicit handling. The example is sequential; concurrent implementations would need synchronization and conflict resolution.

**Related patterns:** [Observer](#observer) may notify knowledge sources when the blackboard changes; [Chain of Responsibility](#chain-of-responsibility) processes a defined sequence, whereas Blackboard can revisit specialists based on evolving state. The GoF Mediator pattern also centralizes collaboration but does not inherently require shared incremental problem-solving state.

### Null Object

**Source:** [`src/null.py`](src/null.py) · **Run:** `python -m src.null`

**Intent and purpose:** Represent the absence of a collaborator with an object that provides safe, neutral behavior rather than requiring repeated checks for `None`.

**Problem it solves:** Optional dependencies can lead to repeated conditionals before each operation. For example, if logging is optional, every call site might need to check whether a logger exists. A no-op collaborator can simplify the calling code when doing nothing is an explicitly valid behavior.

**How it works:** A null object implements the expected interface with suitable neutral operations. Clients use it just like a regular collaborator. A well-designed null object is specific about what absence means: a no-op logger, for example, may accept logging calls without producing output.

**In this repository:** `Null` implements a generic, chainable null object. Unknown attributes and calls return the same object, assignments and deletions are ignored, `bool(NULL)` is `False`, and `repr(NULL)` is `Null()`. The shared instance `NULL` allows expressions such as `NULL.missing.method("ignored")` without performing meaningful work. This is broader and more permissive than a typed, domain-specific Null Object.

**Common use cases:** Optional logging or analytics collaborators, no-op callbacks, empty collections implementing a shared interface, optional notification services, and neutral implementations in test environments.

**Benefits and shortcomings:** Reduces repetitive checks and makes optional collaborators easier to substitute. A generic null object can silently hide misspelled attributes, incorrect calls, missing required data, and programming errors. Special methods are not all forwarded by `__getattr__`; the example is not universally interchangeable with arbitrary objects. Use a typed no-op implementation when a known interface exists, and use explicit `None` checks or errors when absence must be distinguished from success.

**Related patterns:** [Singleton](#singleton) can provide one stateless null instance; [Strategy](#strategy) can use a no-op policy as a valid strategy; [Proxy](#proxy) intercepts operations but usually represents or controls access to an underlying object rather than representing its absence.

### Wrapper

**Source:** [`src/wrapper.py`](src/wrapper.py) · **Run:** `python -m src.wrapper`

**Intent and purpose:** Hold another object and mediate or modify interactions with it without changing its implementation. Wrapper is a broad structural technique, not a distinct GoF pattern with one fixed intent.

**Problem it solves:** Clients may need a restricted, translated, instrumented, or otherwise modified view of an existing object. Editing the original class can be undesirable, especially when it belongs to a third-party library or other clients depend on its unmodified behavior.

**How it works:** A wrapper holds a reference to the underlying object and forwards selected operations. It may explicitly implement the public interface or dynamically delegate missing attributes. Its specific purpose determines whether it acts as an Adapter, Decorator, Proxy, or some other abstraction.

**In this repository:** `RestrictingWrapper` stores a wrapped object and a frozen set of blocked attribute names. Its `__getattr__()` raises `AttributeError` for blocked names and delegates other missing attributes via `getattr(self._wrapped, name)`. The demonstration wraps a `SimpleNamespace` with `public` and `secret` fields, blocks `secret`, and prints the public value. The mechanism only intercepts missing-attribute lookup; it does not transparently forward all Python operations or writes.

**Common use cases:** Restricting a public API, adding instrumentation around libraries, providing a compatibility layer, implementing read-only views, or adapting an object for a particular client.

**Benefits and shortcomings:** Keeps the original object unchanged and gives clients a controlled view. Dynamic forwarding can obscure available methods, weaken static type checking, and behave differently for special methods such as `__len__` or `__iter__`. The example is not a security boundary: clients can access `_wrapped`, and blocked names are not protected against all forms of attribute access. Use explicit interfaces and real authorization mechanisms when access restrictions are security-critical.

**Related patterns:** [Adapter](#adapter) wraps to translate an interface; [Decorator](#decorator) wraps to add responsibilities; [Proxy](#proxy) wraps to control access; [Facade](#facade) simplifies interactions with a subsystem that may contain several objects. Their distinguishing characteristic is intent, not merely whether they hold another object.

### Closure

**Source:** [`src/closure.py`](src/closure.py) · **Run:** `python -m src.closure`

**Intent and purpose:** Create a function that retains access to variables from its enclosing lexical scope, even after the enclosing function has returned. A closure is a language feature and programming idiom rather than a GoF design pattern.

**Problem it solves:** Some behavior needs to retain configuration or state between calls but does not require a full class. Passing that configuration repeatedly can clutter the caller's interface. A closure packages the behavior together with the surrounding variables it needs.

**How it works:** An outer function defines and returns an inner function. If the inner function references variables from the outer scope, those bindings remain available when the inner function is invoked later. The captured variables are bindings, not automatically immutable snapshots; mutable objects and late binding can affect behavior.

**In this repository:** `derivative(function, step=1e-5)` validates the step and returns `estimate(x)`, which retains access to both `function` and `step`. The returned callable approximates a derivative using the central difference formula:

```text
f'(x) ≈ (f(x + h) - f(x - h)) / (2h)
```

For `quadratic(x) = 3x² + x`, the value at `1.0` is 4, its first derivative is approximately 7, and its second derivative is approximately 6. The demo composes closures by passing one derivative function back into `derivative()` to estimate the second derivative. The closure mechanism and the numerical approximation are separate concepts; numerical error depends on the function and step size.

**Common use cases:** Configured callbacks, function factories, decorators, dependency binding, lightweight strategies, and local state that does not need a public object interface.

**Benefits and shortcomings:** Expresses small stateful or configured behaviors with minimal boilerplate. Captured state can be less visible than explicit object attributes, and closures can keep captured objects alive. Late binding in loops may produce surprising results, and rebinding an enclosing variable requires `nonlocal`. Complex behavior with many operations or a public lifecycle may be clearer as a class.

**Related patterns:** [Strategy](#strategy) can use closures as configured algorithms; [Decorator](#decorator) commonly uses a closure to retain the wrapped callable; [Simple Factory](#simple-factory) can be implemented with a function that produces other functions. Closures are a mechanism for implementing these designs, not a replacement for their distinct intents.

---

## Choosing the right pattern

Start with the problem rather than the pattern name. The following table is a quick reference for recognizing the design pressures that suggest each pattern.

| If your problem is… | Consider… |
| --- | --- |
| Creating a compatible family of products | [Abstract Factory](#abstract-factory) |
| Copying a configured object | [Prototype](#prototype) |
| Enforcing one shared object identity within a scope | [Singleton](#singleton) |
| Making incompatible interfaces work together | [Adapter](#adapter) |
| Evolving abstractions and backends independently | [Bridge](#bridge) |
| Treating leaves and nested groups uniformly | [Composite](#composite) |
| Adding behavior around an existing operation | [Decorator](#decorator) |
| Hiding a complicated subsystem behind a simpler interface | [Facade](#facade) |
| Reducing memory by sharing repeated state | [Flyweight](#flyweight) |
| Controlling access to an underlying service or object | [Proxy](#proxy) |
| Sending a request through independent handlers | [Chain of Responsibility](#chain-of-responsibility) |
| Turning an action into a storable or undoable request | [Command](#command) |
| Traversing data without exposing its representation | [Iterator](#iterator) |
| Capturing and restoring previous object state | [Memento](#memento) |
| Notifying multiple interested consumers | [Observer](#observer) |
| Changing behavior as an object's lifecycle or mode changes | [State](#state) |
| Switching between algorithms or policies | [Strategy](#strategy) |
| Keeping a workflow fixed while customizing its steps | [Template Method](#template-method) |
| Adding operations over a stable family of element types | [Visitor](#visitor) |
| Centralizing construction rules | [Simple Factory](#simple-factory) |
| Letting independent specialists collaborate via shared problem state | [Blackboard](#blackboard) |
| Representing an optional collaborator with neutral behavior | [Null Object](#null-object) |
| Mediating interactions with another object in a general way | [Wrapper](#wrapper) |
| Retaining configuration in a returned function | [Closure](#closure) |

### Patterns that are easy to confuse

Several patterns look similar in code because they rely on composition, delegation, or inheritance. Their purpose is the primary distinction.

| Patterns | Key difference |
| --- | --- |
| Adapter vs. Decorator vs. Proxy vs. Facade | Adapter makes an interface compatible; Decorator adds behavior; Proxy controls access; Facade simplifies a subsystem. |
| Strategy vs. State | Strategy selects a policy or algorithm; State models behavior and transitions associated with an object's current mode or lifecycle. |
| Strategy vs. Template Method | Strategy composes interchangeable behavior; Template Method uses inheritance to customize parts of a fixed workflow. |
| Bridge vs. Strategy | Bridge separates two independently varying dimensions; Strategy isolates alternatives for an algorithm or policy. |
| Simple Factory vs. Factory Method vs. Abstract Factory | Simple Factory centralizes creation; GoF Factory Method defers a creation decision to subclasses; Abstract Factory supplies a compatible product family. |
| Command vs. Memento | Command represents an action; Memento represents restorable state. Undo may use both. |
| Prototype vs. Memento | Prototype creates a separate object from an existing one; Memento restores a previous state to an existing object. |
| Singleton vs. Flyweight | Singleton shares one identity within its scope; Flyweight shares common intrinsic state across potentially many distinct keys and clients. |
| Composite vs. Visitor vs. Iterator | Composite models hierarchical structure; Visitor defines operations over elements; Iterator abstracts traversal. |
| Observer vs. Blackboard | Observer sends notifications to subscribers; Blackboard coordinates contributions to a shared evolving problem state. |

Patterns can be combined. A text editor, for instance, might use Command for edits, Memento for snapshots, Composite for document structure, and Observer to refresh its UI. The patterns solve different problems inside the same application.

### When not to use a pattern

Do not introduce a pattern just because a class diagram looks familiar. First identify what is difficult to maintain or likely to vary, then ask whether the proposed abstraction actually reduces that difficulty. Prefer direct, readable code for stable, simple behavior. Avoid speculative extensibility, unnecessary inheritance, and global state that makes tests interfere with each other. Refactor toward a pattern when it clarifies responsibilities or removes real duplication.

Useful design principles to keep in mind include **separation of concerns**, **high cohesion**, **loose coupling**, **composition over inheritance when appropriate**, and the **open/closed principle** (design selected extension points so new behavior need not repeatedly modify stable code). These principles are goals and trade-offs, not mandates to create an abstraction around everything.

## Suggested learning path

If you are new to patterns, you do not need to study them in category order. This progression starts with direct Python constructs and builds toward more complex coordination.

1. **Functions and delegation:** [Closure](#closure), [Strategy](#strategy), [Simple Factory](#simple-factory), [Iterator](#iterator). Learn first-class functions, callable contracts, and lazy iteration.
2. **Composing components:** [Adapter](#adapter), [Wrapper](#wrapper), [Decorator](#decorator), [Proxy](#proxy), [Facade](#facade). Compare why each kind of delegation exists.
3. **Object structure and creation:** [Composite](#composite), [Bridge](#bridge), [Abstract Factory](#abstract-factory), [Prototype](#prototype), [Flyweight](#flyweight), [Singleton](#singleton). Study interfaces, independence, identity, and state sharing.
4. **Collaboration and changing behavior:** [Null Object](#null-object), [Observer](#observer), [Chain of Responsibility](#chain-of-responsibility), [State](#state), [Template Method](#template-method). Follow who owns a responsibility and how control flows between collaborators.
5. **Larger operations and coordination:** [Command](#command), [Memento](#memento), [Visitor](#visitor), [Blackboard](#blackboard). Explore history, state restoration, operations over trees, and incremental problem solving.

## Practice exercises

These exercises are suggested extensions, not features already implemented in the project. Try to make each change without unnecessarily modifying existing clients, and add a unit test for the new behavior.

| Pattern | Exercise |
| --- | --- |
| Abstract Factory | Add a `BirdFactory` that supplies a bird and matching food. Verify that `PetShop` needs no changes. |
| Prototype | Add a nested mutable field to `Point` and test shallow versus deep copying. |
| Singleton | Compare `is` and shared state for Singleton and Borg. Then replace a global dependency with an explicitly injected one. |
| Adapter | Adapt an external-style temperature sensor that reports Fahrenheit to a Celsius-based interface. |
| Bridge | Add a third drawing backend and a second shape. Decide what operations belong in the rendering protocol. |
| Composite | Add an operation that counts leaves in a nested tree, then consider how to reject cycles. |
| Decorator | Implement a call-counting decorator and stack it with `time_this`; observe how wrapper ordering affects results. |
| Facade | Add a shutdown operation that coordinates components while keeping the client API simple. |
| Flyweight | Create many members with repeated gene codes, test object identity, and compare memory use with an uncached version. |
| Proxy | Define an explicit division policy and test positive, negative, and zero numerators with zero denominators. |
| Chain of Responsibility | Add a tire-pressure handler, then implement an alternative chain that stops when a handler accepts a request. |
| Command | Add a reversible `DeleteText` command and test undo/redo after mixing append and delete operations. |
| Iterator | Write a lazy depth-first traversal over the Composite example and test partial consumption. |
| Memento | Capture several changes and restore a nested object's state. Explore which external effects cannot be rolled back. |
| Observer | Add a listener that unregisters itself during notification, and test the resulting subscription behavior. |
| State | Introduce a third radio mode and explicitly define the allowed transitions. |
| Strategy | Add a whitespace-normalization strategy and a closure that builds configurable formatters. |
| Template Method | Implement a second game with different rules while preserving the shared `play()` algorithm. |
| Visitor | Add an evaluator visitor for existing expression nodes, then add a unary node and observe which visitors must change. |
| Simple Factory | Add another menu entry, then compare the existing factory with a registry of product-construction callables. |
| Blackboard | Introduce a new expert with an eligibility rule; use a seeded generator to test predictable collaboration and termination. |
| Null Object | Implement a typed no-op logger, and compare its error-detection behavior with the generic `NULL`. |
| Wrapper | Implement an explicit read-only interface rather than relying on dynamic attribute forwarding. |
| Closure | Create a configurable multiplier function, then explore late binding when creating closures in a loop. |

## Check the examples

Run the existing standard-library test suite from the repository root:

```shell
python -m unittest discover -s tests -v
```

The suite in [`tests/test_patterns.py`](tests/test_patterns.py) launches every standalone demonstration and includes behavioral tests for undo/redo, state restoration, object sharing, observer identity, null behavior, state transitions, prototype copying, visitor output, and invalid inputs. The tests are useful learning material: they describe observable guarantees rather than only showing printed demonstration output.

When experimenting, test both normal behavior and edge cases. For example, test whether a copied object's nested state is independent, whether changing a strategy leaves the context unchanged, whether a proxy's exceptional behavior is documented, and whether an invalid state transition is rejected. Passing the existing tests does not establish production readiness; additional tests may be necessary for new requirements.

## Further reading

- *Design Patterns: Elements of Reusable Object-Oriented Software* — Erich Gamma, Richard Helm, Ralph Johnson, and John Vlissides. The foundational GoF catalog; its original examples are not Python-specific.
- *Architecture Patterns with Python* — Harry Percival and Bob Gregory. A practical exploration of applying architectural and domain-modeling patterns in Python applications.
- [Python documentation: Data model](https://docs.python.org/3/reference/datamodel.html) — special methods, object creation, attribute access, and iteration.
- [Python documentation: Typing](https://docs.python.org/3/library/typing.html) — structural typing, protocols, and generic callable annotations.
- [Python documentation: Functional Programming HOWTO](https://docs.python.org/3/howto/functional.html) — iterators, generators, and first-class functions.
- [Python documentation: `functools`](https://docs.python.org/3/library/functools.html) — caching, wrapping, and single-dispatch functions.
- [Python documentation: `copy`](https://docs.python.org/3/library/copy.html) — shallow and deep copying semantics.
- [Python documentation: `dataclasses`](https://docs.python.org/3/library/dataclasses.html) — data classes and field configuration.

The most important lesson is to understand why a pattern exists, recognize the problem it addresses, and choose the simplest implementation that meets the needs of your program.
