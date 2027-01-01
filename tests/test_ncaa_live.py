"""US college forecasts, name join, settlement and the checks of the refresh job; synthetic rows, no network."""
import importlib.util
import json
import shutil
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from bbtahmin import bulletin, prospective
from bbtahmin import ncaa_live as live
from bbtahmin import ncaa_store as store
from bbtahmin.check_delta import CheckReader
from bbtahmin.competition_model import walk_forward
from bbtahmin.live_scorecard import _basketball_games
from bbtahmin.market_join import MarketBook
from bbtahmin.veri import iddaa, ncaa

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("ncaa_daily", ROOT / "scripts/ncaa_daily.py")
daily = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(daily)

KEY = "synthetic-test-key-" + "x" * 32
NOW = pd.Timestamp("2027-01-10T06:40:00Z")
DAY, HOUR = pd.Timedelta(days=1), pd.Timedelta(hours=1)
TEAMS = list(range(9001, 9013))
NAMES = ["Alpha Ants", "Bravo Bees", "Carol Cats", "Delta Dogs", "Echo Elks", "Fox Frogs", "Golf Goats", "Hotel Hens",
         "India Ibis", "Julia Jays", "Kilo Kites", "Lima Lions"]
LEAGUE = "ABD Kolej Basketbol Ligi"


def code(index):
    return f"NCAAM_{TEAMS[index]}"


@pytest.fixture(autouse=True)
def small(monkeypatch):
    monkeypatch.setattr(ncaa, "DIVISION_ONE_TEAMS", (10, 14))
    monkeypatch.setattr(prospective, "dataset_hashes", lambda: {"data/ncaa_ledger/budget.json": "0" * 64})
    monkeypatch.setattr(prospective, "fingerprint", lambda: "1" * 64)


def league(days=(30, 30, 65)):
    """Six games a day in three seasons; the last day is 2027-01-09."""
    rng, rows = np.random.default_rng(7), []
    for year, count in zip((2024, 2025, 2026), days):
        first = pd.Timestamp("2026-11-06T20:00Z") if year == 2026 else pd.Timestamp(f"{year}-11-06T20:00Z")
        for day in range(count):
            order = rng.permutation(12)
            for home, away in order.reshape(6, 2):
                margin = int(round(14 - 2.5 * (home - away) / 1.5 + rng.normal(0, 9) - 10)) or 1
                rows.append(dict(mac_id=f"NCAAM_{len(rows) + 100}", lig="NCAAM", sezon=ncaa.label(year + 1),
                                 tarih_utc=first + day * DAY, ev=code(home), dep=code(away), ev_skor=75 + margin, dep_skor=75,
                                 tarafsiz_saha=bool(rng.random() < .1)))
    frame = pd.DataFrame(rows)
    frame["tarih_utc"] = pd.to_datetime(frame.tarih_utc, utc=True).dt.as_unit("ns")
    return frame.sort_values(["tarih_utc", "mac_id"]).reset_index(drop=True)


@pytest.fixture(scope="module")
def history():
    return league()


def team_rows():
    return [dict(id=team, school=name.split()[0], mascot=name.split()[1], conference="ACC") for team, name in zip(TEAMS, NAMES)]


def waiting(number, home, away, when, **changes):
    return dict(dict(id=number, seasonLabel="20262027", season=2027, seasonType="regular",
                     startDate=pd.Timestamp(when).strftime("%Y-%m-%dT%H:%M:%S.000Z"), startTimeTbd=False, neutralSite=False,
                     gameType="STD", status="scheduled", homeTeamId=home, homePoints=None,
                     awayTeamId=away, awayPoints=None), **changes)


def archive(history, *games, updated=NOW - HOUR / 6):
    return ncaa.Archive(history, {year: team_rows() for year in (2025, 2026, 2027)}, list(games), updated,
                        {2027: [dict(id=1, school="Outer", mascot="Owls")]})


def event(number, home, away, when, **changes):
    return dict(dict(event_id=str(number), home=home, away=away, start_utc=pd.Timestamp(when).isoformat(),
                     league_name=LEAGUE, moneyline=dict(home_odds=1.5, away_odds=2.3)), **changes)


