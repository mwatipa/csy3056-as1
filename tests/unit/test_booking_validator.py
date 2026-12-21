"""Unit tests for the booking validator.

Tests are grouped by the kind of behaviour they check: normal behaviour,
boundaries, invalid input, and edge cases. A fixed "today" is passed in so
the results never depend on the date the tests are run.
"""
from datetime import date, time

import pytest

from src.booking_validator import (
    BookingRequest,
    RejectionReason,
    validate_booking,
)

pytestmark = pytest.mark.unit

TODAY = date(2027, 1, 10)
TOMORROW = date(2027, 1, 11)


def make_request(**overrides):
    """Build a valid request, replacing any fields given as keyword arguments."""
    fields = {
        "patient_id": "P001",
        "clinician_id": "DR-SMITH",
        "booking_date": TOMORROW,
        "start_time": time(10, 0),
        "duration_minutes": 30,
    }
    fields.update(overrides)
    return BookingRequest(**fields)


def validate(request, existing=None):
    return validate_booking(request, existing or [], today=TODAY)


# ---------------------------------------------------------------- normal

class TestNormalBehaviour:
    def test_valid_booking_is_accepted(self):
        result = validate(make_request())
        assert result.accepted is True
        assert result.reason is None

    @pytest.mark.parametrize("minutes", [15, 30, 60])
    def test_each_allowed_duration_is_accepted(self, minutes):
        assert validate(make_request(duration_minutes=minutes)).accepted

    def test_booking_alongside_non_overlapping_booking_is_accepted(self):
        existing = [make_request(start_time=time(14, 0))]
        assert validate(make_request(), existing).accepted


# ---------------------------------------------------------------- boundaries

class TestBoundaries:
    def test_start_exactly_at_opening_time_is_accepted(self):
        assert validate(make_request(start_time=time(9, 0))).accepted

    def test_start_one_minute_before_opening_is_rejected(self):
        result = validate(make_request(start_time=time(8, 59)))
        assert result.reason is RejectionReason.OUTSIDE_OPENING_HOURS

    def test_booking_ending_exactly_at_closing_time_is_accepted(self):
        # 16:45 + 15 minutes ends at 17:00, which is still inside opening hours.
        request = make_request(start_time=time(16, 45), duration_minutes=15)
        assert validate(request).accepted

    def test_booking_ending_after_closing_time_is_rejected(self):
        request = make_request(start_time=time(16, 45), duration_minutes=30)
        result = validate(request)
        assert result.reason is RejectionReason.OUTSIDE_OPENING_HOURS

    def test_start_exactly_at_closing_time_is_rejected(self):
        result = validate(make_request(start_time=time(17, 0), duration_minutes=15))
        assert result.reason is RejectionReason.OUTSIDE_OPENING_HOURS

    def test_booking_for_today_is_accepted(self):
        assert validate(make_request(booking_date=TODAY)).accepted

    def test_booking_for_yesterday_is_rejected(self):
        result = validate(make_request(booking_date=date(2027, 1, 9)))
        assert result.reason is RejectionReason.DATE_IN_PAST

    def test_back_to_back_booking_is_accepted(self):
        # Existing 10:00-10:30, new one starts exactly when it ends.
        existing = [make_request(patient_id="P002")]
        assert validate(make_request(start_time=time(10, 30)), existing).accepted

    def test_booking_overlapping_by_one_minute_is_rejected(self):
        existing = [make_request(patient_id="P002")]
        result = validate(make_request(start_time=time(10, 29)), existing)
        assert result.reason is RejectionReason.CLINICIAN_DOUBLE_BOOKED

    def test_patient_third_booking_of_the_day_is_accepted(self):
        existing = [
            make_request(clinician_id="DR-A", start_time=time(9, 0)),
            make_request(clinician_id="DR-B", start_time=time(11, 0)),
        ]
        assert validate(make_request(start_time=time(13, 0)), existing).accepted

    def test_patient_fourth_booking_of_the_day_is_rejected(self):
        existing = [
            make_request(clinician_id="DR-A", start_time=time(9, 0)),
            make_request(clinician_id="DR-B", start_time=time(11, 0)),
            make_request(clinician_id="DR-C", start_time=time(12, 0)),
        ]
        result = validate(make_request(start_time=time(14, 0)), existing)
        assert result.reason is RejectionReason.PATIENT_DAILY_LIMIT


