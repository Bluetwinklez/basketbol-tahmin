"""Sealed US college archive, call budget and the ncaa job; synthetic rows, no network."""
import importlib.util
import json
import re
from collections import Counter
from pathlib import Path

import pandas as pd
import pytest

from bbtahmin import ncaa_store as store
from bbtahmin.veri import ncaa

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("ncaa_daily", ROOT / "scripts/ncaa_daily.py")
daily = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(daily)

ODDS = ROOT / "data/observations/odds"
KEY = "synthetic-test-key-" + "x" * 32
NOW = pd.Timestamp("2027-01-10T14:00Z")
DAY = pd.Timedelta(days=1)
TEAMS = range(9001, 9013)


@pytest.fixture(autouse=True)
def small_league(monkeypatch):
    monkeypatch.setattr(ncaa, "DIVISION_ONE_TEAMS", (10, 14))
    monkeypatch.setattr(ncaa, "MIN_SEASON_GAMES", 1)


def game(number, when, **changes):
    when = pd.Timestamp(when)
    season = ncaa.season_of(when)
    return dict(dict(id=number, seasonLabel=f"{season - 1}{season}", season=season, seasonType="regular",
                     startDate=when.strftime("%Y-%m-%dT%H:%M:%S.000Z"), startTimeTbd=False, neutralSite=False,
                     gameType="STD", status="final", homeTeamId=9001, homePoints=80, awayTeamId=9002, awayPoints=70,
                     homeTeam="Secretville"), **changes)


class Source:
    """Serves games by window and records the requests."""

    def __init__(self, *games, fail=None):
        self.games, self.fail, self.calls, self.asked = list(games), fail, 0, []

    def get(self, path, season, startDateRange=None, endDateRange=None):
        self.calls += 1
        self.asked.append((path, season, startDateRange, endDateRange))
        if self.fail:
            raise self.fail
        if path == "/teams":
            return [dict(id=team, school="Secretville", conference="ACC", colors=None) for team in TEAMS] \
                + [dict(id=1, school="Elsewhere", conference=None)]
        start, end = pd.Timestamp(startDateRange), pd.Timestamp(endDateRange)
        return [row for row in self.games if start <= pd.Timestamp(row["startDate"]) <= end]


def history():
    return [game(season, f"{season - 1}-12-01T18:00Z") for season in ncaa.live_seasons(NOW)]


def archive(updated=NOW - DAY, *games):
    made, _ = ncaa.rebuild(Source(*history(), *games), updated)
    return made


def budget(calls=0, last=None, month="2027-01"):
    return store.Budget(month, calls, last)


@pytest.fixture
def place(tmp_path):
    work, ledger = tmp_path / "work", tmp_path / "ledger"
    daily.write(ledger, "budget.json", budget(85).text())
    return work, ledger


def public(work):
    return json.loads((work / "public/latest.json").read_text(encoding="utf-8"))


def test_sealed_archive_round_trip_hides_its_content(tmp_path):
    made = archive(NOW, game(7, NOW + DAY, status="scheduled", homePoints=None, awayPoints=None))
    path = tmp_path / "archive.bin"
    store.save_archive(path, made, KEY)
    back = store.load_archive(path, KEY + "\n")
    pd.testing.assert_frame_equal(back.games, made.games)
    assert (back.teams, back.waiting, back.updated) == (made.teams, made.waiting, made.updated)
    blob = path.read_bytes()
    assert all(text not in blob for text in (b"Secretville", b"NCAAM", b"PAR1", b"facts.json"))
    assert store.seal(b"a", KEY) != store.seal(b"a", KEY)


def test_sealed_bytes_that_were_changed_do_not_open():
    blob = store.seal(b"content", KEY)
    flipped = [blob[:i] + bytes([blob[i] ^ 1]) + blob[i + 1:] for i in (0, 9, 25, len(blob) - 1)]
    for bad in (*flipped, blob[:-1], blob[:20], b""):
        with pytest.raises(store.StoreError, match="cannot be opened"):
            store.open_(bad, KEY)
    for key, name in ((KEY + "y", "archive"), (KEY, "budget")):
        with pytest.raises(store.StoreError, match="cannot be opened"):
            store.open_(blob, key, name)
    for key in ("", None, "short"):
        with pytest.raises(store.StoreError, match="too short"):
            store.seal(b"content", key)