def snapshot(folder, when, *events):
    when = pd.Timestamp(when)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"iddaa_{live.stamp(when)}.json").write_text(
        json.dumps(dict(captured_at_utc=when.isoformat(), events=list(events))), encoding="utf-8")


TIP = NOW + 12 * HOUR


@pytest.fixture
def place(tmp_path, history):
    """A work folder after fetch, an empty ledger and one bulletin with two servable games."""
    work, ledger, odds = tmp_path / "work", tmp_path / "ledger", tmp_path / "odds"
    daily.write(ledger, "budget.json", store.Budget("2027-01", 85, None).text())
    snapshot(odds, NOW - 2 * HOUR, event(1, "Alpha Ants", "Lima Lions", TIP), event(2, "Bravo Bees", "Kilo Kites", TIP))
    fetched(work, archive(history, waiting(1, 9001, 9012, TIP), waiting(2, 9002, 9011, TIP)))
    return work, ledger, odds


def fetched(work, made):
    shutil.rmtree(work / "public", ignore_errors=True)
    store.save_archive(work / "archive/archive.bin", made, KEY)
    daily.write(work / "public", "budget.json", store.Budget("2027-01", 93, None).text())
    daily.write_status(work / "public", daily.status(made.updated, "updated", made))


def forecast(place, now=NOW):
    work, ledger, odds = place
    daily.forecast(work, ledger, odds, KEY, lambda: now)
    return json.loads((work / "public/latest.json").read_text(encoding="utf-8"))["forecast"]


def accept(place, now=NOW + HOUR):
    work, ledger, odds = place
    daily.accept(work / "public", ledger, odds, ROOT, now)


def files(folder):
    return sorted(path.relative_to(folder).as_posix() for path in folder.rglob("*") if path.is_file())


# Model.

def test_forecast_equals_the_tested_walk_forward(history):
    last = history.tarih_utc.max().floor("D")
    day = history[history.tarih_utc >= last]
    expected = walk_forward("NCAAM", history).set_index("mac_id")
    games = [live.Game(row.mac_id, row.tarih_utc, (row.ev, row.dep), False, "scheduled")
             for row in day.itertuples() if not row.tarafsiz_saha]
    past = list(history.mac_id[(history.sezon == "2026-27") & (history.tarih_utc < last)])
    made = live.season_fit(history[history.tarih_utc < last], games, 2027, past)
    assert len(games) >= 3 and len(made) == len(games) + len(past)
    for name, value in made.items():
        row = expected.loc[name]
        assert abs(value["p"] - row.p) < 1e-9 and abs(value["margin"] - row.margin_prediction) < 1e-9
        assert abs(value["total"] - row.total_prediction) < 1e-9
    assert made == live.season_fit(history[history.tarih_utc < last], games, 2027, past)


def test_fit_needs_the_two_seasons_before(history):
    with pytest.raises(live.LiveError, match="two seasons"):
        live.season_fit(history[history.sezon != "2025-26"], [], 2027, ["NCAAM_100"])
    with pytest.raises(live.LiveError, match="already has a result"):
        live.season_fit(history, [live.Game("NCAAM_100", NOW, (code(0), code(1)), False, "scheduled")], 2027)


# Names and join.

def names(history, *games, listings=()):
    made = archive(history, *games)
    exact = live.directory(made.teams[2027], made.outsiders[2027])
    source = live.Source(made, 2027)
    learned, contradicted = live.learn({(home, away, pd.Timestamp(when)) for home, away, when in listings}, exact, source)
    return {**exact, **learned}, source, learned, contradicted


def test_names_are_compared_without_marks_and_entities():
    assert live.name_key("Mount St. Mary&apos;s") == live.name_key("Mount St Mary's") == live.name_key("MOUNT ST. MARY’S")
    made = live.directory([dict(id=1, school="Miami", mascot="Hurricanes"), dict(id=2, school="Miami", displayName="Miami Ohio")],
                          [dict(id=3, school="Outer")])
    assert made == {"miami": None, "miami hurricanes": "NCAAM_1", "miami ohio": "NCAAM_2", "outer": live.OUTSIDE}
    with pytest.raises(live.LiveError, match="no usable team names"):
        live.directory([dict(id=1, conference="ACC")], [])


