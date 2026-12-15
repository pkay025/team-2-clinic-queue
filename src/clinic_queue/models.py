"""
Queue bounded context.

Owns check-in, ordering, call-next, no-shows and undo. Receives bookings
from Appointments and publishes position changes to Notifications
(SRS section 5).

The Django app is `clinic_queue` rather than `queue` because `queue` is a
Python standard library module.
"""

from django.db import models
from django.utils import timezone

from appointments.models import Appointment, Department


class QueueEntryStatus(models.TextChoices):
    WAITING = "WAITING", "Waiting"
    IN_CONSULTATION = "IN_CONSULTATION", "In consultation"
    COMPLETED = "COMPLETED", "Completed"
    NO_SHOW = "NO_SHOW", "No-show"


class QueueEntryManager(models.Manager):
    def waiting_today(self, department):
        """
        Today's waiting patients in queue order.

        D-09: every entry sorts on one key — appointment time for a booked
        patient, registration time for a walk-in. Patients who are no
        longer waiting hold no position (US-09), which is why this filters
        on WAITING rather than ordering the whole day.
        """
        return self.filter(
            department=department,
            queue_date=timezone.localdate(),
            status=QueueEntryStatus.WAITING,
        ).order_by("sort_key")


class QueueEntry(models.Model):
    """
    One patient's place in one day's queue.

    `appointment` is null for a walk-in: a walk-in has no appointment, which
    is also why a walk-in can never be marked no-show (US-10).
    """

    department = models.ForeignKey(Department, on_delete=models.PROTECT)
    appointment = models.OneToOneField(Appointment, on_delete=models.PROTECT, null=True, blank=True)
    patient_name = models.CharField(max_length=120)
    patient_phone = models.CharField(max_length=20)

    queue_date = models.DateField(db_index=True)
    # D-09 sort key: appointment time, or registration time for a walk-in.
    sort_key = models.DateTimeField()

    status = models.CharField(
        max_length=20, choices=QueueEntryStatus.choices, default=QueueEntryStatus.WAITING
    )
    checked_in_at = models.DateTimeField(default=timezone.now)
    called_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    objects = QueueEntryManager()

    class Meta:
        verbose_name_plural = "queue entries"
        ordering = ["sort_key"]
        indexes = [models.Index(fields=["queue_date", "department", "status"])]

    def __str__(self):
        label = self.appointment.reference if self.appointment_id else "Walk-in"
        return f"{self.patient_name} ({label}) — {self.get_status_display()}"

    @property
    def is_walk_in(self) -> bool:
        return self.appointment_id is None

    @property
    def minutes_waited(self) -> int:
        end = self.called_at or timezone.now()
        return int((end - self.checked_in_at).total_seconds() // 60)
