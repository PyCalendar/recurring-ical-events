from datetime import date, datetime, timedelta

import pytest
from icalendar import Calendar, Todo

import recurring_ical_events


@pytest.mark.parametrize("start", [date(2026, 1, 1), datetime(2026, 1, 1, 9)])
@pytest.mark.parametrize("duration", [None, timedelta(days=1)])
def test_recurring_todo_without_due(start, duration):
    todo = Todo()
    todo.add("UID", "task")
    todo.add("DTSTART", start)
    todo.add("RRULE", {"FREQ": "DAILY", "COUNT": 3})
    if duration is not None:
        todo.add("DURATION", duration)
    calendar = Calendar()
    calendar.add_component(todo)

    query = recurring_ical_events.of(calendar, components=["VTODO"])
    (occurrence,) = query.at(start + timedelta(days=1))
    assert occurrence["DTSTART"].dt == start + timedelta(days=1)
    assert "DUE" not in occurrence
    if duration is None:
        assert "DURATION" not in occurrence
    else:
        assert occurrence["DURATION"].dt == duration


@pytest.mark.parametrize("end_property", [None, "DURATION", "DUE"])
def test_todo_rdate_period_overrides_the_duration(end_property):
    start = datetime(2026, 1, 1, 9)
    period_start = datetime(2026, 1, 5, 9)
    period_duration = timedelta(hours=3)
    todo = Todo()
    todo.add("UID", "task")
    todo.add("DTSTART", start)
    if end_property == "DURATION":
        todo.add("DURATION", timedelta(hours=1))
    elif end_property == "DUE":
        todo.add("DUE", start + timedelta(hours=1))
    todo.add("RDATE", [(period_start, period_duration)], parameters={"VALUE": "PERIOD"})
    calendar = Calendar()
    calendar.add_component(todo)

    (occurrence,) = recurring_ical_events.of(calendar, components=["VTODO"]).at(
        period_start
    )
    if end_property == "DUE":
        assert occurrence["DUE"].dt == period_start + period_duration
        assert "DURATION" not in occurrence
    else:
        assert "DUE" not in occurrence
        assert occurrence["DURATION"].dt == period_duration
