# Architecture Decision Records

Each record states the context that forced a decision, the decision itself, and the consequences we accept. A record is never edited once accepted; it is superseded by a later one.

| ADR | Title | Status | Related requirements |
| --- | --- | --- | --- |
| [ADR-001](ADR-001-modular-monolith.md) | Build a modular monolith, not microservices | Proposed | C-05, NFR-01 |
| [ADR-002](ADR-002-patient-identification.md) | Identify patients by booking reference and phone number, not an account | Proposed | C-02, C-07, NFR-05, US-01, US-02, US-06 |
| [ADR-003](ADR-003-notification-outbox.md) | Dispatch notifications through a transactional outbox and a separate worker | Proposed | NFR-03, NFR-06, D-06, US-04, US-05 |
| [ADR-004](ADR-004-technology-stack.md) | Python with Django and PostgreSQL | Proposed | ADR-001, ADR-003, NFR-04, NFR-08, NFR-09, C-03, C-05 |

## Format

Context, Decision, Consequences (positive, negative, mitigations), Alternatives considered. Status is one of Proposed, Accepted, Superseded by ADR-NNN.
