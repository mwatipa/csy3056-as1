"""Command-line demo of the booking validator.

Runs a short, fixed set of booking requests through the store and prints the
result of each, so the component can be shown working (for example inside
the Docker container). All patient IDs are made up.

    python -m src.main
"""
from datetime import date, time
import logging

from src.booking_store import BookingStore
from src.booking_validator import BookingRequest

DEMO_DAY = date(2027, 1, 11)

DEMO_REQUESTS = [
    BookingRequest("P001", "DR-SMITH", DEMO_DAY, time(9, 0), 30),
    BookingRequest("P002", "DR-SMITH", DEMO_DAY, time(9, 15), 30),   # overlaps P001
    BookingRequest("P002", "DR-SMITH", DEMO_DAY, time(9, 30), 30),   # back to back
    BookingRequest("P003", "DR-SMITH", DEMO_DAY, time(8, 30), 15),   # before opening
    BookingRequest("P004", "DR-JONES", DEMO_DAY, time(16, 45), 15),  # ends at closing
    BookingRequest("P005", "DR-JONES", DEMO_DAY, time(11, 0), 45),   # bad length
]


def run_demo():
    store = BookingStore(today=date(2027, 1, 10))
    for request in DEMO_REQUESTS:
        result = store.book(request)
        status = "ACCEPTED" if result.accepted else "REJECTED"
        print(f"{status:8} {request.patient_id} {request.clinician_id} "
              f"{request.start_time:%H:%M} {request.duration_minutes}min  {result.message}")
    print(f"\n{len(store)} of {len(DEMO_REQUESTS)} requests booked.")
    return store


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    run_demo()
