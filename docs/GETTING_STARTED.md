# Getting started

For anyone on the team running the project for the first time. Copy and paste the commands; nothing here assumes you have done this before.

If something fails, paste the error in the group rather than stopping. Most first-run problems are one missing step.

---

## 1. Install Python

You need Python 3.12 or newer. Check what you have:

```bash
python --version
```

If that says "command not found" or shows 3.11 or lower, install from [python.org/downloads](https://www.python.org/downloads/). On Windows, tick **"Add Python to PATH"** on the first screen of the installer — the most common setup problem is skipping that box.

Windows users: use **Git Bash** for everything below, not Command Prompt.

## 2. Get the code

If you have never cloned the repo:

```bash
git clone https://github.com/pkay025/team-2-clinic-queue.git
cd team-2-clinic-queue
```

If you already have it:

```bash
cd team-2-clinic-queue
git pull
```

## 3. Set up the environment

A virtual environment keeps this project's packages separate from everything else on your machine. Do this once:

```bash
cd src
python -m venv .venv
```

Then activate it. **You do this every time you open a new terminal:**

```bash
source .venv/Scripts/activate     # Windows, in Git Bash
source .venv/bin/activate         # Mac or Linux
```

You will know it worked because your prompt now starts with `(.venv)`.

Install the packages:

```bash
pip install -r requirements.txt
```

That takes a minute or two the first time.

## 4. Check it works

```bash
python manage.py check
```

Expected: `System check identified no issues (0 silenced).`

If you get `ModuleNotFoundError: No module named 'django'`, the virtual environment is not active. Go back to step 3 and run the `activate` line.

---

## Running the code quality tools (M3)

All of these run from the `src` folder with the virtual environment active.

### The linter

```bash
ruff check .
```

Checks the code against the rules in `pyproject.toml` — unused imports, bad naming, Django mistakes, security issues. Expected right now: `All checks passed!`

To see what it would reformat without changing anything:

```bash
ruff format --check .
```

### The complexity report

```bash
radon cc . -s -a
```

**Cyclomatic complexity** — how many decision paths a function has. A function with lots of `if`s and loops scores higher and is harder to test and to get right. Each block gets a letter grade; A is best. The last line gives the average.

```bash
radon mi . -s
```

**Maintainability index** — a 0 to 100 score per file combining complexity, length and comment density. Higher is better. Anything under about 65 is worth looking at.

```bash
radon raw . -s
```

**Raw counts** — lines of code, logical lines, comment share.

### What to compare against

`docs/code-quality-report.md` records what these produced on 10 December. If your numbers differ, say so — either the code changed or the report is wrong, and both are worth knowing.

---

## Running the tests

```bash
pytest
```

Right now there are few or no tests, which is recorded as TD-02 in `docs/TECHNICAL_DEBT.md`. Tests live in `src/<app>/tests/`.

To run one file:

```bash
pytest notifications/tests/test_dispatcher.py -v
```

The `-v` shows each test by name instead of a row of dots.

---

## Running the whole system

Needs Docker Desktop installed and running.

```bash
# from the repo root, not src
cp .env.example .env
docker compose up --build
```

Then open http://localhost:8000/health — it should return `{"status": "ok"}`.

To stop it: `Ctrl+C`, then `docker compose down`.

---

## Where things are

| Path | What |
| --- | --- |
| `src/appointments/` | Bookings, slots, rescheduling |
| `src/clinic_queue/` | Check-in, queue order, call next, no-shows |
| `src/notifications/` | SMS outbox, the dispatcher, the gateway adapter |
| `src/identity/` | Staff accounts, roles, audit log |
| `src/reporting/` | Manager dashboard aggregation (read-only) |
| `src/config/settings.py` | Settings, including the decided domain rules |
| `docs/SRS.md` | Requirements, NFRs, and decisions D-01 to D-09 |
| `docs/architecture/` | C4 diagrams and the availability estimate |
| `docs/adr/` | Why we built it this way |

**The Queue app is `clinic_queue`, not `queue`** — `queue` is a Python built-in module and naming an app that breaks imports in confusing ways.

---

## Working on something

```bash
git pull                              # always first
git checkout -b your-branch-name      # never work on main
# ... make your changes ...
git add .
git commit -m "Short description of what you did"
git push -u origin your-branch-name
```

Git then prints a link. Open it to create the pull request.

**Commit under your own name.** If your commits say someone else, run:

```bash
git config user.name "Your Name"
git config user.email "your@email.com"
```
