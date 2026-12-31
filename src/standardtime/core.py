import calendar
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from zoneinfo import ZoneInfo


def _resolve_zone(tz: str | ZoneInfo | None) -> ZoneInfo:
    if isinstance(tz, ZoneInfo):
        return tz
    if isinstance(tz, str):
        try:
            return ZoneInfo(tz)
        except (KeyError, ValueError, OSError) as exc:
            raise ValueError(f"unknown time zone: {tz!r}") from exc
    raise ValueError("tz must be an IANA time zone name or a ZoneInfo object")


def _require_aware(dt: datetime) -> None:
    if dt.utcoffset() is None:
        raise ValueError("datetime must include a time zone")


@lru_cache(maxsize=256)
def _lowest_offset(zone: ZoneInfo, year: int) -> timedelta:
    start = datetime(year, 1, 1, tzinfo=timezone.utc)
    offsets = []
    for day in range(366 if calendar.isleap(year) else 365):
        for hour in (0, 12):
            sample = start + timedelta(days=day, hours=hour)
            try:
                local = sample.astimezone(zone)
            except OverflowError:
                # At the limits of the datetime range, some local samples cannot be represented.
                continue
            offset = local.utcoffset()
            if offset is not None:
                offsets.append(offset)
    return min(offsets)


def _offset_name(offset: timedelta) -> str:
    sign = "-" if offset < timedelta(0) else "+"
    seconds, micros = divmod(abs(offset) // timedelta(microseconds=1), 1_000_000)
    minutes, sec = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    name = f"UTC{sign}{hours:02d}:{minutes:02d}"
    if sec or micros:
        name += f":{sec:02d}"
    if micros:
        name += f".{micros:06d}"
    return name


def standard_offset(dt: datetime, tz: str | ZoneInfo | None = None) -> timedelta:
    """Return the lowest UTC offset the zone uses during the UTC calendar year of dt."""
    _require_aware(dt)
    zone = _resolve_zone(dt.tzinfo if tz is None and isinstance(dt.tzinfo, ZoneInfo) else tz)
    return _lowest_offset(zone, dt.astimezone(timezone.utc).year)


def now_standard_time(now: datetime | None = None, tz: str | ZoneInfo | None = None) -> datetime:
    """Return the same instant at the zone's lowest UTC offset for that year."""
    if now is None:
        now = datetime.now(timezone.utc)
    offset = standard_offset(now, tz)
    return now.astimezone(timezone(offset, _offset_name(offset)))
