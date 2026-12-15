# Technical Debt Register

DCIT 415 · Group 2 · P5 District Clinic Appointment & Queue System
Last reviewed: 10 December 2026 (M3)

Debt is anything we chose to defer that will cost more later. Each item records what it is, why we took it on, what it costs, and what would clear it. An item with no plan is not debt, it is a defect.

**Impact** is what happens if it is never paid. **Effort** is a rough size, not an estimate.

---

## Register

| ID | Item | Impact | Effort | Owner | Target |
| --- | --- | --- | --- | --- | --- |
| TD-01 | No feature code: views, templates and URLs do not exist | High | Large | Whole team | M4 |
| TD-02 | No tests at all; coverage is 0% against NFR-09's 70% | High | Large | QA Lead | M6 |
| TD-03 | Module boundaries unenforced by tooling | Medium | Small | Architect | M3 follow-up |
| TD-04 | Contribution concentrated in one team member | High | — | Team Lead | Immediate |
| TD-05 | Database is a single point of failure | Medium | Medium | DevOps Lead | M5 |
| TD-06 | Outbox table has no pruning | Low | Small | Architect | M5 |
| TD-07 | Worker has no health signal | Medium | Small | DevOps Lead | M5 |
| TD-08 | Availability figures are assumptions, not measurements | Medium | Small | DevOps Lead | M5 |
| TD-09 | `config/settings.py` is a single file for all environments | Low | Small | DevOps Lead | M5 |
| TD-10 | No rate limiting on patient lookup | Medium | Small | Security Lead | M7 |

---

## Detail

### TD-01 — No feature code

The scaffold holds models, the dispatcher and the audit middleware. No views, templates or URL routes exist, so nothing is usable end to end.

**Why:** M1 and M2 were documentation milestones and absorbed the available time.

**Cost:** everything downstream depends on this. M4 needs a running prototype, M6 needs code to test, and the Week 12 demo needs a working system on staging. This is the single largest risk in the project.

**To clear:** build the backlog in WSJF order — US-08 check-in, US-09 call next, US-12 accounts and roles, US-07 walk-in, US-01 booking. Those five give a demonstrable system.

### TD-02 — No tests

Coverage is 0%. NFR-09 requires at least 70% branch coverage on domain code, gated in CI.

**Why:** there is almost nothing to test yet.

**Cost:** grows with every untested line. Retrofitting tests onto finished features is slower and catches less than writing them alongside.

**To clear:** write tests with each backlog item, not after. The M3 refactoring (section 6 of the code quality report) was done specifically to make the dispatcher testable, so the NFR-06 retry behaviour is the natural first test.

### TD-03 — Module boundaries unenforced

ADR-001 chose a modular monolith where boundaries are convention. Nothing in the build stops one app importing another's models and reading its tables directly.

**Why:** ADR-001 accepted this explicitly, with code review as the mitigation.

**Cost:** low now, compounding later. Once a cross-module import exists it tends to be copied.

**To clear:** add `import-linter` with a contract per bounded context, run in the same CI job as `ruff`. Small enough to do as an M3 follow-up.

### TD-04 — Contribution concentrated in one member

All commits to date are from one team member. Milestones M1 and M2, the designs and the scaffold were produced without review from the role owners.

**Why:** the rest of the team has not engaged despite repeated requests.

**Cost:** this is debt in the project *and* in the assessment. Peer evaluation scales each member's mark by a factor between 0.6 and 1.1, partly on Git history. The Week 7 and Week 12 presentations grade each member on answering about their own part — if the Architect has not read ADR-001, that is visible in the room, and nobody else can answer for them.

**To clear:** not a technical fix. Each role owner reviews and signs off the work in their area, with their own commits in the history. Escalate to the lecturer if it does not change — and do so before the final milestone, so there is a record rather than a complaint.

### TD-05 — Database is a single point of failure

The availability estimate (architecture document §6) duplicates the application container but leaves the database single-instance. Duplicating the application does not help when the database is down.

**Why:** replication is beyond what a seven-person student team can operate.

**Cost:** the 99.85% figure in §6.3 is optimistic. A database outage takes the whole system down.

**To clear:** daily backups with a documented and *tested* restore in M5. The restore being tested is the part that matters; an untested backup is a hope.

### TD-06 — Outbox has no pruning

`OutboxMessage` rows accumulate forever once terminal.

**Why:** ADR-003 noted it and deferred it.

**Cost:** slow growth, no impact at project scale, but it is the sort of thing that is never done once the deadline passes.

**To clear:** a scheduled job deleting terminal rows past a retention period defined in M5. The retention period must be decided alongside the Act 843 data-retention question, which is still open.

### TD-07 — Worker has no health signal

The application exposes `/health`. The worker does not. A worker that dies silently stops every notification while the queue still looks healthy.

**Why:** the scaffold prioritised the dispatch path.

**Cost:** this is the failure mode nobody notices. "The process is up" is not the thing to monitor.

**To clear:** expose the age of the oldest unsent outbox row as a metric and alarm on it. That measures *messages are flowing*, which is the property that matters.

### TD-08 — Availability figures are assumptions

The component availabilities in the architecture document §6.1 (99.9%, 99.9%, 99.95%) are planning values, not measurements of anything we run.

**Why:** there is no staging deployment yet to measure.

**Cost:** low, provided we keep saying so. It becomes dishonest the moment the figure is quoted as a result.

**To clear:** `/health` monitoring on staging in M5, then replace the assumed figures with observed ones and recalculate.

### TD-09 — One settings file for all environments

`config/settings.py` serves development, staging and test, switching on environment variables.

**Why:** simplest thing that works, and the deployment story is M4 and M5.

**Cost:** a staging-only setting cannot be set without a conditional in the shared file, and `DEBUG` leaking into staging is a real risk.

**To clear:** split into `settings/base.py`, `settings/dev.py`, `settings/staging.py` when M5 defines the staging environment.

### TD-10 — No rate limiting on patient lookup

ADR-002 identifies patients by booking reference plus phone number, and names rate limiting as the main defence against guessing. It is not implemented.

**Why:** the lookup view does not exist yet (TD-01).

**Cost:** without it, ADR-002's security argument has a hole in it. The decision record claims a mitigation the code does not provide.

**To clear:** rate-limit by phone number and source address on the lookup endpoint, and log failures so repeated guessing is visible. Must land in the same milestone as the lookup view, not after.

---

## Review schedule

This register is reviewed at each milestone. An item that has been deferred twice gets escalated to the team rather than quietly rolled forward again.

| Milestone | Reviewed |
| --- | --- |
| M3 | 10 December 2026 — register created |
| M4 | |
| M5 | |
| M6 | |
| M7 | |
| Final | |
