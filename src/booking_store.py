"""In-memory store of accepted bookings.

The store is the part of the system that keeps state. Every new booking goes
through ``validate_booking`` first, so the store can only ever hold bookings
that passed the clinic rules. A real system would use a database instead.
"""
from src.booking_validator import validate_booking


class BookingStore:
    def __init__(self, today=None):
        # today is passed through to the validator so tests are repeatable.
        self._bookings = []
        self._today = today

    def book(self, request):
        """Validate a request and save it if accepted. Returns the ValidationResult."""
        result = validate_booking(request, self._bookings, today=self._today)
        if result.accepted:
            self._bookings.append(request)
        return result

    def cancel(self, request):
        """Remove a booking. Returns True if it was found."""
        if request in self._bookings:
            self._bookings.remove(request)
            return True
        return False

    def bookings_for_clinician(self, clinician_id, booking_date):
        return sorted(
            (b for b in self._bookings
             if b.clinician_id == clinician_id and b.booking_date == booking_date),
            key=lambda b: b.start_time,
        )

    def __len__(self):
        return len(self._bookings)
