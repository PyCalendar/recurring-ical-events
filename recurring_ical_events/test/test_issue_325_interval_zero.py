"""A rule with INTERVAL=0 made dateutil loop forever.

RFC 5545 only allows a positive interval. A rule with INTERVAL=0 is
expanded as if the interval were 1, the default.

See https://github.com/PyCalendar/recurring-ical-events/issues/325
"""

import pytest

from recurring_ical_events.constants import ZERO_RRULE_INTERVAL_REGEX


def test_weekly_occurrences_are_returned(calendars):
    """The events repeat every week instead of hanging."""
    events = calendars.issue_325_interval_zero.between((2026, 12, 20), (2026, 12, 27))
    assert sorted(str(event["DTSTART"].dt) for event in events) == [
        "2026-12-24 20:00:00+00:00",
        "2026-12-25 08:00:00+00:00",
    ]


def test_until_is_kept(calendars):
    """The event with UNTIL stops, only the one without an end continues."""
    events = calendars.issue_325_interval_zero.between((2027, 1, 1), (2027, 2, 1))
    assert [str(event["DTSTART"].dt) for event in events] == [
        "2027-01-07 20:00:00+00:00",
        "2027-01-14 20:00:00+00:00",
        "2027-01-21 20:00:00+00:00",
        "2027-01-28 20:00:00+00:00",
    ]


def test_count_is_kept(calendars):
    """With COUNT, which did not hang, all occurrences are returned, not only the first."""
    events = calendars.issue_325_interval_zero.between((2026, 11, 1), (2026, 12, 1))
    assert sorted(
        str(event["DTSTART"].dt)
        for event in events
        if event["UID"] == "interval-zero-count"
    ) == [
        "2026-11-02 10:00:00+00:00",
        "2026-11-09 10:00:00+00:00",
        "2026-11-16 10:00:00+00:00",
        "2026-11-23 10:00:00+00:00",
        "2026-11-30 10:00:00+00:00",
    ]


@pytest.mark.parametrize(
    ("rule", "expected"),
    [
        ("FREQ=WEEKLY;INTERVAL=0", "FREQ=WEEKLY"),
        ("FREQ=WEEKLY;INTERVAL=00", "FREQ=WEEKLY"),
        ("FREQ=WEEKLY;INTERVAL=0;BYDAY=TH", "FREQ=WEEKLY;BYDAY=TH"),
        (
            "FREQ=WEEKLY;UNTIL=20270101T000000Z;INTERVAL=0",
            "FREQ=WEEKLY;UNTIL=20270101T000000Z",
        ),
        ("FREQ=WEEKLY;INTERVAL=1", "FREQ=WEEKLY;INTERVAL=1"),
        ("FREQ=WEEKLY;INTERVAL=10", "FREQ=WEEKLY;INTERVAL=10"),
        ("FREQ=WEEKLY;INTERVAL=01", "FREQ=WEEKLY;INTERVAL=01"),
    ],
)
def test_zero_interval_is_removed(rule, expected):
    """Only an interval of 0 is removed, with its separator."""
    assert ZERO_RRULE_INTERVAL_REGEX.sub("", rule) == expected