@pytest.mark.parametrize("damage", [
    lambda a: setattr(a, "games", a.games.assign(ev_skor=a.games.dep_skor)), lambda a: a.teams.pop(2022),
    lambda a: setattr(a, "games", a.games.assign(mac_id="NCAAM_1")), lambda a: a.waiting.append({"id": 3}),
    lambda a: a.games.drop(columns="ev", inplace=True)])
def test_damaged_archive_is_refused_without_its_content(damage):
    made = archive()
    damage(made)
    try:
        raw = store.pack(made)
    except KeyError:
        raw = b"PK Secretville"
    with pytest.raises(store.StoreError, match="damaged") as caught:
        store.unpack(raw)
    assert caught.value.__context__ is None and "NCAAM" not in str(caught.value)


@pytest.mark.parametrize("damage", [None, "flip", "cut", "key"])
def test_unusable_archive_leads_to_a_rebuild(place, damage, capsys):
    work, ledger = place
    path = work / "archive/archive.bin"
    store.save_archive(path, archive(), KEY + "z" if damage == "key" else KEY)
    blob = path.read_bytes()
    if damage == "flip":
        path.write_bytes(blob[:-1] + bytes([blob[-1] ^ 1]))
    if damage == "cut":
        path.write_bytes(blob[:100])
    expected = ("rebuild", 60) if damage else ("update", ncaa.UPDATE_CALLS)
    assert daily.reserve(work, ledger, KEY, NOW) == expected
    assert ("a rebuild is needed" in capsys.readouterr().out) == bool(damage)


def test_budget_limits():
    allowed = budget(949)
    allowed.reserve(ncaa.UPDATE_CALLS, NOW)
    assert allowed.calls == 957 and allowed.last_rebuild is None
    with pytest.raises(store.Refused) as caught:
        budget(950).reserve(8, NOW)
    assert caught.value.status == "refused_month"
    budget(840).reserve(60, NOW, rebuild=True)
    with pytest.raises(store.Refused):
        budget(841).reserve(60, NOW, rebuild=True)
    last = NOW - 7 * DAY
    budget(0, last.isoformat()).reserve(60, NOW, rebuild=True)
    with pytest.raises(store.Refused) as caught:
        budget(0, (last + pd.Timedelta(seconds=1)).isoformat()).reserve(60, NOW, rebuild=True)
    assert caught.value.status == "refused_recent_rebuild"


def test_worst_month_stays_below_the_limit():
    count, calls = budget(), 0
    for hour in range(31 * 24):
        now = pd.Timestamp("2027-01-01T00:00Z") + pd.Timedelta(hours=hour)
        for rebuild, cost in ((True, 60), (False, ncaa.UPDATE_CALLS)):
            try:
                count.reserve(cost, now, rebuild)
                calls += cost
            except store.Refused:
                pass
    assert 900 < calls == count.calls < 1000


@pytest.mark.parametrize("text", ["", "[]", "{}", '{"month": "2027-01", "calls": -1, "last_rebuild_utc": null}',
                                  '{"month": "2027-02", "calls": 1, "last_rebuild_utc": null}',
                                  '{"month": "2027-01", "calls": true, "last_rebuild_utc": null}',
                                  '{"month": "2027-01", "calls": 1, "last_rebuild_utc": "2027-01-12T00:00:00+00:00"}',
                                  '{"month": "2027-01", "calls": 1, "last_rebuild_utc": "2027-01-02"}',
                                  '{"month": "2027-01", "calls": 1, "last_rebuild_utc": null, "x": 1}'])
def test_malformed_budget_is_refused(text):
    with pytest.raises(store.StoreError, match="malformed"):
        store.Budget.parse(text, NOW)


