"""
Notifications bounded context.

Implements the transactional outbox from ADR-003. A queue change and the
outbox row it produces commit together or not at all, so a crash between
them cannot lose a notification or send a phantom one.

Nothing in this module calls the gateway. The worker does
(notifications/management/commands/dispatch_notifications.py), which is
what keeps the gateway off the request path and makes NFR-06 structural.
"""

from django.db import models
from django.utils import timezone


class MessageType(models.TextChoices):
    BOOKING_CONFIRMED = "BOOKING_CONFIRMED", "Booking confirmed"
    CHECK_IN_CONFIRMED = "CHECK_IN_CONFIRMED", "Check-in confirmed"
    POSITION_CHANGED = "POSITION_CHANGED", "Queue position changed"
    TURN_NEAR = "TURN_NEAR", "Turn is near"
    CANCELLATION = "CANCELLATION", "Cancellation confirmed"


class OutboxStatus(models.TextChoices):
    PENDING = "PENDING", "Pending"
    SENT = "SENT", "Sent"
    FAILED = "FAILED", "Failed after retries"


class OutboxMessage(models.Model):
    """
    A message owed to a patient. Written inside the same transaction as the
    queue change that caused it.
    """

    recipient_phone = models.CharField(max_length=20)
    message_type = models.CharField(max_length=32, choices=MessageType.choices)
    body = models.TextField()
    # The queue event that produced this message, for tracing.
    triggered_by = models.CharField(max_length=120, blank=True)

    status = models.CharField(
        max_length=12, choices=OutboxStatus.choices, default=OutboxStatus.PENDING
    )
    attempts = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    next_attempt_at = models.DateTimeField(default=timezone.now)
    sent_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["created_at"]
        indexes = [models.Index(fields=["status", "next_attempt_at"])]

    def __str__(self):
        return f"{self.get_message_type_display()} to {self.recipient_phone} ({self.status})"


class DeliveryAttempt(models.Model):
    """
    One attempt to hand a message to the gateway.

    D-06: this is the notification log, deliberately separate from
    identity.AuditEntry. The audit log answers who accessed patient data,
    which is an Act 843 question; gateway timeouts would only make it
    harder to review.
    """

    message = models.ForeignKey(
        OutboxMessage, on_delete=models.CASCADE, related_name="delivery_attempts"
    )
    attempt_number = models.PositiveSmallIntegerField()
    attempted_at = models.DateTimeField(auto_now_add=True)
    succeeded = models.BooleanField()
    gateway_error = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["message", "attempt_number"]

    def __str__(self):
        outcome = "ok" if self.succeeded else f"failed: {self.gateway_error}"
        return f"attempt {self.attempt_number} — {outcome}"
