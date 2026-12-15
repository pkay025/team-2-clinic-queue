"""
Notification dispatch logic (ADR-003).

Extracted from the management command in M3. The command is now a thin
command-line wrapper; everything worth testing lives here and can be
exercised without invoking Django's management machinery, which is what
makes the NFR-09 branch-coverage target reachable for this module.
"""

from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from notifications.gateway import GatewayError, send_sms
from notifications.models import DeliveryAttempt, OutboxMessage, OutboxStatus

BATCH_SIZE = 50


class NotificationDispatcher:
    """
    Claims pending outbox rows, hands them to the gateway and records the
    outcome. Holds no state between calls, so a caller may run one batch
    (a test) or loop forever (the worker).
    """

    def __init__(self, send=send_sms, batch_size=BATCH_SIZE):
        # `send` is injected so a test can supply a gateway that fails on
        # demand without patching module globals.
        self._send = send
        self._batch_size = batch_size

    def run_batch(self) -> int:
        """Dispatch every message that is due. Returns how many were tried."""
        due = OutboxMessage.objects.filter(
            status=OutboxStatus.PENDING, next_attempt_at__lte=timezone.now()
        ).order_by("created_at")[: self._batch_size]

        return sum(1 for message in due if self.dispatch(message))

    def dispatch(self, message: OutboxMessage) -> bool:
        """
        Claim one row and attempt delivery.

        select_for_update(skip_locked=True) means two worker instances can
        run without sending the same message twice. Returns False when
        another worker got there first.
        """
        with transaction.atomic():
            claimed = (
                OutboxMessage.objects.select_for_update(skip_locked=True)
                .filter(pk=message.pk, status=OutboxStatus.PENDING)
                .first()
            )
            if claimed is None:
                return False

            attempt_number = claimed.attempts + 1
            try:
                self._send(claimed.recipient_phone, claimed.body)
            except GatewayError as exc:
                self._record_failure(claimed, attempt_number, str(exc))
            else:
                self._record_success(claimed, attempt_number)
            return True

    @staticmethod
    def _record_success(message: OutboxMessage, attempt_number: int) -> None:
        DeliveryAttempt.objects.create(
            message=message, attempt_number=attempt_number, succeeded=True
        )
        message.attempts = attempt_number
        message.status = OutboxStatus.SENT
        message.sent_at = timezone.now()
        message.save(update_fields=["attempts", "status", "sent_at"])

    @staticmethod
    def _record_failure(message: OutboxMessage, attempt_number: int, error: str) -> None:
        DeliveryAttempt.objects.create(
            message=message,
            attempt_number=attempt_number,
            succeeded=False,
            gateway_error=error[:255],
        )
        message.attempts = attempt_number

        if attempt_number >= settings.NOTIFICATION_MAX_ATTEMPTS:
            # NFR-06: at least 3 attempts within 10 minutes, then give up.
            message.status = OutboxStatus.FAILED
            message.save(update_fields=["attempts", "status"])
            return

        message.next_attempt_at = timezone.now() + retry_spacing()
        message.save(update_fields=["attempts", "next_attempt_at"])


def retry_spacing() -> timedelta:
    """
    Gap between attempts, chosen so all NOTIFICATION_MAX_ATTEMPTS land
    inside NOTIFICATION_RETRY_WINDOW_MINUTES (NFR-06).
    """
    minutes = settings.NOTIFICATION_RETRY_WINDOW_MINUTES / settings.NOTIFICATION_MAX_ATTEMPTS
    return timedelta(minutes=minutes)
