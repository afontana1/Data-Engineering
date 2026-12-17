# 06 — Data pipeline orchestration

[Course index](../README.md) · [Previous: CDC](../05-CDC-Pipeline/README.md) · [Next: Modeling](../07-Data-Modeling/README.md)

Orchestration is the coordination layer that turns individually useful programs into a dependable workflow. Scheduling answers when work should begin. Orchestration additionally knows what should run, which inputs are ready, whether a prerequisite succeeded, which tasks are safe to retry, what resources may be used, and how to recover when progress is interrupted. It is not the system that performs all large-scale data processing itself.

## 1. A workflow has a logical identity

Consider a daily finance workflow: orders, refunds and currency rates arrive on separate schedules. Their extraction jobs can run concurrently, but revenue calculation should wait until the correct day's inputs are complete. If the refunds job is late, the workflow should not publish an apparently complete report based on yesterday's refunds.

A workflow run should therefore be identified by a logical interval or dataset version rather than its actual execution clock. A run for March 4 may execute March 5, be retried March 6, and be backfilled next month. Tasks carry the same interval into extract queries, output partitions and audit records. This supports operational debugging and prevents “yesterday” from shifting during retries.

```mermaid
flowchart TD
    A["Schedule or dataset-ready event"] --> R["Run: business date D"]
    R --> O["Ingest orders for D"]
    R --> P["Ingest refunds for D"]
    R --> X["Ingest exchange rates for D"]
    O --> V["Validate completeness and contracts"]
    P --> V
    X --> V
    V --> T["Build dimensions and facts"]
    T --> Q["Reconcile financial totals"]
    Q --> G{"Quality gate"}
    G -->|Pass| C["Publish compatible dataset versions"]
    G -->|Fail| F["Hold output and alert owner"]
    C --> N["Notify dependent workflows"]
```

## 2. DAGs, state machines and dependencies

A directed acyclic graph (DAG) describes tasks and directed dependencies without cycles. A task becomes eligible after its dependency rules are satisfied. Independent branches can run concurrently, while serial dependencies capture real data prerequisites. A DAG cannot contain a cycle in the same run; iterative processing can be modeled inside a task, across separate runs, or with a state-machine system that explicitly supports loops.

A workflow system tracks task state (queued, running, success, failed, skipped and other engine-specific states), attempts, and dependencies durably. The scheduler evaluates work eligibility; workers/executors carry out tasks or submit work to external compute. A task operator defines which action to perform; a sensor or equivalent waits for a condition. A control-plane database stores state and run metadata. If the scheduler process restarts, it should recover that state rather than treating every task as new.

Avoid unnecessary dependencies: order and refund extraction may run independently, but quality gates require a coherent set of versions. Avoid creating one massive task for all jobs because it hides individual retry and duration behavior. Also avoid generating a separate orchestration task for every individual row or tiny file; task scheduling overhead can dominate compute. Dynamic mapping works best for bounded, reasonably sized partitions or jobs.

## 3. Choosing a trigger and understanding readiness

A time-based schedule is appropriate when deadlines and source arrivals are predictable. Event-based triggering responds to a ready file, a published dataset version or a message. In both cases, inputs must be validated by content or a completeness contract. A producer creating an object is not proof of a complete multi-file delivery.

For a file feed with ten expected files, use a final manifest whose checksum and names can be verified; deduplicate repeated event notifications. For table dependencies, pass the upstream committed snapshot/version and expected logical date. For API feeds, validate successful pagination and source cursor. Waiting tasks should have deadlines and release worker resources where supported rather than blocking indefinitely.

Schedules with overlapping runs can race on shared output. Set per-workflow and per-task concurrency, define how intervals interact, and use data-plane commit controls. A scheduler's max-active-run setting does not protect against a separate backfill tool writing the same table.

## 4. Airflow mental model

Apache Airflow is commonly used as a Python-defined DAG orchestrator. DAG definitions express tasks and dependencies; a scheduler creates eligible runs and task instances; an executor controls how those instances run; workers execute operators or submit jobs to Spark/SQL services. The metadata database stores orchestration records, while logs and metrics support diagnosis. The web interface is an operational view, not the system of record for data itself.

Airflow is useful for recurring batch/data jobs, backfills and dependency-heavy workflows. It should not be treated as a per-event streaming engine or used to transfer large datasets through task metadata. Store large inputs and outputs externally and pass small references such as object paths, manifest IDs, snapshot versions or counts.

```python
# Conceptual Airflow-style pseudocode; adapt to the installed version.
@dag(schedule="0 2 * * *", catchup=False)
def daily_sales():
    orders = extract_orders(logical_interval())
    refunds = extract_refunds(logical_interval())
    prepared = build_staged_fact(orders.manifest, refunds.manifest)
    checked = reconcile(prepared.snapshot)
    publish_if_valid(checked)
```