def test_alias_needs_two_opponents_and_no_contradiction(history):
    games = [waiting(10 + day, 9001 + day, 9012, TIP + day * DAY) for day in range(3)]
    games.append(waiting(20, 9001, 9011, TIP + 9 * DAY))
    lines = [(NAMES[day], "Lions LU", TIP + day * DAY) for day in range(3)]
    assert names(history, *games, listings=lines[:1])[2] == {}
    # The same opponent twice is one confirmation.
    again = waiting(30, 9001, 9012, TIP + 5 * DAY)
    assert names(history, *games, again, listings=[lines[0], (NAMES[0], "Lions LU", TIP + 5 * DAY)])[2] == {}
    assert names(history, *games, listings=lines[:2])[2] == {"lions lu": code(11)}
    bad = [*lines, (NAMES[0], "Lions LU", TIP + 9 * DAY)]
    assert names(history, *games, listings=bad)[2:] == ({}, 1)


def test_two_names_never_give_one_team_twice(history):
    games = [waiting(10 + day, 9001 + day, 9012, TIP + day * DAY) for day in range(2)]
    lines = [(NAMES[day], name, TIP + day * DAY) for day in range(2) for name in ("Lions LU", "L. Lions")]
    table, source, learned, _ = names(history, *games, listings=lines)
    assert len(learned) == 2
    assert live.join(dict(home="Lions LU", away="L. Lions", start=TIP), table, source) == (None, "unresolved_name")


@pytest.mark.parametrize("changes,sides,reason", [
    ({}, (0, 11), "frozen"), ({}, (11, 0), "home_away_differs"), (dict(neutralSite=True), (0, 11), "neutral_or_unknown_site"),
    (dict(neutralSite=None), (0, 11), "neutral_or_unknown_site"), (dict(awayTeamId=1), (0, "Outer Owls"), "not_division_one"),
    (dict(awayTeamId=1), (0, "Nobody"), "not_division_one"), ({}, ("Far Owls", "Outer Owls"), "not_division_one"),
    ({}, (0, "Nobody"), "unresolved_name"), ({}, (0, "Outer Owls"), "unresolved_name"), ({}, ("Nobody", "None"), "unresolved_name"),
    ({}, (0, 5), "no_source_fixture"), (dict(gameType="EXH"), (0, 11), "exhibition"),
    (dict(startDate="2027-01-10T19:10:00Z"), (0, 11), "no_source_fixture"),
    (dict(status="in_progress"), (0, 11), "started"), (dict(status="final"), (0, 11), "started"),
    (dict(when=NOW - HOUR), (0, 11), "started"), (dict(when=NOW + 31 * HOUR), (0, 11), "outside_window")])
def test_every_refused_game_is_counted_with_its_reason(history, changes, sides, reason):
    when = pd.Timestamp(changes.pop("when", TIP))
    table, source, *_ = names(history, waiting(1, 9001, 9012, when, **changes))
    home, away = (NAMES[side] if type(side) is int else side for side in sides)
    row = dict(event_id="5", home=home, away=away, start=when, captured=NOW - 2 * HOUR, moneyline=None)
    chosen, counts, unresolved = live.choose((NOW - 2 * HOUR, {"5": row}), table, source, [], NOW)
    assert len(chosen) == (reason == "frozen")
    assert {name: n for name, n in counts.items() if n} == ({} if reason == "frozen" else {reason: 1})
    assert unresolved == ([] if reason != "unresolved_name" else sorted({home, away} - {*NAMES, "Outer Owls"}))


def test_a_game_listed_twice_or_frozen_before_is_not_frozen(history):
    table, source, *_ = names(history, waiting(1, 9001, 9012, TIP))
    rows = {str(n): dict(event_id=str(n), home=NAMES[0], away=NAMES[11], start=TIP, captured=NOW - HOUR, moneyline=None)
            for n in (5, 6)}
    assert live.choose((NOW - HOUR, rows), table, source, [], NOW)[:2] == ([], Counter(ambiguous_event=2))
    one = {"5": rows["5"]}
    old = dict(event_id="NCAAM_1", bulletin_event_id="9", home=code(0), away=code(11), start_utc=TIP.isoformat())
    for change in ({}, dict(event_id="NCAAM_7"), dict(event_id="NCAAM_7", bulletin_event_id="5", start_utc="2027-01-01T00:00:00+00:00")):
        chosen, counts, _ = live.choose((NOW - HOUR, one), table, source, [dict(old, **change)], NOW)
        assert not chosen and counts["already_frozen"] == 1


