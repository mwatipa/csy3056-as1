"""Booking validator for a small clinic appointment system.

The validator decides whether a booking request can be accepted, given the
bookings that already exist. It does not store anything itself: see
``booking_store.py`` for that. Rules are checked in a fixed order and the
first rule that fails is reported, so every rejection has exactly one reason.
"""
from dataclasses import dataclass
from datetime import date, time
from enum import Enum
import logging

logger = logging.getLogger(__name__)

# Clinic rules. Kept as constants so they are easy to find and change.
OPENING_TIME = time(9, 0)
CLOSING_TIME = time(17, 0)
ALLOWED_DURATIONS = (15, 30, 60)  # minutes
MAX_BOOKINGS_PER_PATIENT_PER_DAY = 3


class RejectionReason(Enum):
    """Why a booking was rejected. The value is a message for the user."""

    INVALID_FIELD = "A required field is missing or has the wrong type"
    INVALID_DURATION = "Appointment length must be 15, 30 or 60 minutes"
    DATE_IN_PAST = "Appointments cannot be booked in the past"
    OUTSIDE_OPENING_HOURS = "Appointment must be within opening hours (09:00-17:00)"
    CLINICIAN_DOUBLE_BOOKED = "The clinician already has an appointment at that time"
    PATIENT_DAILY_LIMIT = "The patient already has the maximum bookings for that day"


@dataclass(frozen=True)
class BookingRequest:
    """One appointment, either requested or already booked."""

    patient_id: str
    clinician_id: str
    booking_date: date
    start_time: time
    duration_minutes: int

    @property
    def start_minutes(self):
        """Start time as minutes after midnight, which makes comparisons simple."""
        return _to_minutes(self.start_time)

    @property
    def end_minutes(self):
        return self.start_minutes + self.duration_minutes


@dataclass(frozen=True)
class ValidationResult:
    accepted: bool
    reason: RejectionReason = None

    @property
    def message(self):
        return "Booking accepted" if self.accepted else self.reason.value


def _to_minutes(t):
    return t.hour * 60 + t.minute


def _is_non_blank_text(value):
    return isinstance(value, str) and value.strip() != ""


def _has_valid_fields(request):
    return (
        _is_non_blank_text(request.patient_id)
        and _is_non_blank_text(request.clinician_id)
        and isinstance(request.booking_date, date)
        and isinstance(request.start_time, time)
        # bool is a subclass of int, so True would otherwise count as 1 minute.
        and isinstance(request.duration_minutes, int)
        and not isinstance(request.duration_minutes, bool)
    )


def _is_within_opening_hours(request):
    opens = _to_minutes(OPENING_TIME)
    closes = _to_minutes(CLOSING_TIME)
    return request.start_minutes >= opens and request.end_minutes <= closes


def _overlaps(a, b):
    """Two bookings overlap if each one starts before the other ends."""
    return a.start_minutes < b.end_minutes and b.start_minutes < a.end_minutes


def _clinician_is_free(request, existing):
    return not any(
        b.clinician_id == request.clinician_id
        and b.booking_date == request.booking_date
        and _overlaps(request, b)
        for b in existing
    )


def _patient_bookings_on_day(request, existing):
    return sum(
        1
        for b in existing
        if b.patient_id == request.patient_id and b.booking_date == request.booking_date
    )


def validate_booking(request, existing_bookings=None, today=None):
    """Check a booking request against the clinic rules.

    Args:
        request: the BookingRequest to check.
        existing_bookings: bookings already accepted (a list, or None for none).
        today: the current date. Passed in so tests are repeatable; defaults
            to the real date.

    Returns:
        A ValidationResult saying whether the booking is accepted, and if not, why.
    """
    existing = existing_bookings or []
    today = today or date.today()

    if not _has_valid_fields(request):
        reason = RejectionReason.INVALID_FIELD
    elif request.duration_minutes not in ALLOWED_DURATIONS:
        reason = RejectionReason.INVALID_DURATION
    elif request.booking_date < today:
        reason = RejectionReason.DATE_IN_PAST
    elif not _is_within_opening_hours(request):
        reason = RejectionReason.OUTSIDE_OPENING_HOURS
    elif not _clinician_is_free(request, existing):
        reason = RejectionReason.CLINICIAN_DOUBLE_BOOKED
    elif _patient_bookings_on_day(request, existing) >= MAX_BOOKINGS_PER_PATIENT_PER_DAY:
        reason = RejectionReason.PATIENT_DAILY_LIMIT
    else:
        logger.info("Booking accepted: patient=%s clinician=%s date=%s start=%s",
                    request.patient_id, request.clinician_id,
                    request.booking_date, request.start_time)
        return ValidationResult(accepted=True)

    # Patient IDs are logged as given; the repo uses made-up IDs only.
    logger.warning("Booking rejected (%s): patient=%s clinician=%s",
                   reason.name, request.patient_id, request.clinician_id)
    return ValidationResult(accepted=False, reason=reason)