def test_count_survives_a_lost_refresh_and_a_lost_cache(place):
    work, ledger = place
    store.save_archive(work / "archive/archive.bin", archive(), KEY)
    daily.reserve(work, ledger, KEY, NOW)
    # The refresh job failed: the repository still says 85, the sealed copy says 93.
    assert daily.reserve(work, ledger, KEY, NOW)[0] == "update"
    assert json.loads((work / "public/budget.json").read_text(encoding="utf-8"))["calls"] == 85 + 2 * ncaa.UPDATE_CALLS
    # Published, then the cache is lost.
    daily.accept(work / "public", ledger, ODDS, ROOT, NOW)
    (work / "budget/budget.bin").unlink()
    assert store.load_budget(ledger / "budget.json", work / "budget/budget.bin", KEY, NOW)[0].calls == 101
    # An unreadable copy does not reset the other one; without any copy nothing runs.
    (work / "budget/budget.bin").write_bytes(b"junk")
    assert store.load_budget(ledger / "budget.json", work / "budget/budget.bin", KEY, NOW)[0].calls == 101
    (ledger / "budget.json").write_text("junk", encoding="utf-8")
    with pytest.raises(store.StoreError, match="No readable call budget"):
        daily.reserve(work, ledger, KEY, NOW)


def test_new_month_starts_at_zero_and_keeps_the_rebuild_date(place):
    work, ledger = place
    last = pd.Timestamp("2027-01-30T00:00Z").isoformat()
    daily.write(ledger, "budget.json", budget(940, last).text())
    made, _ = store.load_budget(ledger / "budget.json", work / "none", KEY, pd.Timestamp("2027-02-01T00:00Z"))
    assert made == budget(0, last, "2027-02")


def test_calls_are_counted_before_the_first_request(place):
    work, ledger = place
    assert daily.reserve(work, ledger, KEY, NOW) == ("rebuild", 60)
    sealed = json.loads(store.open_((work / "budget/budget.bin").read_bytes(), KEY, "budget"))
    assert sealed["calls"] == 145 and sealed["last_rebuild_utc"] == NOW.isoformat()
    assert public(work)["status"] == "failed"
    source = Source(fail=ncaa.SourceError("/games: HTTP 500"))
    with pytest.raises(ncaa.SourceError):
        daily.fetch(work, source, "rebuild", KEY, NOW)
    assert public(work)["status"] == "failed" and not (work / "archive/archive.bin").exists()
    # The failed rebuild still counts.
    assert daily.reserve(work, ledger, KEY, NOW + DAY) == ("none", 0)
    assert public(work)["status"] == "refused_recent_rebuild"


def test_rebuild_then_updates(place, capsys):
    work, ledger = place
    daily.reserve(work, ledger, KEY, NOW)
    source = Source(*history())
    daily.fetch(work, source, "rebuild", KEY, NOW)
    assert source.calls == 8 * 6 + 4 and public(work)["status"] == "rebuilt" and public(work)["history_games"] == 9
    later = NOW + DAY
    assert daily.reserve(work, ledger, KEY, later) == ("update", ncaa.UPDATE_CALLS)
    source = Source(*history(), game(50, NOW), game(51, later + DAY, status="scheduled"))
    daily.fetch(work, source, "update", KEY, later)
    assert source.calls == 1 and source.asked[0][1:] == (2027, "2027-01-07T00:00:00Z", "2027-01-13T23:59:59Z")
    latest = public(work)
    assert (latest["new_finals"], latest["upcoming"], latest["history_games"]) == (1, 1, 10)
    assert daily.parse_status(json.dumps(latest), later) == latest
    out = capsys.readouterr().out
    assert "Secretville" not in out and "NCAAM" not in out and KEY not in out


def test_finals_are_merged_once_and_corrections_do_not_block():
    made = archive(NOW - DAY, game(50, NOW - 2 * DAY))
    source = Source(game(50, NOW - 2 * DAY, homePoints=81), game(52, NOW - DAY))
    for new in (1, 0):
        made, counts = ncaa.update(source, made, NOW)
        assert (counts["new_finals"], counts["changed_finals"]) == (new, 1)
    assert made.games.mac_id.is_unique and made.games.tarih_utc.is_monotonic_increasing
    assert made.games.set_index("mac_id").ev_skor["NCAAM_50"] == 80 and made.updated == NOW
    for undone in (dict(status="in_progress"), dict(status="cancelled"), dict(homePoints=None)):
        after, counts = ncaa.update(Source(game(50, NOW - 2 * DAY, **undone)), made, NOW)
        assert counts["changed_finals"] == 1 and len(after.games) == len(made.games) and not after.waiting


