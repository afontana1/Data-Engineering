# Case 02 — Real-time clickstream analytics

[Case architecture diagram](README.md#02--clickstream-analytics) · [Streaming chapter](../../04-Real-Time-Streaming/README.md)

## Problem and sizing

A digital business needs live trends for page views, searches, add-to-cart actions, and conversion funnels, plus reliable daily session and marketing reports. Product managers need trends within a minute; daily attribution metrics may tolerate delayed finalization. Decide how anonymous and authenticated users are distinguished, how consent or approved collection policies affect identity, and whether “session” means inactivity-based grouping or a client-generated identifier.

Assume 20 million users, 120 million events/day, 15,000 events/sec peak, and mean event payload of 1 KB. Average rate is approximately 1,389/sec and peak is approximately 15 MB/sec payload. Seven days of raw broker retention is about 840 GB, or 2.52 TB with three replicas before compression and overhead. Ninety days of raw archive is 10.8 TB before compression/copies. Partition count and compute must be benchmarked at peak, including hot keys and downstream write throughput.

## Collection and event contract

Applications send events to a collection endpoint that verifies the intended context and attaches server ingestion time. Preserve a stable event ID across retries, user or anonymous identity as permitted, event type, client occurrence time, schema version and page/product attributes needed by the product. Do not trust client event time unquestioningly: clocks can drift, offline devices can send history, and clients can duplicate or mislabel events.

A Kafka-style durable log supports independent raw archive and processing consumers. Partition by a stable user/session key when session reconstruction benefits from per-key order, recognizing that partition log order is not necessarily event-time order. Hot anonymous or shared keys may create skew. A malformed event is routed to controlled exception handling with reason and source metadata; collection metrics show accepted and rejected volume.

## Stateful streaming and late arrivals

A stream processor, such as Spark Structured Streaming or an appropriate event-time engine, deduplicates event IDs within a defined horizon and maintains state for windows. Use five-minute tumbling windows for page views and an inactivity gap (for example 30 minutes) for sessions if the business adopts those definitions. Sliding windows can support trend alerts but increase state and computation. Session boundaries can change if a late event bridges two sessions.

A user emits page_view at 12:01, add_to_cart at 12:04, and purchase at 12:07. The page_view arrives at 12:09 after disconnection. Its occurrence belongs to the original window. With a ten-minute lateness policy, the stream may update provisional aggregates; beyond the retained state horizon, raw archive reconciliation can revise historical results. Declare whether the live dashboard accepts corrections or displays only finalized windows.

Attribution funnels require more than counting each event type: order matters, identity linking needs approved rules, repeated clicks and multiple conversions need business semantics, and event histories can be incomplete. An anonymous-to-authenticated identity change may not be safe or possible to combine automatically. Document known coverage limits.

## Serving and replay

Use a low-latency serving store for frequently refreshed counts by page/region/time. Key aggregates by window and dimension so retries upsert the appropriate result instead of appending duplicates. Retain detailed raw or canonical events for daily warehouse analysis, where batch reconciliation can include much later arrivals and correct session boundaries. Label live and finalized metrics with versions and cutoffs.

If the processor writes an aggregate then fails before checkpoint advancement, replay must not increment it twice. Use a compatible commit protocol or idempotent deterministic update. A long consumer outage can exceed broker retention; restore from the archive with a controlled replay namespace and reconcile before switching consumers.

Track input rates, event-time lag, oldest backlog age, invalid events, duplicate rate, delayed-event distribution, state size, processing throughput, and dashboard visibility lag. If peak input exceeds capacity, backlog grows. Scaling depends on partition availability, state redistribution and sink limits. A brief event burst may justify buffering instead of sizing continuously for peak if freshness targets allow catch-up.

## Trade-offs and practice

Streaming offers freshness at the cost of state and correction semantics; scheduled micro-batches may be enough for a five-minute SLO. A retained raw archive increases storage but enables late-data repair and experimentation. User-level keys improve locality of sessions but can skew distribution and require careful identity governance.

**Interview challenge:** Product asks for exactly matching live and nightly session counts at all times. Explain why an unbounded, delayed stream cannot know final session membership immediately. Offer provisional revisions or a bounded finalization delay with clear semantics.

**Build:** Generate click events with stable IDs, duplicate deliveries, offline batches and clock skew. Compute arrival-time and event-time page counts and compare. Create a late event that merges sessions. Simulate a post-write crash, replay the range, and prove the sink does not double count.

## Deep dive: funnel and cohort semantics

A product funnel might define a session as containing a view, then add-to-cart, then purchase within an agreed duration. Counting all views, carts and purchases separately is not a sequential funnel; the same user may appear across devices, events can arrive late, and a user can purchase more than once. Decide whether a conversion is per session, user or product and whether an order may be attributed to more than one campaign.

For a batch approximation to sessionization, order records by event time and stable event identity within the chosen user identity. Mark a new session whenever the gap exceeds the threshold, then cumulatively sum the markers. The following query illustrates the logic for an engine supporting interval syntax:

```sql
WITH ordered AS (
  SELECT user_id, event_id, event_ts,
         LAG(event_ts) OVER (
           PARTITION BY user_id ORDER BY event_ts, event_id
         ) AS prior_ts
  FROM unique_valid_events
), markers AS (
  SELECT *,
    CASE WHEN prior_ts IS NULL
           OR event_ts > prior_ts + INTERVAL '30' MINUTE
         THEN 1 ELSE 0 END AS starts_session
  FROM ordered
)
SELECT *,
       SUM(starts_session) OVER (
         PARTITION BY user_id ORDER BY event_ts,event_id
         ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
       ) AS session_number
FROM markers;
```

This is batch logic over a relevant complete time range. A streaming implementation needs bounded event-time state and a stable output identity. Processing a new date without a session boundary overlap could split a session spanning midnight. A late event can change group membership and session numbering, so do not treat the generated session number as a permanent global key without additional design.

For a dashboard's live page views, choose a narrower contract, such as distinct valid event IDs per minute and page. For finalized daily funnels, build a curated session fact with agreed completeness/correction policy. A user-count aggregate that sums distinct users across pages can overcount users visiting multiple pages. Expose correct denominators and do not add ratios without recomputing them.

## Deep dive: streaming state and peak recovery

At peak 15,000/sec, a ten-minute dedup horizon could cover up to 9 million incoming records in that interval. If each stored identity and associated state occupies a hypothetical 100 bytes, raw state is around 900 MB before database structures, checkpoints, replication and overhead. Actual state depends on operator keys, event delays, compression and engine implementation. Estimate and measure rather than assume a ten-minute watermark equates exactly to total retained keys.

During a five-minute spike at 15,000/sec, suppose the processor sustains 10,000/sec: backlog grows by 1.5 million events. When input drops to 3,000/sec, the same processor can drain at 7,000/sec (about 214 seconds). If the SLO is one minute, proactive peak capacity or cheaper processing is required rather than relying on eventual catch-up.

| Experiment | Inspect | Expected behavior |
|---|---|---|
| Deliver same event ID twice | Dedup state and sink keys | One contribution within the supported dedup scope |
| Arrive outside lateness horizon | Raw archive and revision policy | Live vs finalized coverage is explicit |
| Break schema version | Exception counts and contract handling | Known records continue only per policy; invalid ones traceable |
| Restart from checkpoint | Source positions and aggregates | No duplicated logical sink effect |
| Add hot user/anonymous key | Partition and task metrics | Skew is detectable; strategy retains intended semantics |

Finally consider cost and privacy: collecting every interaction forever may be unnecessary, and click paths can be identifying. Use approved collection, retention and purpose-specific dimensions; calculate event volume for retained fields and sample only if the analytics requirement permits it. A probabilistic or sampled dashboard should state that limitation.
