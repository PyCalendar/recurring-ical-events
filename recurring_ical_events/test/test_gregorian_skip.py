"""Gregorian month ends and leap days (RFC 7529, issue #228)."""

from datetime import date

import pytest

from recurring_ical_events import BadRuleStringFormat, of


def series(start, rule, extra=""):
    return of(
        "BEGIN:VCALENDAR\r\n"
        "VERSION:2.0\r\n"
        "BEGIN:VEVENT\r\n"
        "UID:month-end\r\n"
        f"DTSTART{start}\r\n"
        f"RRULE:{rule}\r\n"
        f"{extra}"
        "END:VEVENT\r\n"
        "END:VCALENDAR\r\n"
    )


def dates(query, year):
    return sorted(event["DTSTART"].dt for event in query.at(year))


@pytest.mark.parametrize(
    ("skip", "expected"),
    [
        ("", ["0131", "0331", "0531", "0731"]),
        (";SKIP=OMIT", ["0131", "0331", "0531", "0731"]),
        (";SKIP=BACKWARD", ["0131", "0229", "0331", "0430"]),
        (";SKIP=FORWARD", ["0131", "0301", "0331", "0501"]),
    ],
)
def test_month_end(skip, expected):
    query = series(
        ";VALUE=DATE:20240131", f"RSCALE=GREGORIAN;FREQ=MONTHLY;COUNT=4{skip}"
    )
    assert [day.strftime("%m%d") for day in dates(query, 2024)] == expected


@pytest.mark.parametrize(
    ("skip", "expected"),
    [("BACKWARD", date(2025, 2, 28)), ("FORWARD", date(2025, 3, 1))],
)
@pytest.mark.parametrize("selectors", ["", ";BYMONTH=2;BYMONTHDAY=29"])
def test_leap_day(skip, expected, selectors):
    query = series(
        ";VALUE=DATE:20240229",
        f"RSCALE=GREGORIAN;FREQ=YEARLY;SKIP={skip};COUNT=5{selectors}",
    )
    assert dates(query, 2025) == [expected]
    assert dates(query, 2028) == [date(2028, 2, 29)]
    assert dates(query, 2029) == []


def test_coincident_month_days_count_once_before_exclusions():
    query = series(
        ";VALUE=DATE:20240130",
        "RSCALE=GREGORIAN;FREQ=MONTHLY;BYMONTHDAY=30,31;SKIP=BACKWARD;COUNT=4",
        "EXDATE;VALUE=DATE:20240229\r\n",
    )
    assert dates(query, 2024) == [
        date(2024, 1, 30),
        date(2024, 1, 31),
        date(2024, 3, 30),
    ]


def test_forward_into_another_month_respects_interval_and_until():
    query = series(
        ";VALUE=DATE:20231231",
        "RSCALE=GREGORIAN;FREQ=MONTHLY;INTERVAL=2;SKIP=FORWARD;UNTIL=20240430",
    )
    assert dates(query, 2024) == [date(2024, 3, 1)]


def test_forward_onto_an_existing_date_counts_once():
    query = series(
        ";VALUE=DATE:20240131",
        "RSCALE=GREGORIAN;FREQ=MONTHLY;BYMONTHDAY=1,31;SKIP=FORWARD;COUNT=4",
    )
    assert dates(query, 2024) == [
        date(2024, 1, 31),
        date(2024, 2, 1),
        date(2024, 3, 1),
        date(2024, 3, 31),
    ]


def test_forward_is_visible_on_the_last_day_of_the_rule():
    query = series(
        ";VALUE=DATE:20240131",
        "RSCALE=GREGORIAN;FREQ=MONTHLY;SKIP=FORWARD;UNTIL=20240301",
    )
    last_day = date(2024, 3, 1)
    assert [event["DTSTART"].dt for event in query.at(last_day)] == [last_day]
    assert not query.at(date(2024, 3, 31))


def test_select_months_before_moving_invalid_days():
    query = series(
        ";VALUE=DATE:20240131",
        "RSCALE=GREGORIAN;FREQ=YEARLY;BYMONTH=1,2,4;BYMONTHDAY=31;SKIP=FORWARD;COUNT=3",
    )
    assert dates(query, 2024) == [date(2024, 1, 31), date(2024, 3, 1), date(2024, 5, 1)]
    assert not dates(query, 2025)


@pytest.mark.parametrize(
    "rule",
    [
        "FREQ=MONTHLY;BYDAY=-1WE",
        "FREQ=YEARLY;BYYEARDAY=31",
        "FREQ=YEARLY;BYWEEKNO=5;BYDAY=WE",
    ],
)
def test_no_implicit_month_day_when_rule_selects_other_days(rule):
    start = ";VALUE=DATE:20240131"
    regular = series(start, rule)
    adjusted = series(start, f"RSCALE=GREGORIAN;{rule};SKIP=FORWARD")
    assert dates(adjusted, 2024) == dates(regular, 2024)


def test_local_time_survives_month_end_and_daylight_saving(tzp):
    tzp()
    query = series(
        ";TZID=Europe/Berlin:20240331T093000",
        "RSCALE=GREGORIAN;FREQ=MONTHLY;SKIP=BACKWARD;COUNT=8",
    )
    starts = dates(query, 2024)
    assert len(starts) == 8
    assert [dt.strftime("%m%d %H:%M %z") for dt in (starts[1], starts[-1])] == [
        "0430 09:30 +0200",
        "1031 09:30 +0100",
    ]


@pytest.mark.parametrize("extension", ["SKIP=FORWARD", "RSCALE=HEBREW;SKIP=BACKWARD"])
def test_do_not_guess_the_calendar(extension):
    with pytest.raises(BadRuleStringFormat, match="Expected RSCALE=GREGORIAN"):
        series(";VALUE=DATE:20240131", f"FREQ=MONTHLY;COUNT=2;{extension}").at(2024)


def test_reject_leap_month_in_gregorian_calendar():
    with pytest.raises(BadRuleStringFormat, match="Invalid Gregorian month"):
        series(
            ";VALUE=DATE:20240131",
            "RSCALE=GREGORIAN;FREQ=YEARLY;BYMONTH=1L;SKIP=BACKWARD",
        ).at(2024)


@pytest.mark.parametrize(
    "selectors",
    ["BYMONTHDAY=-31", "BYMONTHDAY=30,31;BYSETPOS=1", "BYMONTHDAY=31;BYDAY=WE"],
)
def test_unsupported_adjustments_are_explicit(selectors):
    with pytest.raises(BadRuleStringFormat, match="Unsupported SKIP combination"):
        series(
            ";VALUE=DATE:20240131",
            f"RSCALE=GREGORIAN;FREQ=MONTHLY;SKIP=BACKWARD;{selectors}",
        ).at(2024)