The actual DAG should define schedules, timezone, start date, retries, timeouts, ownership and dependencies explicitly using the chosen Airflow release's API. The key idea is that task outputs are references and that publishing depends on successful validation. Code should be deterministic for a logical run; avoid expensive remote calls at DAG parse time.

## 5. Managed state machines and cloud workflows

AWS Step Functions is a managed state-machine approach. It is useful for coordinating service calls, branches, waiting, parallel execution and error handling with managed integrations. Glue Workflows can coordinate Glue-centric jobs and crawlers; a broader cross-service data platform may need a more general orchestrator. Managed Airflow can reduce infrastructure operation but still requires DAG design, worker sizing, dependency and secrets management.

Azure Data Factory offers pipeline/activity coordination and managed data movement, and Azure workloads may use Databricks workflows or other schedulers. The correct evaluation is the workflow complexity, long-running tasks, retries, visibility, backfill capability, integration, operational ownership and cost. A simple event-triggered file conversion may not require a heavyweight DAG platform. Choose a cloud state machine for service-centered flows; choose a DAG orchestrator when the recurring dataset dependency graph and backfill experience are central.

## 6. Retries, task boundaries and safe failure

A retry happens because an attempt failed or its outcome is uncertain. It cannot reverse side effects simply by changing task state. If a warehouse load committed but the worker timed out, rerunning a non-idempotent task can duplicate rows. Design every side-effecting task around a logical batch ID, transactional commit, deterministic partition replacement or equivalent sink contract (see [Batch ETL](../03-Batch-ETL-Pipeline/README.md)).

Use retry policies for transient faults with bounded exponential backoff and jitter. Set timeouts and monitoring for jobs whose remote status could remain running after an orchestrator timeout; check external job IDs before submitting duplicates. A schema contract break should fail quickly and notify the responsible team instead of generating repeated expensive runs.

Recovery paths vary. Retry an isolated task when its inputs are immutable and valid. Re-run downstream tasks when upstream output was corrected. Restart the entire logical interval when dependency assumptions changed. Avoid “mark success” unless an operator has verified actual data publication. Document manual interventions with audit evidence and version references.

## 7. Backfill, concurrency and dependency evolution

A backfill is a planned set of historical runs. Running 365 days simultaneously may saturate warehouse connections, source databases, cloud quotas or object-store request rates. Use a separate backfill pool and enforce concurrency, prioritizing recent freshness-critical runs. Build each interval in isolation and publish safely; if intervals share cumulative state or SCD history, process them in dependency order or rebuild from a suitable checkpoint.

Workflow dependencies can change as data products evolve. A producer may switch from daily to hourly publication while consumers still require closed days. Use a versioned contract that describes readiness/finality, not an accidental schedule alignment. For migration, run old and new workflows against controlled outputs, compare them, then switch consumers. Pin code and configuration versions for reproducibility.

## 8. Operations and measurable planning

Suppose a daily workflow must publish by 07:00. If extraction starts 02:00 and independent order/refund jobs take 45 and 80 minutes, their parallel branch contributes 80 minutes to the critical path. Combined validation and transformation take 70 minutes, reconciliation 25, and publication 15. Ideal completion is 05:10 (190 minutes), leaving 110 minutes of margin. Measure queue delays, retries, and tail runtimes; the average is insufficient for an SLA.

The critical path is the longest dependency sequence in execution time, not the sum of all parallel tasks. Optimize an upstream branch only if it constrains that path or reduces resource consumption. A heavily loaded worker pool can change the critical path by queuing work.

Track run interval, external job ID, attempt, state, execution/queue duration, input counts, output version, and the business deadline. Alert when the workflow is unlikely to meet the deadline, not only after a terminal failure. Define who owns an on-call alert and what recovery actions are safe. Orchestration notifications should point to run logs, lineage, and remediation procedures.

## 9. Practice and interview reasoning

**Scheduling vs orchestration?** A cron trigger can start a script, but a data orchestrator can manage dependencies, run state, retries and historical intervals. For simple independent tasks cron may suffice; complexity must justify a richer control plane.

**What if a worker dies?** Detect lost heartbeat or timeout, query external job status, recover orchestration state, and retry the logical work only with safe side effects. Give the post-commit/pre-acknowledgment scenario.

**Exercise.** Implement a workflow for orders, refunds and rates with parallel branch loading, one quality gate and a publish task. Delay rates, simulate one worker crash after a successful staging write, and schedule a 30-day backfill. Draw the critical path, define concurrency pools, and prove consumers never receive a release that failed reconciliation.
