"""Integration tests: the booking store and validator working together.

Unit tests pass existing bookings in by hand. These tests instead build up
state through the store, the way the real system would, to check that the
rules still hold as bookings accumulate and are cancelled.
"""
from datetime import date, time
import logging

import pytest

from src.booking_store import BookingStore
from src.booking_validator import BookingRequest, RejectionReason
from src.main import run_demo

pytestmark = pytest.mark.integration

DAY = date(2027, 1, 11)


@pytest.fixture
def store():
    return BookingStore(today=date(2027, 1, 10))


def booking(patient, clinician, start, minutes=30, day=DAY):
    return BookingRequest(patient, clinician, day, start, minutes)


def test_accepted_booking_is_stored(store):
    assert store.book(booking("P001", "DR-A", time(9, 0))).accepted
    assert len(store) == 1


def test_rejected_booking_is_not_stored(store):
    store.book(booking("P001", "DR-A", time(8, 0)))
    assert len(store) == 0


def test_second_overlapping_booking_is_blocked_by_the_first(store):
    store.book(booking("P001", "DR-A", time(10, 0)))
    result = store.book(booking("P002", "DR-A", time(10, 15)))
    assert result.reason is RejectionReason.CLINICIAN_DOUBLE_BOOKED
    assert len(store) == 1


def test_clinician_day_can_be_filled_back_to_back(store):
    # 09:00 to 17:00 in 60 minute slots, each for a different patient.
    for hour in range(9, 17):
        assert store.book(booking(f"P{hour:03}", "DR-A", time(hour, 0), 60)).accepted
    assert len(store) == 8
    # The day is now full.
    assert not store.book(booking("P999", "DR-A", time(12, 0), 15)).accepted


def test_daily_limit_applies_across_clinicians(store):
    for clinician, hour in [("DR-A", 9), ("DR-B", 10), ("DR-C", 11)]:
        assert store.book(booking("P001", clinician, time(hour, 0))).accepted
    result = store.book(booking("P001", "DR-D", time(14, 0)))
    assert result.reason is RejectionReason.PATIENT_DAILY_LIMIT


def test_cancelling_frees_the_slot(store):
    first = booking("P001", "DR-A", time(10, 0))
    store.book(first)
    assert store.cancel(first) is True
    assert store.book(booking("P002", "DR-A", time(10, 0))).accepted


def test_cancelling_unknown_booking_returns_false(store):
    assert store.cancel(booking("P001", "DR-A", time(10, 0))) is False


def test_clinician_schedule_is_returned_in_time_order(store):
    store.book(booking("P001", "DR-A", time(14, 0)))
    store.book(booking("P002", "DR-A", time(9, 0)))
    store.book(booking("P003", "DR-B", time(11, 0)))
    schedule = store.bookings_for_clinician("DR-A", DAY)
    assert [b.start_time for b in schedule] == [time(9, 0), time(14, 0)]


def test_every_decision_is_logged(store, caplog):
    with caplog.at_level(logging.INFO, logger="src.booking_validator"):
        store.book(booking("P001", "DR-A", time(9, 0)))
        store.book(booking("P002", "DR-A", time(9, 0)))
    levels = [r.levelname for r in caplog.records]
    assert levels == ["INFO", "WARNING"]
    assert "CLINICIAN_DOUBLE_BOOKED" in caplog.records[1].getMessage()


def test_demo_runs_end_to_end(capsys):
    store = run_demo()
    output = capsys.readouterr().out
    assert len(store) == 3
    assert "3 of 6 requests booked." in output
