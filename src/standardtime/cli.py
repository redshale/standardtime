import argparse
import os
from collections.abc import Sequence
from datetime import datetime

from .core import _resolve_zone, now_standard_time


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="standardtime",
        description="Print a time at the time zone's lowest UTC offset for that year.",
    )
    parser.add_argument("--tz", metavar="ZONE", help="IANA time zone (default: TZ environment variable)")
    parser.add_argument("time", nargs="?", metavar="ISO-DATETIME", help="ISO 8601 time (default: current time)")
    args = parser.parse_args(argv)

    name = args.tz if args.tz is not None else os.environ.get("TZ")
    if not name:
        parser.error("a time zone is required; use --tz ZONE or set TZ to an IANA time zone")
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
    print(result.isoformat())