def test_rate_warns_below_the_limit(place, history, capsys):
    work, ledger, odds = place
    rows = [event(n, f"Nobody {n}", "No One", TIP) for n in range(10, 14)]
    snapshot(odds, NOW - HOUR, *rows, *(event(n, NAMES[2], "Outer Owls", TIP) for n in range(20, 26)))
    counts = forecast(place)
    assert live.match_rate(counts) == (.6, 10) and counts["unresolved_names"][0] == "No One"
    assert "::warning::US college: only 60% of 10 bulletin games" in capsys.readouterr().out


# Whole stage.

def test_run_freezes_settles_and_passes_the_checks(place, history, capsys):
    work, ledger, odds = place
    counts = forecast(place)
    assert (counts["frozen"], counts["forecasts"], counts["open"], counts["old_bulletin"]) == (2, 2, 2, 0)
    accept(place)
    name = live.stamp(NOW)
    assert files(ledger) == ["budget.json", f"check_{name}.json", f"forecasts/{name}.json", "latest.json", "latest.md"]
    record = json.loads((ledger / f"forecasts/{name}.json").read_text(encoding="utf-8"))
    fixture, prediction = record["forecasts"][0]["fixture"], record["forecasts"][0]["prediction"]
    assert (fixture["event_id"], fixture["home_name"], fixture["bulletin_event_id"]) == ("NCAAM_1", "Alpha Ants", "1")
    assert prediction["selection_eligible"] and "team_history" not in json.dumps(record)
    # The same artifact again changes nothing.
    accept(place)

    # Next day: one game is final, the other never was; the bulletin lists the first pair again.
    later = NOW + DAY
    result = dict(mac_id="NCAAM_1", lig="NCAAM", sezon="2026-27", tarih_utc=TIP, ev=code(0), dep=code(11), ev_skor=91,
                  dep_skor=64, tarafsiz_saha=False)
    longer = pd.concat([history, pd.DataFrame([result])], ignore_index=True)
    longer["tarih_utc"] = longer.tarih_utc.dt.as_unit("ns")
    snapshot(odds, later - HOUR, event(3, NAMES[11], NAMES[0], later + 12 * HOUR))
    fetched(work, archive(longer, waiting(2, 9002, 9011, TIP), waiting(3, 9012, 9001, later + 12 * HOUR), updated=later - HOUR / 6))
    counts = forecast(place, later)
    assert (counts["frozen"], counts["settled"], counts["open"], counts["forecasts"]) == (1, 1, 2, 3)
    accept(place, later + HOUR)
    report = CheckReader().read(live.last_check(ledger)[0])
    final = report["settlements"][0]["games"][0]
    assert (final["event_id"], final["actual_home"], final["actual_away"]) == ("NCAAM_1", 91, 64)
    assert final["event_id"] in set(longer.mac_id) and report["settlements"][0]["games"][1]["status"] == "pending"
    # The form the scorecard reads, and the odds found through the bulletin's own names.
    records = list(live.read_records(ledger).values())
    book = MarketBook("basketball", [json.loads(path.read_text(encoding="utf-8")) for path in sorted(odds.glob("*.json"))],
                      [item["fixture"] for item in records[0]["forecasts"]])
    games, _, availability = _basketball_games(records, [report], book)
    assert len(games) == 1
    assert availability["NCAAM"] == {"scored": 1, "pending": 2}
    assert book.coverage()["NCAAM"]["matched"] == 1

    # The source corrects the final: the settlement stays and the difference is counted.
    third = later + DAY
    longer.loc[longer.mac_id == "NCAAM_1", "ev_skor"] = 60
    fetched(work, archive(longer, updated=third - HOUR / 6))
    counts = forecast(place, third)
    assert (counts["changed_after_settlement"], counts["settled"], counts["old_bulletin"], counts["frozen"]) == (1, 1, 1, 0)
    accept(place, third + HOUR)
    assert CheckReader().read(live.last_check(ledger)[0])["settlements"][0]["games"][0] == final
    out = capsys.readouterr().out
    assert KEY not in out and "NCAAM_" not in out and "Ants" not in out and "91" not in out


