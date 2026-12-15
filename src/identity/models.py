"""
Identity and Access bounded context.

Owns staff accounts, roles and the audit log. Provides roles and audit
recording to every other context (SRS section 5).
"""

from django.contrib.auth.models import AbstractUser
from django.db import models


class Role(models.TextChoices):
    """The four staff roles. Permissions per the D-05 matrix in docs/SRS.md."""

    RECEPTIONIST = "RECEPTIONIST", "Receptionist"
    NURSE = "NURSE", "Nurse"
    MANAGER = "MANAGER", "Manager"
    ADMINISTRATOR = "ADMINISTRATOR", "Administrator"


class StaffUser(AbstractUser):
    """
    A clinic staff member. Patients are deliberately not users: they are
    identified by booking reference plus phone number (ADR-002).
    """

    staff_id = models.CharField(max_length=16, unique=True)
    role = models.CharField(max_length=20, choices=Role.choices)
    clinic = models.CharField(max_length=120)
    is_suspended = models.BooleanField(default=False)

    class Meta:
        indexes = [models.Index(fields=["staff_id"])]

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.get_role_display()})"


class AuditAction(models.TextChoices):
    VIEWED_RECORD = "VIEWED_RECORD", "Viewed record"
    CHECKED_IN = "CHECKED_IN", "Checked in patient"
    MARKED_NO_SHOW = "MARKED_NO_SHOW", "Marked no-show"
    UNDID_NO_SHOW = "UNDID_NO_SHOW", "Undid no-show"
    CALLED_PATIENT = "CALLED_PATIENT", "Called patient"
    SIGNED_IN = "SIGNED_IN", "Signed in"
    ACCESS_DENIED = "ACCESS_DENIED", "Access denied"
    ACCOUNT_CHANGED = "ACCOUNT_CHANGED", "Account or role changed"


class AuditEntry(models.Model):
    """
    Who did what to which record and when (NFR-05, Act 843).

    Entries are append-only. Nothing in the application updates or deletes
    them; an undone action produces a new entry rather than removing the
    original (D-08).

    Delivery failures do NOT belong here. They go to
    notifications.DeliveryAttempt (D-06).
    """

    actor = models.ForeignKey(StaffUser, on_delete=models.PROTECT, related_name="audit_entries")
    actor_role = models.CharField(max_length=20, choices=Role.choices)
    action = models.CharField(max_length=32, choices=AuditAction.choices)
    record_reference = models.CharField(max_length=32, blank=True)
    detail = models.CharField(max_length=255, blank=True)
    occurred_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        verbose_name_plural = "audit entries"
        ordering = ["-occurred_at"]
        indexes = [models.Index(fields=["-occurred_at", "actor"])]

    def __str__(self):
        return f"{self.actor} {self.get_action_display()} {self.record_reference}".strip()
