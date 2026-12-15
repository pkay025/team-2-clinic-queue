"""
Appointments bounded context.

Owns slots, bookings, cancellation and rescheduling. Supplies booking and
check-in data to the Queue context (SRS section 5).
"""

import secrets

from django.db import models


def generate_booking_reference() -> str:
    """
    A random, non-sequential reference (ADR-002 mitigation). Sequential
    references would let one patient guess a neighbour's.
    """
    return f"ADC-{secrets.randbelow(9000) + 1000}"


class Department(models.Model):
    name = models.CharField(max_length=120, unique=True)
    slot_minutes = models.PositiveSmallIntegerField(default=30)
    opens_at = models.TimeField()
    closes_at = models.TimeField()
    # D-01: overrides settings.NO_SHOW_GRACE_MINUTES for this department.
    no_show_grace_minutes = models.PositiveSmallIntegerField(null=True, blank=True)

    def __str__(self):
        return self.name


class AppointmentStatus(models.TextChoices):
    BOOKED = "BOOKED", "Booked"
    CHECKED_IN = "CHECKED_IN", "Checked in"
    COMPLETED = "COMPLETED", "Completed"
    CANCELLED = "CANCELLED", "Cancelled"
    NO_SHOW = "NO_SHOW", "No-show"


class Appointment(models.Model):
    """
    A booked slot. The unique constraint on (department, scheduled_for) is
    what makes US-01's double-booking failure path work: the second
    concurrent booking fails at the database, not in application logic.
    """

    reference = models.CharField(max_length=16, unique=True, default=generate_booking_reference)
    department = models.ForeignKey(Department, on_delete=models.PROTECT)
    patient_name = models.CharField(max_length=120)
    patient_phone = models.CharField(max_length=20)
    scheduled_for = models.DateTimeField()
    status = models.CharField(
        max_length=16, choices=AppointmentStatus.choices, default=AppointmentStatus.BOOKED
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["department", "scheduled_for"],
                condition=models.Q(status__in=["BOOKED", "CHECKED_IN"]),
                name="one_live_appointment_per_slot",
            )
        ]
        indexes = [
            models.Index(fields=["scheduled_for"]),
            models.Index(fields=["patient_phone"]),
        ]

    def __str__(self):
        return f"{self.reference} — {self.patient_name} at {self.scheduled_for:%d %b %H:%M}"


class AppointmentChange(models.Model):
    """
    History of reschedules. The reference is unchanged by a reschedule
    (D-07), so the trail lives here rather than in a new appointment row.
    """

    appointment = models.ForeignKey(Appointment, on_delete=models.CASCADE, related_name="changes")
    previous_scheduled_for = models.DateTimeField()
    new_scheduled_for = models.DateTimeField()
    changed_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return (
            f"{self.appointment.reference}: "
            f"{self.previous_scheduled_for:%d %b %H:%M} to "
            f"{self.new_scheduled_for:%d %b %H:%M}"
        )
