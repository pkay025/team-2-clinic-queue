# ADR-001: Build a modular monolith, not microservices

| | |
| --- | --- |
| **Deciders** | Group 2 |
| **Milestone** | M2 |

## Context

The SRS identifies five bounded contexts: Appointments, Queue, Notifications, Identity and Access, and Reporting. A bounded context is a modelling boundary, not a deployment boundary, so the contexts do not by themselves tell us how many deployable units to build.

Three facts constrain the choice:

- **The team is seven part-time student developers over a twelve-week semester** (constraint C-05). Four of those weeks are already gone.
- **NFR-01 requires 99.5% availability during clinic hours.** Every network hop between deployables is a new failure mode, and distributed failures are harder to diagnose than in-process ones.
- **The queue is transactional.** Checking a patient in must atomically create a queue entry and enqueue a notification. Across service boundaries that needs a saga or two-phase commit; inside one database it is one transaction.

Against that, microservices would let contexts scale and deploy independently, and would make the context boundaries physically enforced rather than a matter of discipline.

## Decision

We will build **one deployable application** whose internal modules correspond one-to-one with the five bounded contexts, plus **one background worker process** for notification dispatch.

Module boundaries are enforced by convention and code review rather than by the network:

- Each module owns its own tables. No module reads another module's tables directly.
- Modules communicate through published interfaces within the process.
- The Reporting module has read-only access to Appointments and Queue data.

The worker is separate because it must keep running and retrying while request handling continues, which is a different lifecycle rather than a different domain.

## Consequences

**Positive**

- Check-in and notification enqueueing are one database transaction, which is what makes NFR-06 straightforward.
- One container to build, deploy and monitor in M4 and M5, which fits the remaining time.
- Fewer network hops on the request path, so the availability calculation in the architecture document has three terms rather than eight.
- Local development needs one process and one database.

**Negative**

- Module boundaries are a discipline, not a wall. A developer in a hurry can reach into another module's tables and nothing stops them at build time.
- The whole application deploys together, so a change to Reporting redeploys Queue.
- Contexts cannot be scaled independently.

**Mitigations**

- A code review checklist item: does this change read or write a table owned by another module?
- The M3 code-quality milestone adds a linter rule or package-dependency check where the chosen stack supports one.
- Keeping the boundaries clean preserves the option of extracting a service later. Notifications is the natural first candidate, since it already communicates through the outbox rather than direct calls.

## Alternatives considered

| Alternative | Why rejected |
| --- | --- |
| **Microservices, one per bounded context** | Five deployables, five pipelines and cross-service transactions for a seven-person team with eight weeks left. The coordination cost would come out of the time needed to make the system actually work. |
| **Single-tier application with no module boundaries** | Faster to start, but the five contexts are a genuine part of the design and the SRS context map already names them. Losing them would make the M3 technical-debt register the main deliverable by Week 7. |
| **Serverless functions** | Cold starts conflict with NFR-02's 2-second budget, and the course requires a containerised deployment (constraint C-03). |
