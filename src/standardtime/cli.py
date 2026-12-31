import argparse
import os
from collections.abc import Sequence
from datetime import datetime

from .core import _resolve_zone, now_standard_time

LOCALTIME = "/etc/localtime"


def system_zone_name(path: str = LOCALTIME) -> str | None:
    """Return the IANA name that /etc/localtime links to, or None."""
    target = os.path.realpath(path)
    if target == path or "zoneinfo/" not in target:
        return None
    return target.rsplit("zoneinfo/", 1)[1] or None


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="standardtime",
        description="Print a time at the time zone's lowest UTC offset for that year.",
    )
    parser.add_argument(
        "--tz", metavar="ZONE", help="IANA time zone (default: TZ, then the system zone from /etc/localtime)"
    )
    parser.add_argument(
        "--longform", action="store_true", help="print the full ISO 8601 timestamp with date and offset"
    )
    parser.add_argument("time", nargs="?", metavar="ISO-DATETIME", help="ISO 8601 time (default: current time)")
    args = parser.parse_args(argv)

    if args.tz is not None:
        name = args.tz
    else:
        name = os.environ.get("TZ", "").lstrip(":") or system_zone_name()
    if not name:
        parser.error("no time zone found; use --tz ZONE or set TZ to an IANA time zone")
    try:
        zone = _resolve_zone(name)
        now = None
        if args.time is not None:
            value = args.time
            # Python 3.10 does not accept the Z suffix.
            if value.endswith("Z"):
                value = value[:-1] + "+00:00"
            now = datetime.fromisoformat(value)
            if now.utcoffset() is None:
                now = now.replace(tzinfo=zone, fold=0)
        result = now_standard_time(now, zone)
    except (ValueError, OverflowError) as exc:
        parser.error(str(exc))
    print(result.isoformat() if args.longform else result.strftime("%H:%M:%S"))
