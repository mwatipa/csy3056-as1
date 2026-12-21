# Defect log

## DEFECT-001: appointments ending exactly at closing time were rejected

| | |
| --- | --- |
| Found by | `tests/unit/test_booking_validator.py::TestBoundaries::test_booking_ending_exactly_at_closing_time_is_accepted` |
| Type | Boundary (off-by-one) |
| Requirement | A booking is allowed if it finishes by 17:00 |
| Commit with defect | "Implement booking validator rules" |

**What happened.** The boundary test for a 16:45 booking of 15 minutes failed
the first time the tests were run against the implementation:

```
FAILED tests/unit/test_booking_validator.py::TestBoundaries::test_booking_ending_exactly_at_closing_time_is_accepted
========================= 1 failed, 39 passed =========================
```

**Cause.** `_is_within_opening_hours` compared the end time with
`end_minutes < closes`. An appointment that ends at exactly 17:00 is inside
opening hours, so the comparison must include the closing minute.

**Fix.** Changed the comparison to `end_minutes <= closes`.

**Regression protection.** Added
`tests/regression/test_defect_001_closing_time.py`, which checks every
allowed length (15, 30 and 60 minutes) ending exactly at 17:00.
