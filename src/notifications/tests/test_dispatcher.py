"""
Tests for the notification dispatcher (NFR-06, ADR-003).

NFR-06 is the requirement we are most likely to be asked to prove:

    When the SMS gateway is unavailable, 100% of queue operations still
    succeed, and undelivered messages are retried at least 3 times
    within 10 minutes.

The dispatcher was extracted from the management command in M3 precisely
so this can be tested. The gateway is injected, so a test supplies one
that fails on demand instead of patching module globals.

Run with:   pytest notifications/tests/test_dispatcher.py -v
"""

from datetime import timedelta

import pytest
from django.conf import settings
from django.utils import timezone

from notifications.dispatcher import NotificationDispatcher, retry_spacing
from notifications.gateway import GatewayError
from notifications.models import MessageType, OutboxMessage, OutboxStatus

# Every test in this file touches the database.
pytestmark = pytest.mark.django_db


# --- test doubles ----------------------------------------------------------


def always_works(phone, body):
    """A gateway that accepts everything."""
    return None


def always_fails(phone, body):
    """A gateway that is down, as in the NFR-06 scenario."""
    raise GatewayError("gateway unavailable")


def make_message(**overrides):
    """A pending outbox message, due now."""
    fields = {
        "recipient_phone": "024 000 0000",
        "message_type": MessageType.CHECK_IN_CONFIRMED,
        "body": "Adenta Clinic: you are number 3 in the queue.",
        "next_attempt_at": timezone.now(),
    }
    fields.update(overrides)
    return OutboxMessage.objects.create(**fields)


# --- worked example: the success path --------------------------------------
# Read this one first. The tests below follow the same shape.


def test_successful_send_marks_the_message_sent():
    message = make_message()
    dispatcher = NotificationDispatcher(send=always_works)

    dispatcher.dispatch(message)

    message.refresh_from_db()
    assert message.status == OutboxStatus.SENT
    assert message.attempts == 1
    assert message.sent_at is not None
    # One attempt was recorded, and it succeeded.
    assert message.delivery_attempts.count() == 1
    assert message.delivery_attempts.first().succeeded is True


# --- NFR-06: the gateway is down -------------------------------------------


def test_failed_send_is_recorded_and_left_pending():
    """
    One failure must not lose the message. It stays PENDING so the next
    poll picks it up again.
    """
    message = make_message()
    dispatcher = NotificationDispatcher(send=always_fails)

    dispatcher.dispatch(message)

    message.refresh_from_db()
    # TODO (Ferly): assert the message is still PENDING, that attempts is 1,
    # and that one DeliveryAttempt exists with succeeded=False.
    # Follow the shape of the worked example above.
    raise NotImplementedError("fill this in")


def test_message_fails_permanently_after_three_attempts():
    """
    NFR-06 says at least 3 attempts. After the third the message is
    marked FAILED so it is not retried forever.
    """
    message = make_message()
    dispatcher = NotificationDispatcher(send=always_fails)

    for _ in range(3):
        message.refresh_from_db()
        message.next_attempt_at = timezone.now()  # make it due again
        message.save(update_fields=["next_attempt_at"])
        dispatcher.dispatch(message)

    message.refresh_from_db()
    # TODO (Ferly): assert status is FAILED and attempts == 3.
    raise NotImplementedError("fill this in")


def test_retry_spacing_fits_every_attempt_inside_the_window():
    """
    All NOTIFICATION_MAX_ATTEMPTS attempts must land inside
    NOTIFICATION_RETRY_WINDOW_MINUTES.

    This tests retry_spacing() directly rather than measuring the gap on a
    saved message. A test that subtracts two wall-clock readings fails
    intermittently when the clock advances between them, and an
    intermittently failing test is worse than no test — people learn to
    ignore it. Pure functions get tested purely.
    """
    window = timedelta(minutes=settings.NOTIFICATION_RETRY_WINDOW_MINUTES)

    # TODO (Ferly): assert that retry_spacing() multiplied by
    # settings.NOTIFICATION_MAX_ATTEMPTS is no longer than `window`,
    # and that retry_spacing() is longer than zero.
    raise NotImplementedError("fill this in")


def test_a_failed_message_is_scheduled_for_later():
    """A failure must push the next attempt into the future, not retry instantly."""
    message = make_message()
    dispatcher = NotificationDispatcher(send=always_fails)

    before = timezone.now()
    dispatcher.dispatch(message)

    message.refresh_from_db()
    # TODO (Ferly): assert message.next_attempt_at is after `before`.
    raise NotImplementedError("fill this in")


# --- the batch -------------------------------------------------------------


def test_run_batch_only_takes_messages_that_are_due():
    """A message scheduled for the future is left alone."""
    due = make_message()
    not_due = make_message(next_attempt_at=timezone.now() + timedelta(minutes=5))
    dispatcher = NotificationDispatcher(send=always_works)

    dispatcher.run_batch()

    due.refresh_from_db()
    not_due.refresh_from_db()
    # TODO (Ferly): assert the due message is SENT and the other is still
    # PENDING with 0 attempts.
    raise NotImplementedError("fill this in")
