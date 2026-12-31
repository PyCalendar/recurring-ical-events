"""Gregorian invalid month days (RFC 7529 section 4.1)."""

from __future__ import annotations

from datetime import timedelta

from icalendar import vRecur

from recurring_ical_events.errors import BadRuleStringFormat


def gregorian_rule(rule_string, start, create_rule):
    """Let dateutil expand valid dates and handle an explicit calendar scale."""
    parts = vRecur.from_ical(rule_string)
    if parts.pop("RSCALE", [""])[0].upper() != "GREGORIAN":
        raise BadRuleStringFormat("Expected RSCALE=GREGORIAN", rule_string)
    skip = parts.pop("SKIP", ["OMIT"])[0]
    months = parts.get("BYMONTH")
    if months and any(m.leap or not 1 <= m <= 12 for m in months):
        raise BadRuleStringFormat("Invalid Gregorian month", rule_string)
    rule = create_rule(parts.to_ical().decode())
    frequency = parts["FREQ"][0]
    if skip == "OMIT" or frequency not in {"MONTHLY", "YEARLY"}:
        return rule

    # A weekday, week number or year day replaces the implicit DTSTART day.
    other_days = {"BYDAY", "BYWEEKNO", "BYYEARDAY"}.intersection(parts)
    if other_days and "BYMONTHDAY" not in parts:
        return rule
    days = parts.get("BYMONTHDAY", [start.day])
    if all(abs(day) <= 28 for day in days):
        return rule
    if other_days or "BYSETPOS" in parts or min(days) < -28:
        raise BadRuleStringFormat("Unsupported SKIP combination", rule_string)

    # Setting BYMONTHDAY explicitly would remove dateutil's implicit month.
    if frequency == "YEARLY" and not months and "BYMONTHDAY" not in parts:
        months = [start.month]
    ends = rule.replace(
        dtstart=start.replace(day=1), bymonth=months, bymonthday=-1, count=None
    )
    count = parts.get("COUNT", [None])[0]
    return MonthEndRule(rule, ends, start, max(days), skip, count)


class MonthEndRule:
    """Add the missing occurrences before applying COUNT or the query window.

    Multiple missing days in a month all move to the same date. The largest
    requested day alone tells us whether the month needs an extra occurrence.
    """

    def __init__(self, rule, ends, start, last_day, skip, count):
        self.rule = rule
        self.ends = ends
        self.start = start
        self.last_day = last_day
        self.shift = timedelta(days=1 if skip == "FORWARD" else 0)
        # Treat negative counts as unbounded, like the original rule (issue 128).
        self.count = None if count is not None and count < 0 else count
        self.until = rule.until

    def between(self, after, before, inc=False):
        """Merge valid dates with adjusted month ends, counting duplicates once."""
        lower = self.start if self.count is not None else after
        dates = set(self.rule.between(lower, before, inc=True))
        # Adjustments can only make an existing COUNT finish earlier.
        limit = max(dates) if self.count and len(dates) == self.count else before
        dates.update(
            end + self.shift
            for end in self.ends.between(lower - self.shift, limit, inc=True)
            if end.day < self.last_day and end + self.shift >= self.start
        )
        ordered = sorted(dates)[: self.count]
        if inc:
            return [dt for dt in ordered if after <= dt <= before]
        return [dt for dt in ordered if after < dt < before]
