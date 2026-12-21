"""Regression tests for DEFECT-001 (see docs/defects.md).

The opening-hours check used ``end < closing`` instead of ``end <= closing``,
so any appointment finishing exactly at 17:00 was wrongly rejected. These
tests cover every allowed length that ends exactly at closing time so the
bug cannot come back for one length and go unnoticed.
"""
from datetime import date, time

import pytest

from src.booking_validator import BookingRequest, validate_booking

pytestmark = pytest.mark.regression


@pytest.mark.parametrize(
    "start, minutes",
    [(time(16, 45), 15), (time(16, 30), 30), (time(16, 0), 60)],
)
def test_appointment_ending_exactly_at_closing_is_accepted(start, minutes):
    request = BookingRequest("P001", "DR-SMITH", date(2027, 1, 11), start, minutes)
    assert validate_booking(request, [], today=date(2027, 1, 10)).accepted
