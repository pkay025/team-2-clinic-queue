# Coding Standards

DCIT 415 · Group 2 · P5 District Clinic Appointment & Queue System · M3

These standards are enforced by tooling wherever possible. A rule nobody checks is a rule nobody follows, so anything here that `ruff` can decide is configured in `src/pyproject.toml` rather than left to memory.

## 1. Language and style

| Item | Standard |
| --- | --- |
| Language | Python 3.12 (ADR-004) |
| Style base | PEP 8, enforced by `ruff` |
| Line length | 100 characters |
| Quotes | Double, enforced by `ruff format` |
| Imports | Sorted and grouped by `ruff` (isort rules); first-party apps declared in config |
| Naming | PEP 8 (`pep8-naming` rules): `snake_case` functions, `PascalCase` classes, `UPPER_CASE` constants |
| Type hints | On new functions where the type is not obvious from the name. Not retrofitted wholesale |

## 2. The tooling

One tool, two jobs. `ruff` is both linter and formatter, which is one dependency to install and one command to run in CI instead of three.

```bash
ruff check .          # lint
ruff check . --fix    # lint and autofix
ruff format .         # format
```

**Enabled rule sets** (`src/pyproject.toml`):

| Set | What it catches |
| --- | --- |
| `E`, `W` | pycodestyle |
| `F` | pyflakes — unused imports, undefined names |
| `I` | import ordering |
| `N` | PEP 8 naming |
| `UP` | outdated syntax for the target Python version |
| `B` | bugbear — likely bugs, such as mutable default arguments |
| `BLE` | blind `except Exception` must be justified |
| `C4` | comprehension misuse |
| `DJ` | Django-specific issues |
| `S` | bandit security rules — feeds M7 |
| `T20` | stray `print()` |
| `SIM` | needless complexity |
| `RUF` | ruff's own rules |

**Deliberate suppressions**, each with a reason:

| Suppression | Why |
| --- | --- |
| `S101` globally | `assert` is correct in tests |
| `RUF012` globally | Django class attributes are not `ClassVar` |
| `E501` in `config/settings.py` | Settings read environment variables and run long |
| `T201` in `notifications/gateway.py` | The simulated gateway prints on purpose; it stands in for a provider constraint C-01 forbids us from calling |
| `BLE001` in the worker command | The worker must survive a failing batch. A dead worker means nobody is notified while the queue still looks healthy |

A suppression without a comment explaining it does not pass review.

## 3. Module boundaries

ADR-001 chose a modular monolith, where boundaries are discipline rather than a wall. These rules are what make the discipline real:

- One Django app per bounded context: `appointments`, `clinic_queue`, `notifications`, `identity`, `reporting`.
- **A module never imports another module's models to read its tables directly.** Cross-context access goes through the owning module's published functions.
- `reporting` is read-only. It must never write to `appointments` or `clinic_queue`.
- The Queue app is `clinic_queue`, not `queue`, because `queue` shadows a Python standard library module.

Code review checklist item: *does this change read or write a table owned by another module?*

## 4. Decided rules live in settings, not in code

Any value that was decided rather than invented lives in `config/settings.py` under "Domain settings" and names its decision record.

| Setting | Decision |
| --- | --- |
| `NO_SHOW_GRACE_MINUTES` | D-01 |
| `DEFAULT_CONSULTATION_MINUTES`, `WAIT_ESTIMATE_ROUNDING_MINUTES` | D-03 |
| `NOTIFICATION_MAX_ATTEMPTS`, `NOTIFICATION_RETRY_WINDOW_MINUTES` | NFR-06, ADR-003 |

**Changing one of these changes system behaviour, so the decision record changes in the same commit.** A magic number inlined in a view is a defect even when the number is right.

## 5. Comments and docstrings

- Every module gets a docstring saying which bounded context it belongs to and which requirement it serves.
- Comments explain *why*, not *what*. `# increment the counter` is noise; `# NFR-06: at least 3 attempts within 10 minutes, then give up` is not.
- Where code exists because of a requirement or decision, name it: `NFR-04`, `D-09`, `ADR-003`. A reader should be able to get from any non-obvious line to the document that explains it.

## 6. Tests

- `pytest` with `pytest-django`.
- Test files are `test_*.py`, under `tests/` mirroring the app structure.
- **At least 70% branch coverage on domain code** (NFR-09), enforced by a CI gate in M5. Coverage excludes migrations, `apps.py`, `wsgi.py` and `manage.py`, which are framework boilerplate.
- Logic that is worth testing does not live inside a management command or a view. Extract it to a module that can be imported directly — this is what the M3 refactoring demonstrates.

## 7. Git

- No direct pushes to `main`. Work on a branch, open a pull request.
- Every pull request needs at least one review before merge.
- Commit messages: a short imperative summary line, then why if it is not obvious.
- AI assistance is disclosed, in `docs/ai-use.md` per milestone and with a `Co-Authored-By` trailer where a commit was substantially AI-drafted.

## 8. Security

- Secrets come from the environment. `.env` is gitignored; `.env.example` holds the keys with placeholder values.
- No real patient data anywhere in the repository, ever (constraint C-01).
- Containers run as a non-root user.
- The `S` rule set runs on every lint, so bandit findings surface in M3 rather than waiting for the M7 threat model.
