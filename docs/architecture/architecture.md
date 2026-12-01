# Architecture: District Clinic Appointment & Queue System (M2)

| | |
| --- | --- |
| **Course** | DCIT 415 Advanced Software Engineering |
| **Team** | Group 2 |
| **Project** | P5, District Clinic Appointment & Queue System |
| **Milestone** | M2 — Architecture |
| **Version** | 0.1 — draft for team review |
| **Date** | 1 December 2026 |

Companion documents: `docs/SRS.md` (requirements, NFRs and decisions D-01 to D-09) and `docs/adr/` (architecture decision records ADR-001 to ADR-003).

---

## 1. Architectural overview

The system is a **modular monolith**: one deployable application whose internal modules map one-to-one onto the five bounded contexts identified in the SRS, plus a separate background worker for outbound notifications. The reasoning is in ADR-001.

Three qualities drove the structure:

- **Availability during clinic hours** (NFR-01). A single deployable with a replicated instance behind a proxy is far easier for a seven-person student team to keep running than a distributed system.
- **Queue operations must survive gateway failure** (NFR-06). Notifications are therefore written to an outbox inside the same database transaction as the queue change, and dispatched asynchronously by a worker. The queue never waits on the SMS gateway. See ADR-003.
- **Auditability of patient-record access** (NFR-05, Act 843). Audit writing is a cross-cutting concern implemented as an interceptor, not something each module remembers to call.

---

## 2. C4 Level 1 — System context

```mermaid
flowchart TB
  patient["Patient<br/><i>Person</i><br/>Books appointments, checks<br/>queue position"]
  staff["Clinic staff<br/><i>Person</i><br/>Receptionist, nurse, manager,<br/>administrator"]
  system["District Clinic Appointment<br/>&amp; Queue System<br/><i>Software system</i><br/>Booking, live queue, SMS updates,<br/>reporting, audit"]
  sms["Simulated SMS gateway<br/><i>External system</i><br/>Sends text messages"]

  patient -->|"Books, cancels, checks position<br/>HTTPS or USSD-style menu"| system
  staff -->|"Checks in patients, runs the queue,<br/>views reports — HTTPS"| system
  system -->|"Sends queue and<br/>appointment messages — HTTP"| sms
  sms -.->|"Delivery result"| system
  system -.->|"SMS"| patient
```

**Actors and externals**

| Element | Type | Responsibility |
| --- | --- | --- |
| Patient | Person | Books, cancels or reschedules appointments; receives queue updates by SMS. Holds no account (ADR-002) |
| Clinic staff | Person | Four roles with distinct permissions per the D-05 matrix |
| The system | Software system | Everything in SRS section 1.2 scope |
| Simulated SMS gateway | External system | Stands in for a real provider. Assumed unreliable (NFR-06) |

---

## 3. C4 Level 2 — Containers

```mermaid
flowchart TB
  patient["Patient"]
  staff["Clinic staff"]

  subgraph sys["District Clinic Appointment & Queue System"]
    web["Patient web app<br/><i>Container: server-rendered pages</i><br/>Booking, confirmation, queue position.<br/>Must work at phone width on slow 3G"]
    ussd["USSD simulator<br/><i>Container: HTTP endpoint</i><br/>Numbered-menu booking flow,<br/>session state held server side"]
    staffweb["Staff web app<br/><i>Container: server-rendered pages</i><br/>Sign-in, queue console,<br/>reports, administration"]
    api["Application<br/><i>Container: application server</i><br/>All domain logic in five modules.<br/>See Level 3 below"]
    worker["Notification worker<br/><i>Container: background process</i><br/>Polls the outbox, dispatches SMS,<br/>retries up to 3 times in 10 minutes"]
    db[("Database<br/><i>Container: relational store</i><br/>Appointments, queue entries, accounts,<br/>roles, audit entries, notification outbox")]
  end

  sms["Simulated SMS gateway<br/><i>External system</i>"]

  patient -->|HTTPS| web
  patient -->|"Menu steps"| ussd
  staff -->|HTTPS| staffweb
  web -->|"Internal calls"| api
  ussd -->|"Internal calls"| api
  staffweb -->|"Internal calls"| api
  api -->|"Reads and writes"| db
  worker -->|"Claims outbox rows"| db
  worker -->|"Sends message — HTTP"| sms
  sms -.->|"Result recorded"| worker
```

