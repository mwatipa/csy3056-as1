# Clinic Appointment Booking Validator

CSY3056 Development Operations and Software Testing, AS1.

## Proposed system

A small clinic booking system where patients request appointments with a clinician.
The full system (web front end, patient records, notifications) is out of scope.
This repository implements one focused component of it: the **booking validator**.

## Component: booking validator

Given a booking request and the existing bookings, the validator decides whether the
request can be accepted, and if not, why. The planned rules are:

| Rule | Example of a rejection |
| --- | --- |
| Appointment must be within clinic opening hours | Request at 07:30 when the clinic opens at 09:00 |
| Appointment length must be an allowed slot length | A 7 minute appointment |
| Appointment cannot be in the past | A booking dated yesterday |
| No double booking of the same clinician | Overlaps an existing appointment |
| A patient cannot exceed the maximum bookings per day | A fourth booking on the same day |
| Required fields must be present and valid | Missing patient ID |

The rules are deliberately simple so the focus stays on testing, CI/CD and delivery.

## Repository structure

```
src/            Python component
tests/          pytest test suites
Jenkinsfile     Jenkins CI/CD pipeline
Dockerfile      Container image for running the component and its tests
requirements.txt
```

## Branching workflow

- `main` holds working, tested code only.
- Every change is made on a `feature/<name>` branch and merged through a pull request.
- Jenkins builds the code from GitHub and must pass before release packaging.

## Setup and running

Requires Python 3.11+.

```bash
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS / Linux
pip install -r requirements.txt
python -m pytest
```

Docker and Jenkins instructions will be added as the pipeline is built.
