"""A VTODO with only DUE must not gain a DTSTART when queried.

See https://github.com/PyCalendar/recurring-ical-events/issues/323
"""

from datetime import date, datetime, timezone

import pytest
from icalendar import Calendar, Todo

import recurring_ical_events


def test_due_only_todo_keeps_no_dtstart():
    todo = Todo()
    todo.add("UID", "due-only")
    todo.add("DTSTAMP", datetime(2026, 1, 1, tzinfo=timezone.utc))
    todo.add("DUE", date(2026, 1, 8))
    calendar = Calendar()
    calendar.add_component(todo)

    query = recurring_ical_events.of(calendar, components=["VTODO"])
    (occurrence,) = query.between(date(2026, 1, 7), date(2026, 1, 10))

    assert "DTSTART" not in occurrence
    assert occurrence["DUE"].dt == date(2026, 1, 8)


def _due_only_todo_with_alarm(related):
    from datetime import timedelta

    from icalendar import Alarm
    from icalendar.prop import vDuration

    todo = Todo()
    todo.add("UID", "due-only-alarm")
    todo.add("DTSTAMP", datetime(2026, 1, 1, tzinfo=timezone.utc))
    todo.add("DUE", datetime(2026, 1, 8, 10, 0, tzinfo=timezone.utc))
    alarm = Alarm()
    alarm.add("ACTION", "DISPLAY")
    alarm.add("DESCRIPTION", "reminder")
    alarm["TRIGGER"] = vDuration(timedelta(minutes=-30))
    if related is not None:
        alarm["TRIGGER"].params["RELATED"] = related
    todo.add_component(alarm)
    calendar = Calendar()
    calendar.add_component(todo)
    return calendar


def _occurrence(calendar):
    query = recurring_ical_events.of(calendar, components=["VTODO"])
    (occurrence,) = query.between(
        datetime(2026, 1, 7, tzinfo=timezone.utc),
        datetime(2026, 1, 10, tzinfo=timezone.utc),
    )
    return occurrence


def test_due_only_todo_alarm_trigger_becomes_absolute():
    # Without DTSTART, a relative TRIGGER has nothing to relate to;
    # the alarm instant (DUE - 30min) must be preserved absolutely.
    occurrence = _occurrence(_due_only_todo_with_alarm(None))
    assert "DTSTART" not in occurrence
    (alarm,) = occurrence.walk("VALARM")
    assert alarm.decoded("TRIGGER") == datetime(
        2026, 1, 8, 9, 30, tzinfo=timezone.utc
    )


def test_due_only_todo_alarm_related_end_becomes_absolute():
    occurrence = _occurrence(_due_only_todo_with_alarm("END"))
    assert "DTSTART" not in occurrence
    (alarm,) = occurrence.walk("VALARM")
    assert alarm.decoded("TRIGGER") == datetime(
        2026, 1, 8, 9, 30, tzinfo=timezone.utc
    )


def test_due_only_todo_source_alarm_is_not_modified():
    calendar = _due_only_todo_with_alarm("END")
    _occurrence(calendar)
    (alarm,) = calendar.walk("VALARM")
    from datetime import timedelta

    assert alarm["TRIGGER"].dt == timedelta(minutes=-30)
    assert alarm["TRIGGER"].params["RELATED"] == "END"


def test_due_only_todo_alarm_trigger_is_utc_without_tzid():
    # RFC 5545 section 3.8.6.3: an absolute TRIGGER DATE-TIME must be
    # in UTC, without a TZID parameter. DUE 10:00 Europe/Berlin
    # (UTC+1 in January) minus 30 minutes is 08:30 UTC.
    ics = (
        b"BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//test//EN\r\n"
        b"BEGIN:VTODO\r\nUID:berlin-due\r\nDTSTAMP:20260101T000000Z\r\n"
        b"DUE;TZID=Europe/Berlin:20260108T100000\r\n"
        b"BEGIN:VALARM\r\nACTION:DISPLAY\r\nDESCRIPTION:reminder\r\n"
        b"TRIGGER;RELATED=END:-PT30M\r\nEND:VALARM\r\n"
        b"END:VTODO\r\nEND:VCALENDAR\r\n"
    )
    calendar = Calendar.from_ical(ics)
    occurrence = _occurrence(calendar)
    assert "DTSTART" not in occurrence
    (alarm,) = occurrence.walk("VALARM")
    assert alarm.decoded("TRIGGER") == datetime(
        2026, 1, 8, 8, 30, tzinfo=timezone.utc
    )
    trigger_line = next(
        line
        for line in occurrence.to_ical().decode().splitlines()
        if line.startswith("TRIGGER")
    )
    assert trigger_line == "TRIGGER;VALUE=DATE-TIME:20260108T083000Z"


@pytest.mark.parametrize(
    "due",
    [
        "DUE;VALUE=DATE:20260108",
        "DUE:20260108T100000",
    ],
)
def test_due_only_todo_alarm_trigger_stays_relative_without_timezone(due):
    ics = (
        b"BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//test//EN\r\n"
        b"BEGIN:VTODO\r\nUID:due-only-floating\r\n"
        b"DTSTAMP:20260101T000000Z\r\n" + due.encode() + b"\r\n"
        b"BEGIN:VALARM\r\nACTION:DISPLAY\r\nDESCRIPTION:reminder\r\n"
        b"TRIGGER;RELATED=END:-PT30M\r\nEND:VALARM\r\n"
        b"END:VTODO\r\nEND:VCALENDAR\r\n"
    )
    calendar = Calendar.from_ical(ics)
    query = recurring_ical_events.of(calendar, components=["VTODO"])
    (occurrence,) = query.between(date(2026, 1, 7), date(2026, 1, 10))
    assert "DTSTART" not in occurrence
    trigger_line = next(
        line
        for line in occurrence.to_ical().decode().splitlines()
        if line.startswith("TRIGGER")
    )
    assert trigger_line == "TRIGGER;RELATED=END:-PT30M"