**Containers**

| Container | Technology | Responsibility | Key requirement it serves |
| --- | --- | --- | --- |
| Patient web app | Django templates, minimal JavaScript | Booking, confirmation, queue position, cancel/reschedule | NFR-08 — under 3 s on slow 3G, under 500 KB |
| USSD simulator | Django view accepting menu steps | Booking without internet access | US-02 |
| Staff web app | Django templates | Sign-in, queue console, reports, administration | US-07 to US-13 |
| Application | Django on Python 3.12, one process | All domain logic, authorisation, audit | NFR-04, NFR-05 |
| Notification worker | Django management command, own container | Reads the outbox, calls the gateway, records attempts | NFR-06, D-06 |
| Database | PostgreSQL 16, single instance with daily backup | Durable state and the notification outbox | ADR-001 |

The stack is fixed by ADR-004. The architecture requires only that the application runs as a single deployable, that the worker runs independently of it, and that both share one transactional database — Django and PostgreSQL are the means, not the constraint.

Each bounded context becomes one Django app: `appointments`, `queue`, `notifications`, `identity`, `reporting`.

---

## 4. C4 Level 3 — Components of the Application container

```mermaid
flowchart TB
  subgraph app["Application container"]
    authz["Authorisation filter<br/><i>Component</i><br/>Resolves the signed-in role and<br/>rejects requests outside the D-05 matrix"]
    audit["Audit interceptor<br/><i>Component</i><br/>Writes an audit entry for every view or<br/>change of a patient record, within 1 s"]

    appt["Appointments<br/><i>Component</i><br/>Slots, bookings, cancellation,<br/>rescheduling. Owns slot uniqueness"]
    queue["Queue<br/><i>Component</i><br/>Check-in, ordering, call next,<br/>no-show, undo. Owns the D-09 sort key"]
    notif["Notification outbox writer<br/><i>Component</i><br/>Appends a message row in the same<br/>transaction as the queue change"]
    iam["Identity and Access<br/><i>Component</i><br/>Staff accounts, roles, sign-in,<br/>audit log reads"]
    report["Reporting<br/><i>Component</i><br/>Read-only aggregation of<br/>no-shows and waiting times"]
  end

  db[("Database")]

  authz --> appt
  authz --> queue
  authz --> report
  authz --> iam
  authz --> audit
  appt -->|"Arrival and booking data"| queue
  queue -->|"Position changed"| notif
  appt --> db
  queue --> db
  notif --> db
  iam --> db
  report -->|"Read only"| db
  audit --> db
```

**Components**

| Component | Responsibility | Notes |
| --- | --- | --- |
| Authorisation filter | Every request passes through it. Rejects any role not permitted that function | The single place NFR-04's authorisation tests target |
| Audit interceptor | Writes who, what, which record and when, for views as well as changes | Cross-cutting so no module can forget it (NFR-05) |
| Appointments | Slot allocation and the uniqueness constraint that makes US-01's double-booking failure path work | Enforced by a unique index, not application logic |
| Queue | Ordering by the D-09 sort key, call-next recalculation, no-show and undo | Owns all queue state transitions |
| Notification outbox writer | Appends to the outbox inside the queue transaction | Never calls the gateway itself (ADR-003) |
| Identity and Access | Accounts, roles, sign-in, audit log reads | Only the administrator role may read the log |
| Reporting | Aggregates for the manager dashboard | Read-only; cannot change appointment or queue state |

Reporting is deliberately read-only. A reporting bug should never be able to corrupt the queue.

---

## 5. Quality attribute scenarios

Each scenario uses the six-part form and ties to a numbered requirement.

### QAS-01 Availability during clinic hours (NFR-01)

| Part | Value |
| --- | --- |
| Source | Clinic staff |
| Stimulus | A check-in request during clinic hours |
| Artifact | Application container and database |
| Environment | Normal operation, 07:00–18:00 on a weekday |
| Response | The request is served |
| Response measure | Available at least 99.5% of clinic hours, measured monthly from `/health` polling |

### QAS-02 Performance under concurrent staff load (NFR-02)

