from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

from standardtime import cli, now_standard_time, standard_offset
from standardtime.cli import main


def utc(value: str) -> datetime:
    return datetime.fromisoformat(value).replace(tzinfo=timezone.utc)


@pytest.mark.parametrize(
    ("zone", "instant", "original_offset", "expected"),
    [
        ("America/New_York", "2026-07-01T18:00:00", -4, "2026-07-01T13:00:00-05:00"),
        ("America/New_York", "2026-01-01T18:00:00", -5, "2026-01-01T13:00:00-05:00"),
        ("Australia/Sydney", "2026-01-15T02:00:00", 11, "2026-01-15T12:00:00+10:00"),
        ("America/Phoenix", "2026-07-01T19:00:00", -7, "2026-07-01T12:00:00-07:00"),
        ("Europe/London", "2026-07-01T12:00:00", 1, "2026-07-01T12:00:00+00:00"),
        ("Europe/Dublin", "2026-07-01T12:00:00", 1, "2026-07-01T12:00:00+00:00"),
        ("Europe/Dublin", "2026-01-15T12:00:00", 0, "2026-01-15T12:00:00+00:00"),
        ("Africa/Casablanca", "2026-02-20T12:00:00", 0, "2026-02-20T12:00:00+00:00"),
        ("Africa/Casablanca", "2026-07-01T12:00:00", 1, "2026-07-01T12:00:00+00:00"),
        ("America/New_York", "2006-03-20T17:00:00", -5, "2006-03-20T12:00:00-05:00"),
        ("America/New_York", "2007-03-20T16:00:00", -4, "2007-03-20T11:00:00-05:00"),
        ("America/New_York", "2026-03-08T06:59:59", -5, "2026-03-08T01:59:59-05:00"),
        ("America/New_York", "2026-03-08T07:00:00", -4, "2026-03-08T02:00:00-05:00"),
        ("America/New_York", "2026-03-08T07:00:01", -4, "2026-03-08T02:00:01-05:00"),
        ("America/New_York", "2026-11-01T05:59:59", -4, "2026-11-01T00:59:59-05:00"),
        ("America/New_York", "2026-11-01T06:00:00", -5, "2026-11-01T01:00:00-05:00"),
        ("America/New_York", "2026-11-01T06:00:01", -5, "2026-11-01T01:00:01-05:00"),
    ],
)
def test_conversion(zone, instant, original_offset, expected):
    local = utc(instant).astimezone(ZoneInfo(zone))
    assert local.utcoffset() == timedelta(hours=original_offset)
    result = now_standard_time(local)
    assert result.isoformat() == expected
    assert result.astimezone(timezone.utc) == local.astimezone(timezone.utc)
    assert result.timestamp() == local.timestamp()
    assert isinstance(result.tzinfo, timezone)
    assert result.tzname() == "UTC" + expected[-6:]
    assert standard_offset(utc(instant), zone) == result.utcoffset()
    assert now_standard_time(utc(instant), ZoneInfo(zone)).isoformat() == expected


def test_year_is_taken_in_utc():
    # Moscow moved permanently to UTC+4 in March 2011.
    zone = ZoneInfo("Europe/Moscow")
    assert standard_offset(datetime(2012, 1, 1, 1, 0, tzinfo=zone), zone) == timedelta(hours=3)
    assert standard_offset(datetime(2012, 1, 1, 0, 0, tzinfo=timezone.utc), zone) == timedelta(hours=4)


def test_historical_seconds_in_label():
    instant = utc("1880-01-01T12:00:00")
    result = now_standard_time(instant, "America/New_York")
    assert result.tzname() == "UTC-04:56:02"
    assert result == instant


def test_invalid_inputs():
    with pytest.raises(ValueError):
        now_standard_time(datetime(2026, 7, 1), "America/New_York")
    with pytest.raises(ValueError):
        standard_offset(datetime(2026, 7, 1), "America/New_York")
    with pytest.raises(ValueError):
        now_standard_time()
    with pytest.raises(ValueError):
        now_standard_time(utc("2026-07-01T12:00:00"))
    with pytest.raises(ValueError):
        now_standard_time(utc("2026-07-01T12:00:00"), "No/Such_Zone")


def test_current_time():
    before = datetime.now(timezone.utc)
    result = now_standard_time(tz="America/New_York")
    after = datetime.now(timezone.utc)
    assert before <= result <= after


