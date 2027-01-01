"""Only calculate against explicit, verified structured rules."""
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation
from zoneinfo import ZoneInfo

def assess_window(arrival, duration_minutes, windows, verified=False):
    if not verified or arrival.tzinfo is None or type(duration_minutes) is not int or duration_minutes <= 0 or duration_minutes > 10080:
        return "unknown"
    if not isinstance(windows, (tuple, list)) or not windows or any(
        not isinstance(w, (tuple, list)) or len(w) != 3 or
        any(type(v) is not int for v in w) or not (0 <= w[0] <= 6 and 0 <= w[1] < w[2] <= 1440)
        for w in windows
    ):
        return "unknown"
    local = arrival.astimezone(ZoneInfo("Europe/Dublin"))
    end = (arrival.astimezone(ZoneInfo("UTC")) + timedelta(minutes=duration_minutes)).astimezone(ZoneInfo("Europe/Dublin"))
    if local.date() != end.date() or local.utcoffset() != end.utcoffset():
        return "unknown"
    start_minute = local.hour * 60 + local.minute
    end_minute = end.hour * 60 + end.minute + bool(end.second or end.microsecond)
    return "within_window" if any(
        day == local.weekday() and 0 <= start < stop <= 1440 and start <= start_minute and end_minute <= stop
        for day, start, stop in windows
    ) else "outside_window"

def estimate_flat_hourly_cost(duration_minutes, hourly_eur, verified=False):
    if not verified or hourly_eur is None or duration_minutes <= 0:
        return None
    try:
        rate = Decimal(str(hourly_eur))
    except (InvalidOperation, ValueError):
        return None
    if not rate.is_finite() or rate < 0 or rate > 10000:
        return None
    return str((rate * Decimal(duration_minutes) / Decimal(60)).quantize(Decimal("0.01")))