| Part | Value |
| --- | --- |
| Source | Twenty concurrent staff users |
| Stimulus | Check-in and call-next requests |
| Artifact | Application container |
| Environment | Peak morning clinic session |
| Response | Each request completes and the queue is updated |
| Response measure | 95th percentile under 2 seconds |

### QAS-03 Notification gateway failure (NFR-06)

| Part | Value |
| --- | --- |
| Source | Simulated SMS gateway |
| Stimulus | The gateway becomes unreachable |
| Artifact | Notification worker and outbox |
| Environment | Clinic session in progress, patients waiting |
| Response | Queue operations continue to succeed; messages remain queued and are retried; staff see an "awaiting retry" count |
| Response measure | 100% of queue operations succeed; each message retried at least 3 times within 10 minutes |

### QAS-04 Unauthorised access attempt (NFR-04)

| Part | Value |
| --- | --- |
| Source | A signed-in receptionist |
| Stimulus | A request for the staff account management page |
| Artifact | Authorisation filter |
| Environment | Normal operation |
| Response | Access denied, no page content returned, the attempt recorded |
| Response measure | 100% of role-restricted endpoints covered by automated authorisation tests; the build fails if one is uncovered |

### QAS-05 Patient record access is accountable (NFR-05, Act 843)

| Part | Value |
| --- | --- |
| Source | Any staff member |
| Stimulus | Viewing or changing a patient record |
| Artifact | Audit interceptor and database |
| Environment | Normal operation |
| Response | An audit entry is written with actor, action, record and timestamp |
| Response measure | Entry written within 1 second; 100% of record endpoints covered |

---

## 6. Availability estimate

### 6.1 The request path

The booking and check-in path passes through three components in series. The SMS gateway is deliberately **not** on this path — ADR-003 removes it, which is what makes NFR-06 achievable.

| Component | Assumed availability |
| --- | --- |
| Reverse proxy / ingress | 99.9% |
| Application container | 99.9% |
| Database | 99.95% |

### 6.2 Series calculation

Components in series multiply:

```
A = 0.999 × 0.999 × 0.9995
A = 0.998001 × 0.9995
A = 0.997502
A ≈ 99.75%
```

Clinic hours are 11 hours per day over roughly 22 weekdays per month, so 242 hours of required availability.

```
Downtime = (1 − 0.99750) × 242 h
         = 0.00250 × 242 h
         = 0.605 h ≈ 36 minutes per month
```

**This meets NFR-01's 99.5% target with margin.**

### 6.3 Duplicating the weakest component

The application container and the proxy are jointly weakest at 99.9%. The application container is the cheaper of the two to duplicate, since it holds no state. Two instances in parallel behind the proxy:

```
A_app = 1 − (1 − 0.999)²
      = 1 − (0.001)²
      = 1 − 0.000001
      = 0.999999
```

Recalculating the series:

```
A = 0.999 × 0.999999 × 0.9995
A ≈ 0.998500
A ≈ 99.85%

Downtime = 0.00150 × 242 h = 0.363 h ≈ 22 minutes per month
```

Duplicating the application container cuts expected downtime from about 36 to about 22 minutes per month.

### 6.4 What this means for the project

| Finding | Consequence |
| --- | --- |
| The single-instance path already meets 99.5% | Redundancy is not required to pass NFR-01 |
| The database is the single point of failure not addressed above | Duplicating the app does not help if the database is down. Daily backups and a documented restore are the M5 answer, not replication |
| Figures are assumptions, not measurements | They are component availabilities taken as planning values. NFR-01 is verified by actual `/health` monitoring on staging, not by this calculation |

The honest reading: this estimate tells us the *shape* of the risk, not the real number. The database is where the remaining risk sits, and the realistic mitigation for a student project is backup and restore rather than a replica.

---

## 7. Open items for the team

| # | Item | Owner |
| --- | --- | --- |
| 1 | Confirm the component availabilities in 6.1, which are planning assumptions | DevOps Lead |
| 2 | Agree whether the application container is duplicated in staging, or only documented as an option | DevOps Lead |
| 3 | Scaffold the five Django apps and the worker command, so the Level 3 structure exists before features are written into it | Architect |

The stack and database questions are closed by ADR-004.
