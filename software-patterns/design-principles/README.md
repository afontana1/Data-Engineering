# SOLID principles

SOLID is a set of five object-oriented design principles intended to make software easier to understand, change, test, and extend. They are especially associated with class design, interface design, dependency structure, and maintainability in systems that evolve over time.

The five principles are:

* Single Responsibility Principle
* Open/Closed Principle
* Liskov Substitution Principle
* Interface Segregation Principle
* Dependency Inversion Principle

Although they are often presented as rules, they are better understood as **design pressures** that help reduce coupling and improve adaptability.

## 1. Single Responsibility Principle (SRP)

**Idea:** A module, class, or component should have one reason to change.

This is often misunderstood as “do only one thing,” but the deeper meaning is about **cohesion**. A class should group behavior that belongs to the same responsibility and should not mix unrelated concerns.

For example, suppose a `ReportService`:

* fetches data from a database,
* formats it as PDF,
* emails it to a user,
* logs audit entries.

That class has multiple reasons to change:

* database schema changes,
* PDF layout changes,
* email provider changes,
* auditing policy changes.

A better design might separate those concerns into:

* `ReportRepository`
* `ReportFormatter`
* `EmailSender`
* `AuditLogger`

This makes each class easier to test and modify independently.

### What SRP solves

SRP helps prevent “god classes” and tangled code. It improves:

* maintainability,
* testability,
* readability,
* change isolation.

### Where it is useful

SRP is useful almost everywhere, but especially in:

* enterprise back-end services,
* layered applications,
* large codebases with many developers,
* systems with frequent changes.

### Limitations

Taken too far, SRP can lead to excessive fragmentation: too many tiny classes, too many abstractions, and harder navigation. Also, deciding what counts as a “single responsibility” is partly contextual. In one system, validation and transformation may belong together; in another, they may not.

---

## 2. Open/Closed Principle (OCP)

**Idea:** Software entities should be open for extension, but closed for modification.

This means you should be able to add new behavior without repeatedly changing stable, existing code. The usual way to achieve this is through abstraction, polymorphism, composition, or plug-in style architecture.

A classic bad example is a large `switch` statement:

```java
double calculate(Shape shape) {
    switch(shape.type) {
        case CIRCLE: ...
        case RECTANGLE: ...
        case TRIANGLE: ...
    }
}
```

Every time a new shape is introduced, this method must be modified.

A design more aligned with OCP would let each shape implement its own behavior:

```java
interface Shape {
    double area();
}
```

Then new shapes can be introduced by adding new implementations, not editing the existing calculator logic.

### What OCP solves

OCP reduces the ripple effect of changes. It is especially valuable when:

* a system supports many variants,
* features are added over time,
* stable core logic should not be repeatedly touched.

### Where it is useful

OCP is common in:

* frameworks,
* plugin systems,
* business rule engines,
* UI component libraries,
* payment, notification, or storage provider integrations.

### Limitations

OCP is not free. It often requires abstractions in advance, and premature abstraction can overcomplicate simple systems. If a variation point is unlikely to change, building elaborate extension mechanisms may be worse than just editing the code later.

---

## 3. Liskov Substitution Principle (LSP)

**Idea:** Subtypes must be substitutable for their base types without breaking correctness.

If code works with a base type, it should also work correctly with any of its derived types. This is more than matching method signatures. The subtype must preserve expected behavior.

A common example is `Rectangle` and `Square`. If `Square` inherits from `Rectangle`, but changing width also changes height, code expecting an independently resizable rectangle may break. That means `Square` is not a valid behavioral substitute in that design.

LSP concerns:

* contracts,
* invariants,
* preconditions and postconditions,
* semantic expectations.

A subtype should not:

* require stronger preconditions,
* produce weaker guarantees,
* violate assumptions users of the base type rely on.

### What LSP solves

LSP prevents inheritance hierarchies that compile but behave incorrectly. It helps avoid fragile subtype relationships and encourages using inheritance only when the subtype is truly a behavioral specialization.

### Where it is useful

LSP matters most in:

* object-oriented systems with inheritance,
* frameworks and APIs,
* domain models with taxonomies,
* libraries consumed by other teams.

### Limitations

LSP is subtle. Violations are often semantic rather than syntactic, so they are not always obvious from the code. Also, in modern software, composition is often preferred over inheritance, which reduces how often LSP is directly encountered.

---

## 4. Interface Segregation Principle (ISP)

**Idea:** Clients should not be forced to depend on interfaces they do not use.

Instead of one large interface that tries to serve many consumers, prefer smaller, focused interfaces tailored to actual needs.

