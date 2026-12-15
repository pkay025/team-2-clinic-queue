"""
The notification worker (ADR-003).

Runs in its own container, polls the outbox, hands messages to the
simulated gateway and records every attempt. Queue operations never wait
on this process, which is what satisfies NFR-06.

Run with:  python manage.py dispatch_notifications
"""

import time
from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from notifications.gateway import GatewayError, send_sms
from notifications.models import DeliveryAttempt, OutboxMessage, OutboxStatus


class Command(BaseCommand):
    help = "Poll the notification outbox and dispatch pending messages."

    def add_arguments(self, parser):
        parser.add_argument(
            "--once",
            action="store_true",
            help="Process one batch and exit, instead of looping. Used by tests.",
        )

    def handle(self, *args, **options):
        if options["once"]:
            self.process_batch()
            return

        self.stdout.write("Notification worker started.")
        while True:
            try:
                self.process_batch()
            except Exception as exc:  # noqa: BLE001 - the worker must not die
                self.stderr.write(f"Worker error, continuing: {exc}")
            time.sleep(settings.NOTIFICATION_POLL_SECONDS)

    def process_batch(self):
        now = timezone.now()
        due = OutboxMessage.objects.filter(
            status=OutboxStatus.PENDING, next_attempt_at__lte=now
        ).order_by("created_at")[:50]

        for message in due:
            self.dispatch(message)

    def dispatch(self, message: OutboxMessage):
        """
        Claim the row, attempt delivery, record the outcome.

        select_for_update(skip_locked=True) means two worker instances can
        run without sending the same message twice.
        """
        with transaction.atomic():
            claimed = (
                OutboxMessage.objects.select_for_update(skip_locked=True)
                .filter(pk=message.pk, status=OutboxStatus.PENDING)
                .first()
            )
            if claimed is None:
                return  # another worker has it

            attempt_number = claimed.attempts + 1
            try:
                send_sms(claimed.recipient_phone, claimed.body)
            except GatewayError as exc:
                self.record_failure(claimed, attempt_number, str(exc))
            else:
                self.record_success(claimed, attempt_number)

    def record_success(self, message: OutboxMessage, attempt_number: int):
        DeliveryAttempt.objects.create(
            message=message, attempt_number=attempt_number, succeeded=True
        )
        message.attempts = attempt_number
        message.status = OutboxStatus.SENT
        message.sent_at = timezone.now()
        message.save(update_fields=["attempts", "status", "sent_at"])

    def record_failure(self, message: OutboxMessage, attempt_number: int, error: str):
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

        # Spread the remaining attempts across the retry window so all
        # three land inside NOTIFICATION_RETRY_WINDOW_MINUTES.
        spacing = settings.NOTIFICATION_RETRY_WINDOW_MINUTES / settings.NOTIFICATION_MAX_ATTEMPTS
        message.next_attempt_at = timezone.now() + timedelta(minutes=spacing)
        message.save(update_fields=["attempts", "next_attempt_at"])
