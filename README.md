# standardtime

standardtime returns the same instant on the clock a time zone would show without a daylight-saving forward shift. For example, 14:00 EDT on July 1, 2026 in New York becomes 13:00 at UTC-05:00. A January time in New York keeps the same clock reading.

## Install

Requires Python 3.10 or later. From a clone of this repository:

```sh
python -m pip install .
```

## Library

```python
from datetime import datetime
from zoneinfo import ZoneInfo

from standardtime import now_standard_time, standard_offset

dt = datetime(2026, 7, 1, 14, 0, tzinfo=ZoneInfo("America/New_York"))
print(now_standard_time(dt))  # 2026-07-01 13:00:00-05:00
print(standard_offset(dt, "America/New_York"))  # -1 day, 19:00:00

print(now_standard_time(tz="Europe/Dublin"))  # current time
```

The input datetime must include a time zone. If it uses a `ZoneInfo` zone, the `tz` argument can be omitted. Otherwise, and when requesting the current time, pass an IANA name or a `ZoneInfo` object. An explicit `tz` overrides the input's zone. The result has a fixed UTC offset labeled, for example, `UTC-05:00`.

## Command line

```sh
standardtime
# 13:57:11   (current time in the system zone)

standardtime --tz America/New_York 2026-07-01T14:00:00-04:00
# 13:00:00

standardtime --longform --tz America/New_York 2026-07-01T14:00:00-04:00
# 2026-07-01T13:00:00-05:00

TZ=Europe/Dublin standardtime --longform 2026-07-01T13:00:00
# 2026-07-01T12:00:00+00:00
```

By default the command prints the time as `HH:MM:SS`. `--longform` prints the full ISO 8601 timestamp with the date, fractional seconds when present, and the UTC offset.

If `--tz` is omitted, the command uses the `TZ` environment variable, which must be an IANA time zone name. If `TZ` is not set, it uses the system zone that `/etc/localtime` links to, as on macOS and most Linux systems. With no arguments, it prints the current time in standard time. An input without an offset is interpreted as local time in the selected zone, using `fold=0`. A repeated local time therefore means the first occurrence. A nonexistent local time uses the offset from before the clock change. This is the only place where standardtime accepts a time without a zone. Invalid input exits with status 2.

## How the offset is chosen

The offset is the lowest UTC offset the zone uses during the input instant's calendar year in UTC. standardtime checks the zone's offset at 00:00 and 12:00 UTC on every day of that year and caches the minimum for each zone and year.

The time zone database treats Irish summer time (UTC+1) as standard and marks winter as a negative daylight-saving adjustment, and it did something similar for Morocco around Ramadan. Subtracting the daylight-saving adjustment from the current offset would therefore give UTC+1 in those zones, while the lowest-offset rule gives UTC+00:00.

## Limitations

- Sampling assumes that each offset lasts long enough to appear at one of the twice-daily samples. An offset in use for only a few hours between samples could be missed.
- The lowest offset may differ from the zone's legal standard time, particularly in years when a zone permanently changes its clock rules.
- Results depend on the installed time zone database.
- During the repeated hour when clocks move back, Python's `==` operator can report that two datetimes in different time zones are unequal even when they represent the same instant (PEP 495). Compare timestamps or convert both values to UTC to verify that the instant was preserved.
- Conversions fail if the input or result falls outside Python's datetime range, years 1 through 9999.

## Development

```sh
python -m venv .venv
.venv/bin/python -m pip install -e . pytest ruff
.venv/bin/python -m pytest
.venv/bin/ruff check .
.venv/bin/ruff format --check .
```

## License

Apache-2.0. See [LICENSE](LICENSE).
