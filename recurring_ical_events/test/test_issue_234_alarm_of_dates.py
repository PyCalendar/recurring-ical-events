"""Alarms of components which start on a date.

See https://github.com/niccokunzmann/python-recurring-ical-events/issues/234
"""

from datetime import datetime

import pytest
from icalendar import Calendar

from recurring_ical_events import of

CALENDAR = """BEGIN:VCALENDAR
VERSION:2.0
BEGIN:VEVENT
UID:all-day
DTSTART;VALUE=DATE:20250110
BEGIN:VALARM
ACTION:DISPLAY
DESCRIPTION:Reminder
{trigger}
END:VALARM
END:VEVENT
END:VCALENDAR
"""


TODO_CALENDAR = """BEGIN:VCALENDAR
VERSION:2.0
BEGIN:VTODO
UID:all-day-todo
DTSTART;VALUE=DATE:20250110
DUE;VALUE=DATE:20250112
BEGIN:VALARM
ACTION:DISPLAY
DESCRIPTION:Reminder
TRIGGER;RELATED=END:PT1H
END:VALARM
END:VTODO
END:VCALENDAR
"""


@pytest.mark.parametrize(
    ("trigger", "time"),
    [
        ("TRIGGER:-PT1H", datetime(2025, 1, 9, 23)),
        ("TRIGGER:-P1D", datetime(2025, 1, 9)),
        ("TRIGGER:PT9H", datetime(2025, 1, 10, 9)),
        ("TRIGGER;RELATED=END:PT1H", datetime(2025, 1, 11, 1)),
    ],
)
def test_alarm_is_relative_to_midnight(trigger, time):
    """The alarm of a whole day event is computed from the start of the day."""
    calendar = Calendar.from_ical(CALENDAR.format(trigger=trigger))

    events = of(calendar, components=["VALARM"]).between((2025, 1, 1), (2025, 2, 1))

    assert [event.walk("VALARM")[0].TRIGGER for event in events] == [time]


def test_todo_alarm_is_relative_to_date_valued_due():
    """A VTODO with a DATE due time triggers relative to its due day's midnight."""
    calendar = Calendar.from_ical(TODO_CALENDAR)
    alarms = of(calendar, components=["VALARM"]).between((2025, 1, 1), (2025, 2, 1))

    assert [alarm.walk("VALARM")[0].TRIGGER for alarm in alarms] == [
        datetime(2025, 1, 12, 1)
    ]
