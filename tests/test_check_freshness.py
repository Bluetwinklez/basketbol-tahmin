import json
from datetime import datetime, timedelta, timezone

import pytest

from scripts.check_freshness import (
    BASKETBALL_LEDGER_DIR,
    BASKETBALL_ODDS_DIR,
    FOOTBALL_LEDGER_PATH,
    FOOTBALL_ODDS_DIR,
    TARGET_PICKS_PATH,
    main,
)

NOW = datetime(2026, 12, 23, 12, 0, 0, tzinfo=timezone.utc)
NOW_ISO = NOW.isoformat()


def iso(hours_ago: float) -> str:
    return (NOW - timedelta(hours=hours_ago)).isoformat()


def write_json(path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


def write_fresh_repo(root, hours_ago: float = 2.0) -> dict[str, object]:
    stamp = iso(hours_ago)
    files = {
        "football_ledger": root / FOOTBALL_LEDGER_PATH,
        "basketball_ledger": root / BASKETBALL_LEDGER_DIR / "check_20261223T100000000000Z.json",
        "target_picks": root / TARGET_PICKS_PATH,
        "basketball_odds": root / BASKETBALL_ODDS_DIR / "iddaa_20261223T100000000000Z.json",
        "football_odds": root / FOOTBALL_ODDS_DIR / "iddaa_20261223T100000000000Z.json",
    }
    write_json(files["football_ledger"], {"spec": "football-daily-v1", "checked_at_utc": stamp})
    write_json(files["basketball_ledger"], {"spec": "daily-research-v1", "checked_at_utc": stamp})
    write_json(files["target_picks"], {"spec": "target-picks-v1", "generated_at_utc": stamp})
    write_json(
        files["basketball_odds"],
        {
            "captured_at_utc": stamp,
            "events": [
                {"event_id": "1", "moneyline": {"home_odds": 1.85, "away_odds": 1.95}},
            ],
        },
    )
    write_json(
        files["football_odds"],
        {
            "captured_at_utc": stamp,
            "events": [
                {
                    "event_id": "2",
                    "three_way": {"home_odds": 2.1, "draw_odds": 3.2, "away_odds": 3.1},
                },
            ],
        },
    )
    return files


def lines_by_name(output: str) -> dict[str, str]:
    result = {}
    for line in output.strip().splitlines():
        parts = line.split()
        result[parts[1]] = line
    return result


def test_all_fresh_exits_zero(tmp_path, capsys):
    write_fresh_repo(tmp_path, hours_ago=2.0)
    code = main(["--root", str(tmp_path), "--now", "2026-12-23T12:00:00Z"])
    lines = capsys.readouterr().out.strip().splitlines()
    assert code == 0
    assert len(lines) == 5
    by_name = lines_by_name("\n".join(lines))
    for name in ("football_ledger", "basketball_ledger", "target_picks", "basketball_odds", "football_odds"):
        assert by_name[name].startswith("OK ")
        assert "age=2.0h" in by_name[name]
        assert "limit=" in by_name[name]
    assert "priced=1" in by_name["basketball_odds"]
    assert "priced=1" in by_name["football_odds"]


def test_delta_basketball_check_uses_top_level_timestamp(tmp_path, capsys):
    files = write_fresh_repo(tmp_path)
    write_json(
        files["basketball_ledger"],
        {
            "spec": "check-delta-v1",
            "base": "check_missing.json",
            "base_sha256": "0" * 64,
            "checked_at_utc": iso(1.0),
            "patch": {},
        },
    )
    code = main(["--root", str(tmp_path), "--now", NOW_ISO])
    by_name = lines_by_name(capsys.readouterr().out)
    assert code == 0
    assert by_name["basketball_ledger"].startswith("OK ")
    assert "age=1.0h" in by_name["basketball_ledger"]


@pytest.mark.parametrize(
    "name,field,hours_ago",
    [
        ("football_ledger", "checked_at_utc", 36.1),
        ("basketball_ledger", "checked_at_utc", 36.1),
        ("target_picks", "generated_at_utc", 36.1),
        ("basketball_odds", "captured_at_utc", 30.1),
        ("football_odds", "captured_at_utc", 30.1),
    ],
)
def test_each_check_stale(tmp_path, capsys, name, field, hours_ago):
    files = write_fresh_repo(tmp_path)
    data = json.loads(files[name].read_text(encoding="utf-8"))
    data[field] = iso(hours_ago)
    write_json(files[name], data)

    code = main(["--root", str(tmp_path), "--now", NOW_ISO])
    by_name = lines_by_name(capsys.readouterr().out)
    assert code == 1
    assert by_name[name].startswith("STALE ")
    assert f"age={hours_ago:.1f}h" in by_name[name]
    for other, line in by_name.items():
        if other != name:
            assert line.startswith("OK ")


@pytest.mark.parametrize(
    "name",
    ["football_ledger", "basketball_ledger", "target_picks", "basketball_odds", "football_odds"],
)
def test_missing_file_fails(tmp_path, capsys, name):
    files = write_fresh_repo(tmp_path)
    files[name].unlink()

    code = main(["--root", str(tmp_path), "--now", NOW_ISO])
    by_name = lines_by_name(capsys.readouterr().out)
    assert code == 1
    assert by_name[name].startswith("STALE ")


def test_empty_root_fails_all_checks(tmp_path, capsys):
    code = main(["--root", str(tmp_path), "--now", NOW_ISO])
    lines = capsys.readouterr().out.strip().splitlines()
    assert code == 1
    assert len(lines) == 5
    assert all(line.startswith("STALE ") for line in lines)


@pytest.mark.parametrize("raw", [b"{", b"[]", b"\xff\xfe"])
def test_bad_json_fails(tmp_path, capsys, raw):
    files = write_fresh_repo(tmp_path)
    files["football_ledger"].write_bytes(raw)

    code = main(["--root", str(tmp_path), "--now", NOW_ISO])
    by_name = lines_by_name(capsys.readouterr().out)
    assert code == 1
    assert by_name["football_ledger"].startswith("STALE ")


def test_corrupt_newest_file_fails_without_fallback(tmp_path, capsys):
    write_fresh_repo(tmp_path)
    bad = tmp_path / BASKETBALL_LEDGER_DIR / "check_20261223T110000000000Z.json"
    bad.write_text("{not-json", encoding="utf-8")

    code = main(["--root", str(tmp_path), "--now", NOW_ISO])
    by_name = lines_by_name(capsys.readouterr().out)
    assert code == 1
    assert by_name["basketball_ledger"].startswith("STALE ")
    assert bad.name in by_name["basketball_ledger"]


def test_picks_newest_check_and_odds_files(tmp_path, capsys):
    write_fresh_repo(tmp_path, hours_ago=1.0)
    write_json(
        tmp_path / BASKETBALL_LEDGER_DIR / "check_20261220T000000000000Z.json",
        {"spec": "daily-research-v1", "checked_at_utc": iso(72.0)},
    )
    write_json(
        tmp_path / BASKETBALL_ODDS_DIR / "iddaa_20261220T000000000000Z.json",
        {"captured_at_utc": iso(72.0), "events": []},
    )
    write_json(
        tmp_path / FOOTBALL_ODDS_DIR / "iddaa_20261220T000000000000Z.json",
        {"captured_at_utc": iso(72.0), "events": []},
    )

    code = main(["--root", str(tmp_path), "--now", NOW_ISO])
    by_name = lines_by_name(capsys.readouterr().out)
    assert code == 0
    assert all(line.startswith("OK ") for line in by_name.values())


@pytest.mark.parametrize(
    "events",
    [
        [],
        [{"event_id": "1", "moneyline": None}],
        [{"event_id": "1", "moneyline": {"home_odds": 1.0, "away_odds": 5.0}}],
        [{"event_id": "1", "moneyline": {"home_odds": True, "away_odds": 2.0}}],
    ],
)
def test_basketball_odds_with_zero_priced_rows_fails(tmp_path, capsys, events):
    files = write_fresh_repo(tmp_path)
    write_json(files["basketball_odds"], {"captured_at_utc": iso(1.0), "events": events})

    code = main(["--root", str(tmp_path), "--now", NOW_ISO])
    by_name = lines_by_name(capsys.readouterr().out)
    assert code == 1
    assert by_name["basketball_odds"].startswith("STALE ")
    assert "no priced basketball rows" in by_name["basketball_odds"]


@pytest.mark.parametrize(
    "events",
    [
        [],
        [{"event_id": "2", "three_way": None}],
        [{"event_id": "2", "three_way": {"home_odds": 1.0, "draw_odds": 4.0, "away_odds": 8.0}}],
        [{"event_id": "2", "three_way": {"home_odds": 2.0, "draw_odds": 3.0}}],
    ],
)
def test_football_odds_with_zero_priced_rows_fails(tmp_path, capsys, events):
    files = write_fresh_repo(tmp_path)
    write_json(files["football_odds"], {"captured_at_utc": iso(1.0), "events": events})

    code = main(["--root", str(tmp_path), "--now", NOW_ISO])
    by_name = lines_by_name(capsys.readouterr().out)
    assert code == 1
    assert by_name["football_odds"].startswith("STALE ")
    assert "no priced football rows" in by_name["football_odds"]


def test_future_timestamp_fails_over_one_hour_and_allows_small_skew(tmp_path, capsys):
    files = write_fresh_repo(tmp_path)
    write_json(files["target_picks"], {"generated_at_utc": iso(-0.5)})
    assert main(["--root", str(tmp_path), "--now", NOW_ISO]) == 0
    capsys.readouterr()

    write_json(files["target_picks"], {"generated_at_utc": iso(-1.5)})
    code = main(["--root", str(tmp_path), "--now", NOW_ISO])
    by_name = lines_by_name(capsys.readouterr().out)
    assert code == 1
    assert by_name["target_picks"].startswith("STALE ")
    assert "future timestamp" in by_name["target_picks"]


@pytest.mark.parametrize("payload", [{}, {"checked_at_utc": ""}, {"checked_at_utc": "2026-12-23T10:00:00"}])
def test_missing_or_naive_timestamp_fails(tmp_path, capsys, payload):
    files = write_fresh_repo(tmp_path)
    write_json(files["football_ledger"], payload)

    code = main(["--root", str(tmp_path), "--now", NOW_ISO])
    by_name = lines_by_name(capsys.readouterr().out)
    assert code == 1
    assert by_name["football_ledger"].startswith("STALE ")


@pytest.mark.parametrize("bad_now", ["not-a-time", "2026-12-23T12:00:00"])
def test_invalid_now_argument_errors(tmp_path, bad_now):
    with pytest.raises(SystemExit) as exc:
        main(["--root", str(tmp_path), "--now", bad_now])
    assert exc.value.code == 2