A problematic interface:

```java
interface Worker {
    void work();
    void eat();
    void sleep();
}
```

This makes sense for humans, but maybe not for a robot. A robot client is now forced into irrelevant methods.

A better design might separate capabilities:

```java
interface Workable { void work(); }
interface Eatable { void eat(); }
interface Sleepable { void sleep(); }
```

Now clients depend only on the behavior they actually need.

### What ISP solves

ISP reduces unnecessary coupling and avoids “fat interfaces.” It makes systems easier to evolve because changing one role or capability does not affect unrelated consumers.

### Where it is useful

ISP is especially helpful in:

* service APIs,
* SDKs,
* UI contracts,
* ports/adapters architectures,
* systems with many consumers having different needs.

### Limitations

Too much segregation can produce interface sprawl. If every tiny method gets its own interface, the design becomes hard to understand. Also, some interfaces are naturally broader and still coherent.

---

## 5. Dependency Inversion Principle (DIP)

**Idea:** High-level modules should not depend on low-level modules. Both should depend on abstractions. Abstractions should not depend on details; details should depend on abstractions.

Without DIP, business logic often directly depends on concrete infrastructure such as databases, file systems, email providers, or web frameworks. That makes the core logic harder to test and harder to change.

For example, instead of:

```java
class OrderService {
    private MySqlOrderRepository repo = new MySqlOrderRepository();
}
```

prefer:

```java
class OrderService {
    private OrderRepository repo;
    OrderService(OrderRepository repo) { this.repo = repo; }
}
```

Now `OrderService` depends on the abstraction `OrderRepository`, not the concrete MySQL implementation.

DIP is closely related to:

* dependency injection,
* inversion of control,
* hexagonal architecture,
* ports and adapters.

### What DIP solves

DIP makes systems more modular and testable. It allows infrastructure details to vary independently from business logic.

### Where it is useful

DIP is very common in:

* enterprise applications,
* clean architecture,
* domain-driven design implementations,
* systems needing unit tests,
* applications that may switch infrastructure providers.

### Limitations

DIP can be overused. Adding abstractions around stable, simple code can create ceremony without real benefit. Not every dependency needs an interface. Sometimes concrete dependencies are perfectly acceptable.

---

# Purpose of SOLID as a whole

SOLID’s overall purpose is to improve **maintainability under change**. It encourages designs that are:

* cohesive,
* loosely coupled,
* extensible,
* testable,
* understandable.

It is most useful in systems where complexity grows over time and multiple developers need to evolve the code safely.

## Typical domains where SOLID appears

You often see SOLID in:

* enterprise applications,
* back-end services,
* desktop applications,
* object-oriented frameworks,
* layered architectures,
* clean architecture codebases.

It is also relevant outside classic OOP, but it is most naturally expressed in OOP languages such as Java, C#, C++, Kotlin, and TypeScript.

## Main limitations of SOLID

SOLID does not automatically guarantee good architecture. A codebase can follow SOLID locally and still have a poor overall system design.

Other limitations:

* can encourage overengineering,
* may produce too many abstractions,
* is less directly applicable in highly functional or data-oriented styles,
* principles can conflict in practice,
* requires judgment rather than mechanical application.

---

# GRASP

GRASP stands for **General Responsibility Assignment Software Patterns**. It is a set of principles used to decide **where responsibilities should go** in object-oriented design. While SOLID is often discussed in terms of class quality and extensibility, GRASP focuses more directly on **assigning behavior to the right objects**.

The classic GRASP principles are:

* Information Expert
* Creator
* Controller
* Low Coupling
* High Cohesion
* Polymorphism
* Pure Fabrication
* Indirection
* Protected Variations

GRASP is especially useful during early design, when you are asking:
**“Which object should do this?”**

---

## 1. Information Expert

**Idea:** Assign responsibility to the class that has the information needed to fulfill it.

If an `Order` knows its line items, and each line item knows quantity and price, then the responsibility for computing order total naturally belongs to `Order`, not a random utility class.

This principle promotes behavior living near the data it depends on.

### What it solves

It prevents behavior from being scattered into arbitrary services or controllers. It supports encapsulation and tends to increase cohesion.

### Limitation

Sometimes the “expert” object would become too complex or too tightly coupled. In those cases, another principle may outweigh it.

---

## 2. Creator

**Idea:** Assign responsibility for creating an object to a class that closely uses, contains, records, or has the initializing data for it.

For example, if an `Order` contains many `OrderLine` objects, then `Order` is a reasonable creator of `OrderLine`.