def test_window_reaches_games_that_were_not_final():
    late = game(60, NOW - 2 * DAY, status="in_progress", homePoints=None)
    made, counts = ncaa.update(Source(late), archive(), NOW)
    assert counts["overdue"] == 1 and len(made.waiting) == 1
    # Ten days on, with an update every day, the open game is still inside the window.
    for day in range(1, 11):
        made, _ = ncaa.update(Source(late), made, NOW + day * DAY)
    final = game(60, NOW - 2 * DAY)
    made, counts = ncaa.update(Source(final), made, NOW + 11 * DAY)
    assert counts["new_finals"] == 1 and counts["overdue"] == 0
    assert ncaa.update_window(made, NOW + 12 * DAY)[0] == (NOW + 8 * DAY).floor("D")
    # A game that never gets a final is given up after MAX_BACK.
    made, _ = ncaa.update(Source(game(61, NOW, status="in_progress")), made, NOW + DAY)
    for day in range(2, 34):
        made, _ = ncaa.update(Source(game(61, NOW, status="in_progress")), made, NOW + day * DAY)
    assert not made.waiting


def test_window_widens_after_missed_updates_and_then_gives_way_to_a_rebuild():
    made = archive(NOW - 20 * DAY)
    start, end = ncaa.update_window(made, NOW)
    assert start == (NOW - 23 * DAY).floor("D") and end == (NOW + 2 * DAY).ceil("D")
    assert not ncaa.stale(made, NOW) and ncaa.stale(made, NOW + 8 * DAY)
    assert end - start <= ncaa.MAX_BACK + 4 * DAY


def test_between_seasons_nothing_is_asked():
    made = archive()
    source, summer = Source(), pd.Timestamp("2027-08-01T12:00Z")
    after, counts = ncaa.update(source, made, summer)
    assert source.calls == 0 and after.updated == summer and len(after.games) == len(made.games)
    autumn = pd.Timestamp("2027-11-05T12:00Z")
    after, counts = ncaa.update(source := Source(game(70, autumn - DAY)), after, autumn)
    assert [item[:2] for item in source.asked] == [("/games", 2028), ("/teams", 2028)] and counts["new_finals"] == 1


def test_archive_without_the_other_teams_asks_for_them_once():
    made = archive()
    assert [row["id"] for row in made.outsiders[2027]] == [1] and 1 not in {row["id"] for row in made.teams[2027]}
    made.outsiders = {}
    teams = made.teams
    for asked in (["/games", "/teams"], ["/games"]):
        made, _ = ncaa.update(source := Source(game(50, NOW - DAY)), made, NOW)
        assert [item[0] for item in source.asked] == asked and made.teams == teams and 2027 in made.outsiders


def test_one_defective_row_is_left_out_and_many_stop_the_update():
    made = archive()
    bad = [game(80 + i, NOW - DAY, status="finished") for i in range(7)]
    after, counts = ncaa.update(Source(game(50, NOW - DAY), game(51, NOW - DAY, homePoints=None), bad[0]), made, NOW)
    assert (counts["new_finals"], counts["defective_rows"], len(after.waiting)) == (1, 2, 1)
    with pytest.raises(ncaa.SourceError, match="7 of 8 rows are defective: unknown status: 7") as caught:
        ncaa.update(Source(game(50, NOW - DAY), *bad), made, NOW)
    assert "Secretville" not in str(caught.value)


def test_rebuild_refuses_a_cut_season_and_counts_its_calls():
    with pytest.raises(ncaa.SourceError, match="2021-22: too few finals"):
        ncaa.rebuild(Source(*[row for row in history() if row["season"] != 2022]), NOW)
    assert ncaa.rebuild_calls(NOW) == 60 and ncaa.rebuild_calls(pd.Timestamp("2028-04-01T00:00Z")) == 66


