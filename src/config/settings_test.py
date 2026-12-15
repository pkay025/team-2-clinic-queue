"""
Settings for running tests without a PostgreSQL instance.

    DJANGO_SETTINGS_MODULE=config.settings_test pytest

An in-memory SQLite database makes the suite fast and means nobody needs
Docker running to execute a test. That convenience costs something, and
it is worth being explicit about what:

**SQLite ignores `select_for_update(skip_locked=True)`.** The dispatcher
uses it so two worker instances cannot send the same message twice
(ADR-003). Under these settings that protection is not exercised — the
tests still pass, but they are not evidence that the locking works.

So: use these settings for fast feedback while writing code, and run the
suite against PostgreSQL in CI, which is what the M5 pipeline will do.
Any test specifically about concurrent workers must be marked so it only
runs against PostgreSQL.
"""

from config.settings import *  # noqa: F403

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
    }
}

# Tests should not be slowed down by password hashing.
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
