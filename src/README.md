# Application source

Django project for the District Clinic Appointment & Queue System. The structure follows the C4 Level 3 view in `docs/architecture/architecture.md`, and the stack is set by `docs/adr/ADR-004-technology-stack.md`.

## Layout

```
src/
  config/           Django project: settings, URLs, WSGI
  identity/         Identity and Access context — staff users, roles, audit log
  appointments/     Appointments context — departments, bookings, reschedules
  clinic_queue/     Queue context — check-in, ordering, call next, no-shows
  notifications/    Notifications context — outbox, delivery attempts, worker
  reporting/        Reporting context — read-only aggregation, no models
```

One Django app per bounded context, as ADR-001 requires.

**On the name `clinic_queue`:** the context is called Queue, but `queue` is a Python standard library module and a Django app of that name shadows it. The import failures this causes are slow to diagnose, so the app is `clinic_queue`.

## Running it

```bash
cp .env.example ../.env     # then edit
docker compose up --build
```

The application is on http://localhost:8000, and http://localhost:8000/health is the endpoint monitoring uses to compute NFR-01 availability.

Locally without Docker:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

The worker runs separately, which is the point of ADR-003:

```bash
python manage.py dispatch_notifications
```

## Demonstrating the NFR-06 failure path

Set `SMS_GATEWAY_DOWN=1` and restart the worker. Check-in, call-next and no-show all keep working; messages accumulate as pending and the attempt count rises. This is worth showing in the Week 12 demo, because it is the requirement most teams state and never prove.

## Where the rules live

Domain rules that were decided rather than invented are in `config/settings.py` under "Domain settings", each pointing at its decision in `docs/SRS.md` section 6. Changing one of those values changes system behaviour, so change the decision record in the same commit.

| Setting | Decision |
| --- | --- |
| `NO_SHOW_GRACE_MINUTES` | D-01 |
| `DEFAULT_CONSULTATION_MINUTES` | D-03 |
| `NOTIFICATION_MAX_ATTEMPTS`, `NOTIFICATION_RETRY_WINDOW_MINUTES` | NFR-06, ADR-003 |

The D-09 queue ordering rule is implemented as `QueueEntry.sort_key` and `QueueEntryManager.waiting_today`.

## What is not built yet

Models and structure only. Views, templates, URLs and tests are the backlog, in WSJF order: US-08 check-in, US-09 call next, US-12 accounts and roles, US-07 walk-in, US-01 booking.