def test_accept_takes_only_checked_counts(tmp_path):
    source, ledger = tmp_path / "source", tmp_path / "ledger"
    daily.write(ledger, "budget.json", budget(200, (NOW - DAY).isoformat()).text())
    daily.write(source, "budget.json", budget(93).text())
    daily.write_status(source, daily.status(NOW, "updated"))
    daily.accept(source, ledger, ODDS, ROOT, NOW)
    # An artifact of an older attempt lowers neither the count nor the status.
    assert store.Budget.parse((ledger / "budget.json").read_text(encoding="utf-8"), NOW) == budget(200, (NOW - DAY).isoformat())
    daily.write_status(source, daily.status(NOW - DAY, "failed"))
    daily.accept(source, ledger, ODDS, ROOT, NOW)
    assert sorted(path.name for path in ledger.iterdir()) == ["budget.json", "latest.json", "latest.md"]
    before = (ledger / "latest.json").read_bytes()
    assert json.loads(before)["status"] == "updated"
    for bad in (dict(status="Secretville"), dict(new_finals="80-70"), dict(team="Secretville"), dict(calls=-1),
                dict(checked_at_utc="2027-01-12T00:00:00+00:00"), dict(last_success_utc=5)):
        daily.write(source, "latest.json", json.dumps(daily.status(NOW, "updated") | bad))
        with pytest.raises(store.StoreError, match="malformed"):
            daily.accept(source, ledger, ODDS, ROOT, NOW)
    (source / "latest.json").unlink()
    with pytest.raises(store.StoreError, match="missing"):
        daily.accept(source, ledger, ODDS, ROOT, NOW)
    assert (ledger / "latest.json").read_bytes() == before


def test_foreign_errors_are_withheld(capsys):
    def broken():
        raise KeyError("NCAAM_123 Secretville 80-70")
    with pytest.raises(SystemExit) as caught:
        daily.guarded(broken)
    out = capsys.readouterr().out
    assert caught.value.__context__ is None and "KeyError at" in out and "Secretville" not in out


def test_published_budget_is_readable():
    store.Budget.parse((ROOT / "data/ncaa_ledger/budget.json").read_text(encoding="utf-8"),
                       pd.Timestamp.now(tz="UTC"))


WORKFLOW = (ROOT / ".github/workflows/sports-data.yml").read_text(encoding="utf-8")
JOB = WORKFLOW.split("\n  ncaa:\n")[1].split("\n  refresh:\n")[0]
REFRESH = WORKFLOW.split("\n  refresh:\n")[1].split("\n  publish:\n")[0]


def test_job_keeps_the_key_and_the_rows_inside():
    assert WORKFLOW.count("secrets.") == JOB.count("secrets.CBBD_API_KEY") == 3
    assert "github.ref == 'refs/heads/main'" in JOB and "permissions:" not in JOB and ": write" not in JOB
    steps = re.split(r"\n      - ", JOB)
    for step in steps:
        if "secrets." in step:
            assert "run: python scripts/ncaa_daily.py" in step and "uses:" not in step
        if "actions/cache" in step:
            assert re.search(r"path: \$\{\{ runner\.temp \}\}/ncaa/(archive|budget)\n", step)
        if "upload-artifact" in step:
            assert re.findall(r"path: (.+)", step) == ["${{ runner.temp }}/ncaa/public"]
    order = [JOB.index(text) for text in ("id: ncaa_reserve", "id: ncaa_confirm", "id: ncaa_fetch",
                                            "key: ncaa-archive-v1-${{ github.run_id }}-${{ github.run_attempt }}\n      # After",
                                            "id: ncaa_forecast", "upload-artifact")]
    assert order == sorted(order) and "lookup-only: true" in JOB and "fail-on-cache-miss: true" in JOB
    assert "steps.ncaa_confirm.outcome == 'success'" in JOB.split("id: ncaa_fetch")[1]


def test_job_cannot_hold_back_the_refresh():
    assert "needs: [gate, ncaa]" in REFRESH
    assert "if: ${{ !cancelled() && needs.gate.outputs.needed != 'false' }}" in REFRESH
    assert "continue-on-error: true" in JOB.split("steps:")[0]
    limits = [int(text) for text in re.findall(r"timeout-minutes: (\d+)", JOB)]
    assert len(limits) == 1 + len(re.split(r"\n      - ", JOB)) - 1 and sum(limits[1:]) < limits[0] <= 30
    steps = {step.split("id: ")[1].split()[0]: step for step in REFRESH.split("      - name: ") if "        id: " in step}
    for name in ("ncaa_counts", "ncaa_accept"):
        assert "continue-on-error: true" in steps[name] and "timeout-minutes: 2" in steps[name]
    assert all("ncaa" not in step for name, step in steps.items() if not name.startswith("ncaa"))
    surface = REFRESH.split("Surface incomplete source refresh")[1]
    assert "ncaa" not in surface
