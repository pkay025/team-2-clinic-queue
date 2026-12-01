# ADR-004: Python with Django and PostgreSQL

| | |
| --- | --- |
| **Status** | Proposed |
| **Date** | 1 December 2026 |
| **Deciders** | Group 2 |
| **Milestone** | M2 |
| **Related** | ADR-001, ADR-003, NFR-04, NFR-05, NFR-08, NFR-09, C-03, C-05 |

## Context

ADR-001 settled the shape: one application container, one background worker, one relational database. This record settles what they are built with. Nothing can be written until it is decided, and five weeks of build time remain.

Four things constrain the choice.

**The course already teaches Python.** Assignment IV refactors `legacy_fees.py` with pytest. Assignment VI covers test design for `registration.py` using mutmut and Hypothesis. The team will be writing Python for their individual work regardless, and the tooling M6 expects — pytest, coverage, mutation testing, property-based testing — is the Python tooling the course has chosen.

**NFR-08 rules out a heavy client.** The patient booking page must load in under 3 seconds on throttled slow 3G with a total page size under 500 KB. A single-page application framework starts at a few hundred kilobytes before any content. Server-rendered HTML is the straightforward way to hit that budget.

**NFR-04 and NFR-05 want framework support.** Role-based authorisation on every endpoint and an audit entry on every patient-record access are easier to enforce centrally, through middleware and a permission layer, than to re-implement.

**C-05 is the real constraint.** Seven part-time students, five weeks. Time spent assembling infrastructure is time not spent on the queue.

## Decision

| Layer | Choice |
| --- | --- |
| Language | Python 3.12 |
| Web framework | Django, with Django templates for all three front ends |
| Database | PostgreSQL 16 |
| Notification worker | A Django management command running a polling loop, in its own container |
| Tests | pytest with pytest-django; coverage.py for the NFR-09 gate; Hypothesis and mutmut where M6 calls for them |
| Containers | Docker and docker-compose, per C-03 |

Django earns its place by what it removes from the schedule:

- **Authentication and permissions** are built in, so D-05's matrix becomes a permission check rather than a hand-rolled system.
- **The ORM and migrations** mean the schema evolves without hand-written SQL, and the unique constraint that makes US-01's double-booking failure path work is one line.
- **Transactions** wrap a request by default, which is what ADR-003's outbox depends on: the queue change and the outbox row commit together or not at all.
- **Middleware** is the natural home for the audit interceptor in the Level 3 view.

The worker stays a management command rather than Celery. Celery would bring Redis as a third infrastructure component, and ADR-003 already concluded that one table and a polling loop meet the requirement. ADR-001's reasoning about coordination cost applies here too.

## Consequences

**Positive**

- The team writes Python for their assignments anyway, so no second language to learn under deadline.
- Server-rendered templates make the NFR-08 budget achievable without effort.
- Authorisation, migrations, transactions and an admin interface arrive on day one.
- pytest, coverage, Hypothesis and mutmut are all first-class, which is exactly what M6 asks for.
- Django's security defaults — CSRF protection, parameterised queries, password hashing — help with M7 before anyone writes a threat model.

**Negative**

- Django is opinionated and large. Fighting its conventions is slower than following them.
- The modular boundaries of ADR-001 are not enforced by Django. Nothing stops one app importing another's models directly.
- Python is slower than a compiled language, though NFR-02's 2-second budget at 20 concurrent users is not a demanding target.
- A polling worker is less immediate than a broker, as ADR-003 already notes.

**Mitigations**

- One Django app per bounded context, named for it, with a review checklist item on cross-app model imports. M3 adds an automated import-linter rule if time allows.
- Follow Django conventions rather than inventing structure. Where the framework has an opinion, take it.

## Alternatives considered

| Alternative | Why rejected |
| --- | --- |
| **FastAPI with Jinja templates** | Lighter and a good fit for APIs, but authentication, permissions, migrations and an admin interface would all be assembled by hand. That is the work Django has already done, and C-05 says we do not have the weeks. |
| **Flask** | Same objection, more so. Maximum flexibility is the wrong trade when the schedule is the binding constraint. |
| **Node.js with Express** | Viable, but the course's testing tooling is Python, and the team would be context-switching between languages for their individual assignments. |
| **Spring Boot** | Strong on structure and would enforce module boundaries better. Rejected on ramp-up time and container weight for a student project. |
| **SQLite instead of PostgreSQL** | Simpler to run, but concurrent writes are serialised, which undermines the double-booking test in US-01 and the outbox row-claiming in ADR-003. Postgres in Docker is one line of compose. |
| **Celery and Redis for the worker** | Retries and dead-lettering for free, but a third infrastructure component for a requirement a polling loop already meets. |

## Follow-up

The first commit after this record is accepted should scaffold the five Django apps named for the bounded contexts — `appointments`, `queue`, `notifications`, `identity`, `reporting` — plus the worker command, so the structure in the Level 3 view exists before features are written into it.