def test_preserves_instants():
    zones = [
        "America/New_York",
        "Australia/Sydney",
        "Australia/Lord_Howe",
        "Europe/Dublin",
        "Africa/Casablanca",
        "Asia/Kathmandu",
    ]
    starts = [utc("2026-03-06T00:00:00"), utc("2026-10-23T00:00:00"), utc("2024-02-26T00:00:00")]
    for name in zones:
        zone = ZoneInfo(name)
        for start in starts:
            for hour in range(0, 24 * 15):
                instant = start + timedelta(hours=hour, microseconds=123)
                source = instant.astimezone(zone)
                result = now_standard_time(source)
                assert result.astimezone(timezone.utc) == instant
                assert result == instant
                assert result.timestamp() == instant.timestamp()
                assert result.utcoffset() <= source.utcoffset()


def test_cli_output(capsys):
    main(["--longform", "--tz", "America/New_York", "2026-07-01T14:00:00-04:00"])
    assert capsys.readouterr().out == "2026-07-01T13:00:00-05:00\n"
    main(["--longform", "--tz", "Europe/Dublin", "2026-07-01T13:00:00Z"])
    assert capsys.readouterr().out == "2026-07-01T13:00:00+00:00\n"


def test_cli_defaults_to_tz_environment(monkeypatch, capsys):
    monkeypatch.setenv("TZ", "America/New_York")
    main(["--longform", "2026-07-01T14:00:00"])
    assert capsys.readouterr().out == "2026-07-01T13:00:00-05:00\n"


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("2026-11-01T01:30:00", "2026-11-01T00:30:00-05:00"),
        ("2026-03-08T02:30:00", "2026-03-08T02:30:00-05:00"),
    ],
)
def test_cli_uses_fold_zero(capsys, value, expected):
    main(["--longform", "--tz", "America/New_York", value])
    assert capsys.readouterr().out == expected + "\n"


@pytest.mark.parametrize(
    ("env", "args"),
    [
        (None, []),
        ("Not/A_Zone", []),
        ("America", []),
        ("America/New_York", ["--tz", "", "2026-07-01"]),
        ("America/New_York", ["not-a-date"]),
        ("America/New_York", ["--unknown"]),
    ],
)
def test_cli_errors(monkeypatch, capsys, env, args):
    monkeypatch.setattr(cli, "system_zone_name", lambda: None)
    if env is None:
        monkeypatch.delenv("TZ", raising=False)
    else:
        monkeypatch.setenv("TZ", env)
    with pytest.raises(SystemExit) as exc:
        main(args)
    assert exc.value.code == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err


def test_cli_falls_back_to_system_zone(monkeypatch, capsys):
    monkeypatch.delenv("TZ", raising=False)
    monkeypatch.setattr(cli, "system_zone_name", lambda: "America/New_York")
    main(["--longform", "2026-07-01T14:00:00"])
    assert capsys.readouterr().out == "2026-07-01T13:00:00-05:00\n"


def test_cli_tz_environment_wins_over_system_zone(monkeypatch, capsys):
    monkeypatch.setenv("TZ", ":Europe/Dublin")
    monkeypatch.setattr(cli, "system_zone_name", lambda: "America/New_York")
    main(["--longform", "2026-07-01T13:00:00Z"])
    assert capsys.readouterr().out == "2026-07-01T13:00:00+00:00\n"


@pytest.mark.parametrize(
    ("target", "expected"),
    [
        ("/usr/share/zoneinfo/America/New_York", "America/New_York"),
        ("/var/db/timezone/tz/2026a.1.0/zoneinfo/Europe/Dublin", "Europe/Dublin"),
        ("/etc/some-copied-file", None),
    ],
)
def test_system_zone_name(tmp_path, target, expected):
    link = tmp_path / "localtime"
    link.symlink_to(target)
    assert cli.system_zone_name(str(link)) == expected


def test_system_zone_name_regular_file(tmp_path):
    path = tmp_path / "localtime"
    path.write_bytes(b"TZif")
    assert cli.system_zone_name(str(path)) is None


def test_cli_default_output_is_short(capsys):
    main(["--tz", "America/New_York", "2026-07-01T14:05:09-04:00"])
    assert capsys.readouterr().out == "13:05:09\n"