def test_a_final_raises_the_teams_history_by_one_game(history):
    longer = pd.concat([history, history.tail(1).assign(mac_id="NCAAM_9999", tarih_utc=NOW - HOUR)], ignore_index=True)
    team, other = longer.ev.iloc[-1], longer.dep.iloc[-1]
    game = [live.Game("NCAAM_7", NOW + DAY, (team, other), False, "scheduled")]
    assert live.season_fit(history, game, 2027) != live.season_fit(longer, game, 2027)


@pytest.mark.parametrize("change,kind", [(None, "open"), (dict(tarih_utc=TIP + 2 * DAY), "needs_review"),
                                         (dict(ev=code(5)), "needs_review")])
def test_postponed_and_moved_games_stay_open(place, history, change, kind):
    work, ledger, odds = place
    forecast(place)
    accept(place)
    later = NOW + 4 * DAY
    row = dict(mac_id="NCAAM_1", lig="NCAAM", sezon="2026-27", tarih_utc=TIP, ev=code(0), dep=code(11), ev_skor=91, dep_skor=64,
               tarafsiz_saha=False)
    longer = pd.concat([history, pd.DataFrame([row | change])], ignore_index=True) if change else history
    longer["tarih_utc"] = longer.tarih_utc.dt.as_unit("ns")
    fetched(work, archive(longer, updated=later - HOUR / 6))
    counts = forecast(place, later)
    assert counts["settled"] == 0 and counts["open"] == 2 and counts["needs_review"] == (kind == "needs_review")
    assert counts["overdue"] == 2 - counts["needs_review"]


@pytest.mark.parametrize("minimum", [0.0, .75])
def test_minimum_confidence(place, monkeypatch, minimum):
    # An away favourite below the limit and a home favourite above it.
    values = iter((dict(p=.26, margin=-6.), dict(p=.76, margin=6.)))
    original = live.season_fit
    monkeypatch.setattr(live, "season_fit", lambda *args: {
        name: dict(value, **next(values)) for name, value in original(*args).items()})
    monkeypatch.setattr(live, "MIN_CONFIDENCE", minimum)
    counts = forecast(place)
    assert (counts["frozen"], counts["below_confidence"]) == ((2, 0) if minimum == 0 else (1, 1))
    assert live.match_rate(counts) == (1., 2)


def test_same_inputs_give_the_same_bytes(place):
    def read():
        return {name: (place[0] / "public" / name).read_bytes() for name in files(place[0] / "public")}
    forecast(place)
    first = read()
    forecast(place)
    assert read() == first


def test_gate_late_fit_and_old_archive(place, history, monkeypatch):
    work, ledger, odds = place
    with pytest.raises(live.LiveError, match="not updated"):
        forecast(place, NOW + 7 * HOUR)
    assert json.loads((work / "public/latest.json").read_text(encoding="utf-8"))["forecast"] is None
    # The fit ends after the tip-off.
    times = iter([NOW] + [TIP + HOUR] * 5)
    daily.forecast(work, ledger, odds, KEY, lambda: next(times))
    counts = json.loads((work / "public/latest.json").read_text(encoding="utf-8"))["forecast"]
    assert (counts["started"], counts["frozen"]) == (2, 0) and not (work / "public/forecasts").exists()
    # A team without recent games fails the unchanged data gate.
    short = history[~(history.ev.eq(code(0)) | history.dep.eq(code(0))) | (history.sezon != "2026-27")]
    short = short[~(short.ev.eq(code(0)) | short.dep.eq(code(0))) | (short.sezon == "2024-25")].reset_index(drop=True)
    fetched(work, archive(short, waiting(1, 9001, 9012, TIP), waiting(2, 9002, 9011, TIP)))
    counts = forecast(place)
    assert (counts["gate_refused"], counts["frozen"]) == (1, 1)


def resealed(value):
    payload = {name: item for name, item in value.items() if name != "payload_sha256"}
    return dict(payload, payload_sha256=prospective.hashlib.sha256(prospective.canonical(payload)).hexdigest())