# ---------------------------------------------------------------- invalid input

class TestInvalidInput:
    @pytest.mark.parametrize("patient_id", ["", "   ", None, 123])
    def test_missing_or_invalid_patient_id_is_rejected(self, patient_id):
        result = validate(make_request(patient_id=patient_id))
        assert result.reason is RejectionReason.INVALID_FIELD

    @pytest.mark.parametrize("clinician_id", ["", None])
    def test_missing_clinician_is_rejected(self, clinician_id):
        result = validate(make_request(clinician_id=clinician_id))
        assert result.reason is RejectionReason.INVALID_FIELD

    def test_date_given_as_text_is_rejected(self):
        result = validate(make_request(booking_date="2027-01-11"))
        assert result.reason is RejectionReason.INVALID_FIELD

    def test_start_time_given_as_text_is_rejected(self):
        result = validate(make_request(start_time="10:00"))
        assert result.reason is RejectionReason.INVALID_FIELD

    @pytest.mark.parametrize("minutes", [0, -15, 7, 45, 90])
    def test_duration_not_in_allowed_list_is_rejected(self, minutes):
        result = validate(make_request(duration_minutes=minutes))
        assert result.reason is RejectionReason.INVALID_DURATION

    @pytest.mark.parametrize("minutes", ["30", 30.0, True, None])
    def test_duration_of_wrong_type_is_rejected(self, minutes):
        # True is an int in Python, so it needs an explicit check.
        result = validate(make_request(duration_minutes=minutes))
        assert result.reason is RejectionReason.INVALID_FIELD


# ---------------------------------------------------------------- edge cases

class TestEdgeCases:
    def test_overlap_with_a_different_clinician_is_allowed(self):
        existing = [make_request(patient_id="P002", clinician_id="DR-JONES")]
        assert validate(make_request(), existing).accepted

    def test_same_time_on_a_different_day_is_allowed(self):
        existing = [make_request(patient_id="P002", booking_date=date(2027, 1, 12))]
        assert validate(make_request(), existing).accepted

    def test_existing_bookings_can_be_none(self):
        assert validate_booking(make_request(), None, today=TODAY).accepted

    def test_daily_limit_ignores_other_patients_and_other_days(self):
        existing = [
            make_request(patient_id="P002", clinician_id="DR-A", start_time=time(9, 0)),
            make_request(patient_id="P003", clinician_id="DR-B", start_time=time(9, 0)),
            make_request(booking_date=date(2027, 1, 12), start_time=time(9, 0)),
            make_request(booking_date=date(2027, 1, 12), start_time=time(11, 0)),
            make_request(booking_date=date(2027, 1, 12), start_time=time(13, 0)),
        ]
        assert validate(make_request(), existing).accepted

    def test_new_booking_fully_containing_an_existing_one_is_rejected(self):
        existing = [make_request(patient_id="P002", start_time=time(10, 15), duration_minutes=15)]
        result = validate(make_request(duration_minutes=60), existing)
        assert result.reason is RejectionReason.CLINICIAN_DOUBLE_BOOKED

    def test_first_failing_rule_is_reported(self):
        # Invalid field and past date at once: field checks run first.
        request = make_request(patient_id="", booking_date=date(2020, 1, 1))
        assert validate(request).reason is RejectionReason.INVALID_FIELD

    def test_result_carries_a_readable_message(self):
        result = validate(make_request(start_time=time(7, 0)))
        assert "opening hours" in result.message.lower()