### What it solves

It creates natural object relationships and avoids random construction logic being spread around.

### Limitation

In modern systems, factories, dependency injection containers, and ORMs may centralize creation differently, so this principle is sometimes adapted rather than applied literally.

---

## 3. Controller

**Idea:** Assign responsibility for handling a system event to a non-UI object representing the overall system, a use case, or a domain-relevant controller.

If a user clicks “Place Order,” the UI should not perform all business logic directly. Instead, a controller such as `OrderController` or `PlaceOrderHandler` coordinates the work.

This controller receives the request and delegates to domain objects.

### What it solves

It separates UI concerns from application logic and improves layering.

### Limitation

Controllers can become bloated if they accumulate too much business logic instead of coordinating it.

---

## 4. Low Coupling

**Idea:** Assign responsibilities so that dependency between classes remains low.

If class A knows too much about class B, C, D, and E, changes in one area may cascade into others. Low coupling aims to minimize those connections.

### What it solves

Low coupling improves maintainability, reusability, and change isolation.

### Limitation

Pursuing low coupling too aggressively can introduce unnecessary abstraction or indirection.

---

## 5. High Cohesion

**Idea:** Keep related responsibilities together and avoid overloading a class with unrelated work.

A cohesive object has a focused purpose and collaborates cleanly with others.

### What it solves

High cohesion improves understandability and maintainability.

### Limitation

Cohesion is contextual and not always easy to measure. Over-refinement can produce too many small classes.

---

## 6. Polymorphism

**Idea:** When behavior varies by type, assign responsibility using polymorphic operations rather than explicit conditionals.

Instead of asking type questions everywhere, let each type implement its own behavior.

### What it solves

It reduces condition-heavy logic and supports extensibility.

### Limitation

Not every variation deserves a type hierarchy. Sometimes simple branching is clearer.

---

## 7. Pure Fabrication

**Idea:** When no natural domain object is a good fit for a responsibility, create an artificial class to hold it.

For example, persistence logic often does not belong inside a domain entity. A repository or data mapper may be introduced as a fabricated object to keep coupling low and cohesion high.

### What it solves

It avoids forcing awkward responsibilities into domain classes.

### Limitation

Overuse can lead to anemic domain models or too many technical service classes detached from the core domain.

---

## 8. Indirection

**Idea:** Introduce an intermediate object to reduce direct coupling between other components.

A mediator, service layer, message bus, or adapter may serve as indirection.

### What it solves

Indirection supports decoupling and flexibility.

### Limitation

Too much indirection makes systems harder to follow and debug.

---

## 9. Protected Variations

**Idea:** Identify points of likely variation and encapsulate them behind stable interfaces.

This is close in spirit to OCP. If payment providers may change, define a stable payment abstraction so the rest of the system is insulated from provider-specific details.

### What it solves

It localizes the impact of changes and protects stable parts of the system from unstable dependencies.

### Limitation

It depends on correctly predicting where variation will occur. Predicting wrong creates unnecessary abstraction.

---

# Purpose of GRASP as a whole

GRASP is about **responsibility assignment**. It gives guidance for placing behavior in a design so that the result has:

* sensible object roles,
* lower coupling,
* higher cohesion,
* better encapsulation,
* better adaptability.

GRASP is especially valuable during:

* object modeling,
* domain design,
* use case realization,
* early architectural decomposition.

## Typical domains where GRASP appears

GRASP is often found in:

* object-oriented analysis and design,
* domain-driven systems,
* enterprise systems,
* educational software engineering contexts,
* UML/use-case driven design.

It is not usually mentioned as often in day-to-day industry conversation as SOLID, but many of its ideas are used implicitly in well-designed OO systems.

## Main limitations of GRASP

GRASP is more heuristic than prescriptive. It helps you think, but it does not give exact formulas. Also:

* principles can compete with each other,
* it is rooted in OO thinking,
* some principles overlap with broader design ideas,
* it does not directly address all architectural concerns like deployment, distributed systems, or performance engineering.

---

# Compare and contrast: SOLID vs GRASP

SOLID and GRASP are related, but they are not the same thing.

## Core difference

**SOLID** is primarily about the **quality of class and dependency design**, especially for maintainability and extensibility.

**GRASP** is primarily about **assigning responsibilities to the right objects** during design.

A useful way to think about it is:

* GRASP asks: **Who should do this?**
* SOLID asks: **How should this class/module/dependency be structured so it remains healthy over time?**

GRASP is often more helpful earlier, when shaping interactions and object roles. SOLID is often more helpful when refining implementation and keeping the design resilient.