def test_refresh_refuses_every_changed_file(place):
    work, ledger, odds = place
    forecast(place)
    public, before = work / "public", files(ledger)
    record_path, check_path = next((public / "forecasts").iterdir()), next(public.glob("check_*.json"))
    record, check = record_path.read_text(encoding="utf-8"), check_path.read_text(encoding="utf-8")

    def refused(now=NOW + HOUR):
        with pytest.raises((live.LiveError, store.StoreError, ValueError, KeyError, TypeError)):
            accept(place, now)
        assert files(ledger) == before

    for path, value in (("fixture", dict(home_name="Secretville")), ("fixture", dict(extra="80-70")),
                        ("fixture", dict(start_utc=(TIP + HOUR).isoformat())), ("fixture", dict(bulletin_event_id="2")),
                        ("prediction", dict(az_veri=["Secretville"])), ("prediction", dict(note="80-70")),
                        ("prediction", dict(selection_eligible=False)), ("prediction", dict(ev_kazanir=1.2)),
                        ("prediction", dict(uzatma=5))):
        changed = json.loads(record)
        changed["forecasts"][0][path].update(value)
        changed = resealed(changed)
        record_path.write_text(live.full_text(changed), encoding="utf-8")
        check_path.write_text(check.replace(json.loads(record)["payload_sha256"], changed["payload_sha256"]), encoding="utf-8")
        refused()
    # A repeated key would hide text from the parser.
    record_path.write_text(record.replace("{", '{"spec": "80-70",', 1), encoding="utf-8")
    check_path.write_text(check, encoding="utf-8")
    refused()
    record_path.write_text(record, encoding="utf-8")
    for change in (lambda value: value["settlements"][0]["games"].pop(), lambda value: value.update(extra=1),
                   lambda value: value["settlements"][0]["games"][0].update(actual_home=80)):
        value = json.loads(check)
        change(value)
        check_path.write_text(live.full_text(value), encoding="utf-8")
        refused()
    check_path.unlink()
    refused()
    check_path.write_text(check, encoding="utf-8")
    daily.write(public, "extra.json", "{}")
    refused()
    (public / "extra.json").unlink()
    refused(NOW + 2 * DAY)
    accept(place)
    record_path.write_text(record + "\n", encoding="utf-8")
    before = files(ledger)
    refused()


def test_refresh_refuses_a_rewritten_settlement(place, history):
    work, ledger, odds = place
    forecast(place)
    accept(place)
    later = NOW + DAY
    row = dict(mac_id="NCAAM_1", lig="NCAAM", sezon="2026-27", tarih_utc=TIP, ev=code(0), dep=code(11), ev_skor=91, dep_skor=64,
               tarafsiz_saha=False)
    longer = pd.concat([history, pd.DataFrame([row])], ignore_index=True)
    longer["tarih_utc"] = longer.tarih_utc.dt.as_unit("ns")
    fetched(work, archive(longer, updated=later - HOUR / 6))
    forecast(place, later)
    records, (_, previous) = live.read_records(ledger), live.last_check(ledger)
    path = next((work / "public").glob("check_*.json"))
    shutil.copy(path, ledger / path.name)
    report = CheckReader().read(ledger / path.name)
    live.check_report(report, records, previous, later + HOUR)
    for change in (dict(actual_home=90), dict(winner_correct=5), dict(result_source="https://elsewhere.invalid")):
        bad = json.loads(json.dumps(report))
        bad["settlements"][0]["games"][0].update(change)
        with pytest.raises(live.LiveError, match="settlement"):
            live.check_report(bad, records, previous, later + HOUR)
        # Once recorded, neither another score nor its removal passes.
        with pytest.raises(live.LiveError, match="changed settlement"):
            live.check_report(bad, records, report, later + HOUR)
    with pytest.raises(live.LiveError, match="changed settlement"):
        live.check_report(dict(previous, checked_at_utc=later.isoformat(), settlements=[
            dict(batch, checked_at_utc=later.isoformat()) for batch in previous["settlements"]]), records, report, later + HOUR)


def test_status_names_must_stand_in_the_bulletin(place):
    work, ledger, odds = place
    snapshot(odds, NOW - HOUR, event(9, "Nobody", "No | One", TIP))
    forecast(place)
    accept(place)
    page = (ledger / "latest.md").read_text(encoding="utf-8")
    assert "Nobody" in page and "No   One" in page and "| unresolved name | 1 |" in page
    path = work / "public/latest.json"
    latest = json.loads(path.read_text(encoding="utf-8"))
    for change in (dict(unresolved_names=["Secretville 80-70"]), dict(frozen=-1), dict(frozen="80-70"), dict(team=1)):
        daily.write_status(work / "public", latest | dict(forecast=latest["forecast"] | change))
        with pytest.raises(store.StoreError, match="malformed"):
            accept(place)


