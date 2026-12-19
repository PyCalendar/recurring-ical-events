"""A VTODO with only DUE must not gain a DTSTART when queried.

See https://github.com/PyCalendar/recurring-ical-events/issues/323
"""

from datetime import date, datetime, timezone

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