---

## Overlap between them

There is a lot of conceptual overlap.

* GRASP **High Cohesion** aligns strongly with SOLID’s **Single Responsibility Principle**.
* GRASP **Low Coupling** relates closely to SOLID’s **Dependency Inversion Principle** and also supports ISP and OCP indirectly.
* GRASP **Polymorphism** aligns with SOLID’s **Open/Closed Principle**.
* GRASP **Protected Variations** is philosophically very close to OCP and DIP.
* GRASP **Pure Fabrication** often appears in systems applying DIP and layered architecture.

So they are not competing frameworks. They complement each other.

---

## Differences in focus

### SOLID focus

SOLID emphasizes:

* maintainability,
* extensibility,
* substitutability,
* dependency management,
* interface quality.

It is particularly strong for implementation-level design in evolving codebases.

### GRASP focus

GRASP emphasizes:

* responsibility assignment,
* role distribution,
* object collaboration,
* balancing cohesion and coupling,
* domain object behavior placement.

It is particularly strong in early object-oriented design and domain modeling.

---

# Types of applications where each is common

## Where SOLID is especially common

SOLID tends to be highly visible in:

* enterprise web applications,
* service-oriented back ends,
* framework-heavy OO projects,
* plugin-based systems,
* applications with long lifespans and many developers,
* codebases requiring frequent testing and refactoring.

Examples:

* an e-commerce backend,
* a banking service platform,
* a notification system with email/SMS/push providers,
* a workflow engine,
* a business rules platform.

In these systems, changeability matters a lot, and SOLID helps reduce friction.

## Where GRASP is especially common

GRASP is often most natural in:

* domain-rich applications,
* object-oriented analysis/design,
* systems modeled from use cases,
* educational design exercises,
* applications where object responsibility placement matters.

Examples:

* order processing systems,
* inventory systems,
* booking systems,
* point-of-sale systems,
* hospital management systems.

GRASP helps determine which objects should own which behaviors, especially in domain-centric designs.

---

# What software problems they solve

## Problems SOLID addresses

SOLID is strong against:

* rigid code,
* fragile code,
* hard-to-test code,
* large monolithic classes,
* dependency tangles,
* unsafe inheritance,
* hard-to-extend behavior.

In practical terms, SOLID helps when developers keep saying:

* “Changing this breaks unrelated things.”
* “This class does too much.”
* “We cannot test this without the whole database.”
* “Adding a new provider means editing code everywhere.”

## Problems GRASP addresses

GRASP is strong against:

* misplaced responsibilities,
* procedural code disguised as OO,
* weak object models,
* high coupling,
* low cohesion,
* bloated UI or controller logic,
* domain logic living in the wrong layer.

In practical terms, GRASP helps when developers keep saying:

* “Why is the UI calculating business rules?”
* “Why does this service know everything?”
* “Which object should own this behavior?”
* “Why is logic spread across unrelated classes?”

---

# Purpose and limitations side by side

## Purpose of SOLID

To make code easier to change, extend, and test by improving class design and dependency structure.

## Purpose of GRASP

To assign responsibilities in a way that leads to coherent, loosely coupled, object-oriented designs.

## Limitations of SOLID

* can encourage over-abstraction,
* can be misapplied mechanically,
* less natural outside OO-heavy designs,
* does not by itself define a whole architecture.

## Limitations of GRASP

* high-level and heuristic,
* can feel abstract,
* less discussed in modern practice by name,
* does not prescribe concrete implementation patterns.

---

# Which should be used?

In practice, strong OO design often uses both.

A good workflow is:

1. Use **GRASP** to decide which objects should own which responsibilities.
2. Use **SOLID** to refine those classes and relationships so they remain maintainable as the system evolves.

For example:

* GRASP may suggest that `Order` should calculate its total because it is the information expert.
* SOLID may then suggest keeping payment integration outside `Order`, behind abstractions, so the model remains cohesive and decoupled.

That combination is often more useful than treating them as alternatives.

---

# Final synthesis

SOLID and GRASP both aim to improve software design, but at different angles.

* **GRASP** is about assigning responsibility well.
* **SOLID** is about keeping the resulting design adaptable and healthy.

GRASP helps you form a good object model. SOLID helps keep implementation from degrading as requirements grow.

Together, they are most effective in medium-to-large object-oriented systems where maintainability, extensibility, and clarity matter. Neither is a substitute for engineering judgment, domain understanding, performance awareness, or architectural thinking. Used well, they guide better design. Used dogmatically, they can produce excessive abstraction and needless complexity.