# Served-population read.

def test_read_is_aggregate_uses_the_last_price_and_is_written_once(place, history, monkeypatch):
    work, ledger, odds = place
    current = history[(history.sezon == "2026-27") & ~history.tarafsiz_saha]
    fields = {code(i): name for i, name in enumerate(NAMES)}
    for hours, home_odds in ((30, 9.0), (3, 1.2)):
        for day, games in current.groupby(current.tarih_utc.dt.floor("D")):
            snapshot(odds, day - hours * HOUR + 20 * HOUR, *(
                event(row.mac_id, fields[row.ev], fields[row.dep], row.tarih_utc,
                      moneyline=dict(home_odds=home_odds, away_odds=4.0) if i % 2 else None)
                for i, row in enumerate(games.itertuples())))
    # Captured after the start: never used.
    snapshot(odds, NOW - 4 * HOUR, *(event(row.mac_id, fields[row.ev], fields[row.dep], row.tarih_utc,
                                           moneyline=dict(home_odds=9.0, away_odds=1.1)) for row in current.itertuples()))
    with monkeypatch.context() as other:
        other.setattr(live, "READ_SEASON", 2028)
        assert forecast(place)["read_games"] == 0
    counts = forecast(place)
    assert counts["read_games"] == len(current)
    path = work / "public/primary_read.json"
    if not path.exists():
        monkeypatch.setattr(live, "READ_PICKS", 5)
        forecast(place)
    value = json.loads(path.read_text(encoding="utf-8"))
    expected = walk_forward("NCAAM", history).set_index("mac_id").loc[current.mac_id]
    served = value["all_games"]["n"]
    assert served + value["gate_refused"] == len(current) and value["gate_refused"] < 40
    late = expected.tail(served)
    assert value["all_games"]["hits"] == int(((late.p >= .5) == late.y).sum())
    assert value["picks_75"]["n"] == int((np.maximum(late.p, 1 - late.p) >= .75).sum())
    priced = [row for day, games in current.groupby(current.tarih_utc.dt.floor("D"))
              for i, row in enumerate(games.itertuples()) if i % 2 and row.mac_id in late.index]
    assert value["priced_market"]["n"] == len(priced)
    assert value["priced_market"]["hits"] == sum(row.ev_skor > row.dep_skor for row in priced)
    assert "NCAAM_" not in path.read_text(encoding="utf-8")
    accept(place)
    fetched(work, archive(history, updated=NOW + HOUR))
    assert forecast(place, NOW + 2 * HOUR)["read_games"] == 0 and not path.exists()


def test_read_rule_and_small_cells():
    assert live.read_decision(live.cell(200, 120)) == dict(picks_enough=True, list_blocked=True)
    assert live.read_decision(live.cell(200, 150)) == dict(picks_enough=True, list_blocked=False)
    assert live.read_decision(live.cell(99, 20)) == dict(picks_enough=False, list_blocked=False)
    assert live.cell(9, 5) == dict(n=9)


def test_archive_from_before_other_teams_were_kept(history):
    made = archive(history)
    made.outsiders = {}
    assert store.unpack(store.pack(made)).outsiders == {}
    raw = store.pack(archive(history))
    assert store.unpack(raw).outsiders == {2027: [dict(id=1, school="Outer", mascot="Owls")]}


def test_bulletin_maps_the_league_and_refuses_an_on_demand_forecast(tmp_path, monkeypatch):
    assert iddaa.LEAGUES[iddaa.key(LEAGUE)] == "NCAAM"
    monkeypatch.chdir(tmp_path)
    now = pd.Timestamp.now(tz="UTC")
    target = tmp_path / "data/bulten/latest.json"
    target.parent.mkdir(parents=True)
    target.write_text(json.dumps(dict(captured_at_utc=now.isoformat(), events=[
        event(1, "A", "B", now + DAY, model_league="NCAAM")])), encoding="utf-8")
    with pytest.raises(ValueError, match="private archive"):
        bulletin.predict_event("1")
