"""US college collector and evaluation on synthetic rows; nothing here uses the network."""
import importlib.util
import io
import json
import re
import urllib.error
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from bbtahmin.competition_model import walk_forward
from bbtahmin.veri import ncaa

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("evaluate_us_college", ROOT / "scripts/evaluate_us_college.py")
study = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(study)

NOW = pd.Timestamp("2027-01-01T12:00Z")
TEAMS = set(range(9001, 9013))
SECRET = "sekret-Key123"


def row(**changes):
    return dict(dict(id=555001, seasonLabel="20252026", season=2026, seasonType="regular",
                     startDate="2025-11-20T00:00:00.000Z", startTimeTbd=False, neutralSite=False, gameType="STD",
                     status="final", homeTeamId=9001, homePoints=80, awayTeamId=9002, awayPoints=70), **changes)


def frame_of(*rows):
    return ncaa.games_frame({2026: list(rows)}, {2026: TEAMS})


class Response(io.BytesIO):
    length = 0


def client(answers, **options):
    """A client whose transport returns or raises the given answers in order; records the requests."""
    requests, queue = [], list(answers)

    def opener(request, timeout):
        requests.append(request)
        answer = queue.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return Response(answer if isinstance(answer, bytes) else json.dumps(answer).encode())
    made = ncaa.Client(SECRET, opener=opener, sleep=options.pop("sleep", lambda _: None), **options)
    made.requests = requests
    return made


def http_error(code, **headers):
    return urllib.error.HTTPError("https://example.invalid", code, SECRET, headers, None)


def season_rows(season, games=170, teams=sorted(TEAMS)):
    """A synthetic season: strengths differ by team, every ninth game is neutral, several games a day."""
    rng = np.random.default_rng(season)
    start, rows = pd.Timestamp(f"{season - 1}-11-05T18:00Z"), []
    for i in range(games):
        home, away = rng.choice(teams, 2, replace=False)
        margin = int(round((home - away) * 1.5 + 4 + rng.normal(0, 9))) or 1
        when = start + pd.Timedelta(hours=16 * i)
        if when >= NOW:
            break
        rows.append(row(id=season * 1000 + i, season=season, seasonLabel=f"{season - 1}{season}",
                        startDate=when.strftime("%Y-%m-%dT%H:%M:%S.000Z"), neutralSite=i % 9 == 0,
                        homeTeamId=int(home), awayTeamId=int(away), homeTeam="Secretville", awayTeam="Hidden State",
                        homePoints=75 + margin, awayPoints=75))
    return rows


class Source:
    """Stands in for the client and serves the synthetic league by endpoint and window."""
    calls = 0

    def get(self, path, season, startDateRange=None, endDateRange=None):
        self.calls += 1
        if path == "/teams":
            return [dict(id=team, school="Secretville", conference="ACC") for team in sorted(TEAMS)]
        start, end = pd.Timestamp(startDateRange), pd.Timestamp(endDateRange)
        rows = [item for item in season_rows(season) if start <= pd.Timestamp(item["startDate"]) <= end]
        if path == "/games":
            return rows
        return [dict(gameId=item["id"], startDate=item["startDate"],
                     lines=[dict(provider="A", homeMoneyline=-150, awayMoneyline=130)]) for item in rows]


@pytest.fixture
def small_league(monkeypatch):
    monkeypatch.setattr(ncaa, "DIVISION_ONE_TEAMS", (10, 14))
    monkeypatch.setattr(study, "REPLICATES", 200)


def test_parser_builds_the_model_frame():
    frame, counts = frame_of(row(), row(id=2, neutralSite=True, startDate="2025-11-19T19:00:00-05:00"))
    assert list(frame.mac_id) == ["NCAAM_2", "NCAAM_555001"]
    assert set(frame.sezon) == {"2025-26"} and set(frame.lig) == {"NCAAM"}
    assert str(frame.tarih_utc.dtype) == "datetime64[ns, UTC]"
    assert frame.tarih_utc[0] == frame.tarih_utc[1] == pd.Timestamp("2025-11-20T00:00Z")
    last = frame.iloc[1]
    assert (last.ev, last.dep, last.ev_skor, last.dep_skor) == ("NCAAM_9001", "NCAAM_9002", 80, 70)
    assert list(frame.tarafsiz_saha) == [True, False]
    assert counts["2025-26"]["kept"] == 2 and counts["2025-26"]["neutral"] == 1


def test_only_division_one_finals_are_kept():
    frame, counts = frame_of(
        row(), row(id=2, awayTeamId=77, awayPoints=None), row(id=3, status="cancelled", homePoints=None),
        row(id=4, seasonType="preseason"), row(id=5, gameType="EXHIBITION"))
    assert len(frame) == 1
    assert counts["2025-26"] == dict(kept=1, neutral=0, time_to_be_decided=0, not_final=1, exhibition=2,
                                     not_division_one=1)


@pytest.mark.parametrize("changes,defect", [
    (dict(homePoints=None), "missing final score"), (dict(homePoints=0), "missing final score"),
    (dict(homePoints=70), "equal final score"), (dict(startDate="2025-11-20T00:00:00"), "missing or naive time"),
    (dict(startDate=None), "missing or naive time"), (dict(seasonLabel="20262027"), "unknown season label"),
    (dict(seasonLabel="2026"), "unknown season label"), (dict(season=2025), "unknown season label"),
    (dict(status="finished"), "unknown status"), (dict(id=555009), "duplicate game id"),
    (dict(neutralSite=None), "missing neutral mark"), (dict(awayTeamId=9001), "identical teams")])
def test_each_defect_stops_the_run_without_naming_the_game(changes, defect):
    with pytest.raises(ncaa.SourceError, match=defect) as caught:
        frame_of(row(id=555009), row(**changes))
    assert not re.search(r"5550|900\d|80|70", str(caught.value))


def test_all_defects_are_counted_at_once():
    with pytest.raises(ncaa.SourceError, match=r"equal final score: 1; 2025-26 missing final score: 2"):
        frame_of(row(), row(id=2, homePoints=None), row(id=3, homePoints=None), row(id=4, homePoints=70))


def test_season_labels():
    for text in ("20182019", "2018-19", "2018-2019", "2018/19"):
        assert ncaa.label_matches(text, 2019)
    assert ncaa.label_matches("20192020", 2020) and ncaa.label_matches("2019-20", 2020)
    assert not ncaa.label_matches("20182019", 2018) and not ncaa.label_matches(2019, 2019)


def test_division_one_needs_a_conference_and_a_plausible_count(monkeypatch):
    teams = [dict(id=1, conference="ACC"), dict(id=2, conference=None), dict(id=3, conference=" ")]
    with pytest.raises(ncaa.SourceError, match="1 teams"):
        ncaa.division_one(teams, 2026)
    monkeypatch.setattr(ncaa, "DIVISION_ONE_TEAMS", (1, 2))
    assert ncaa.division_one(teams, 2026) == {1}
    with pytest.raises(ncaa.SourceError, match="duplicate team id"):
        ncaa.division_one(teams + teams[:1], 2026)


def test_row_limit_and_response_shape():
    assert len(client([[{}] * 2999]).get("/games")) == 2999
    with pytest.raises(ncaa.SourceError, match="3000 rows"):
        client([[{}] * 3000]).get("/games")
    for body in (b"<html>", dict(message="x"), [1]):
        with pytest.raises(ncaa.SourceError, match="not a JSON list"):
            client([body]).get("/games")


def test_retries_are_limited_to_429_and_server_errors():
    waits = []
    made = client([http_error(429, **{"Retry-After": "30"}), http_error(503), []], sleep=waits.append)
    assert made.get("/games") == [] and made.calls == 3 and 30 in waits
    made = client([http_error(401), []])
    with pytest.raises(ncaa.SourceError, match="HTTP 401"):
        made.get("/games")
    assert made.calls == 1
    made = client([http_error(500)] * 9)
    with pytest.raises(ncaa.SourceError, match="HTTP 500"):
        made.get("/games")
    assert made.calls == ncaa.ATTEMPTS
    made = client([http_error(429, **{"Retry-After": "86400"}), []])
    with pytest.raises(ncaa.SourceError, match="HTTP 429"):
        made.get("/games")


def test_call_cap_counts_retries():
    made = client([http_error(500), [], []], cap=2)
    made.get("/games")
    with pytest.raises(ncaa.SourceError, match="Call cap"):
        made.get("/games")
    assert len(made.requests) == 2


def test_key_stays_in_the_header():
    made = client([[], OSError(f"proxy said {SECRET}")] + [http_error(403)] * 9)
    made.get("/games", season=2026)
    assert made.requests[0].get_header("Authorization") == f"Bearer {SECRET}"
    assert SECRET not in made.requests[0].full_url and SECRET not in repr(made)
    with pytest.raises(ncaa.SourceError) as caught:
        made.get("/games")
    assert SECRET not in str(caught.value)
    assert caught.value.__context__ is None and caught.value.__cause__ is None
    for bad in (None, "", "two\nlines", "ké"):
        with pytest.raises(ncaa.SourceError, match="missing or malformed") as caught:
            ncaa.Client(bad)
        assert "two" not in str(caught.value)


def test_redirects_are_not_followed():
    assert ncaa._NoRedirect().redirect_request(None, None, 302, "", {}, "https://elsewhere.invalid") is None


def test_windows_cover_each_season_within_the_call_cap():
    calls = len(ncaa.SEASONS)
    for season in ncaa.SEASONS:
        parts = ncaa.windows(season, NOW)
        assert all(left[1] == right[0] for left, right in zip(parts, parts[1:]))
        calls += len(parts) * (2 if season in ncaa.LINE_SEASONS else 1)
    assert calls == 85 and calls < ncaa.CALL_CAP
    with pytest.raises(ncaa.SourceError, match="1 rows outside"):
        ncaa.fetch_windows(client([[row()]]), "/games", 2026, NOW, ncaa.GAME_FIELDS)


def test_market_probability_is_the_median_without_margin():
    lines = [dict(provider="A", homeMoneyline=-110, awayMoneyline=-110),
             dict(provider="B", homeMoneyline=-300, awayMoneyline=300),
             dict(provider="C", homeMoneyline=-300, awayMoneyline=300),
             dict(provider="D", homeMoneyline=None, awayMoneyline=300),
             dict(provider="E", homeMoneyline=0, awayMoneyline=300)]
    result = ncaa.market_probabilities([dict(gameId=1, lines=lines), dict(gameId=2, lines=lines[3:])])
    assert result == {"NCAAM_1": pytest.approx(.75)}
    with pytest.raises(ncaa.SourceError, match="duplicate"):
        ncaa.market_probabilities([dict(gameId=1, lines=[])] * 2)


def league(seasons=(2024, 2025, 2026, 2027)):
    return ncaa.games_frame({season: season_rows(season) for season in seasons},
                            {season: TEAMS for season in seasons})[0]


def test_scores_equal_walk_forward():
    frame = league()
    expected = walk_forward("NCAAM", frame)
    scored = study.score(frame, {})
    assert set(expected.sezon) == {"2025-26", "2026-27"}
    pd.testing.assert_frame_equal(scored[list(expected.columns)], expected, check_exact=True)
    assert scored.neutral.any()


def test_baseline_uses_earlier_utc_days_and_no_neutral_game():
    games = [row(id=1, startDate="2025-11-19T23:30:00Z"),                                   # home win
             row(id=2, startDate="2025-11-20T00:00:00Z", homePoints=60),                     # home loss
             row(id=3, startDate="2025-11-20T23:00:00Z", neutralSite=True, homePoints=60),
             row(id=4, startDate="2025-11-21T01:00:00Z")]
    rate = study.home_rate(frame_of(*games)[0]).tolist()
    assert np.isnan(rate[0]) and rate[1:] == [1., 1., .5]


def test_later_results_never_change_earlier_scores():
    frame = league()
    cutoff = frame[frame.sezon == "2026-27"].tarih_utc.iloc[40].floor("D")
    changed, later = frame.copy(), frame.tarih_utc >= cutoff
    changed.loc[later, ["ev_skor", "dep_skor"]] = frame.loc[later, ["dep_skor", "ev_skor"]].to_numpy()
    before, after = study.score(frame, {}), study.score(changed, {})
    # Scores of the cutoff day itself may not use its results either.
    day = (cutoff + pd.Timedelta(days=1)).strftime("%Y-%m-%d")
    keep = (before.day < day).to_numpy()
    assert keep.any() and not keep.all()
    np.testing.assert_array_equal(before.p[keep], after.p[keep])
    np.testing.assert_array_equal(before.baseline[keep], after.baseline[keep])
    assert not np.array_equal(before.p[~keep], after.p[~keep])


def test_run_writes_and_prints_aggregates_only(tmp_path, capsys, small_league):
    study.run(tmp_path / "out", Source(), NOW)
    assert sorted(path.name for path in (tmp_path / "out").iterdir()) == ["result.json", "summary.md"]
    texts = [path.read_text(encoding="utf-8") for path in (tmp_path / "out").iterdir()] + [capsys.readouterr().out]
    for text in texts:
        assert not re.search(r"NCAAM_|Secretville|Hidden State|\b20[12]\d{4}\b|\b90[01]\d\b", text)
    result = json.loads((tmp_path / "out/result.json").read_text(encoding="utf-8"))
    study.check_output(result)
    assert result["scored_seasons"] == [ncaa.label(season) for season in range(2021, 2028)]
    assert result["api_calls"] == 85
    assert sum(row["n"] for row in result["by_season"].values()) == result["completed"]["n"] + result["current"]["n"]
    kept = {name: row["kept"] - row["neutral"] for name, row in result["source"].items()}
    assert all(row["n"] == kept[name] for name, row in result["by_season"].items())
    assert result["neutral_not_scored"] > 0 and result["market"]["n"] == result["completed"]["n"]
    with pytest.raises(ncaa.SourceError, match="one run"):
        study.run(tmp_path / "out", Source(), NOW)


def judged(p, y, season="2025-26"):
    n = len(p)
    return pd.DataFrame(dict(mac_id=[f"g{i}" for i in range(n)], sezon=season, p=p, y=y, baseline=.5,
                             day=[f"2026-01-{i % 28 + 1:02d}" for i in range(n)], part="january", market=np.nan))


def test_bars(monkeypatch):
    monkeypatch.setattr(study, "REPLICATES", 200)
    good = study.judge(judged([.8, .2] * 300, [1, 0] * 300))
    assert good["serve_bar"]["passed"] and good["list_bar"]["passed"]
    small = study.judge(judged([.8, .2] * 249, [1, 0] * 249))
    assert small["serve_bar"]["conditions"] == dict(enough_games=False, log_loss_beats_baseline=True,
                                                    picks_not_below_always_home=True)
    wrong = study.judge(judged([.2, .8] * 300, [1, 0] * 300))
    assert not any(wrong["serve_bar"]["conditions"][name]
                   for name in ("log_loss_beats_baseline", "picks_not_below_always_home"))
    assert not any(wrong["list_bar"]["conditions"].values())
    old = study.judge(judged([.8, .2] * 300, [1, 0] * 300, season="2024-25"))
    assert old["list_bar"]["conditions"] == dict(completed_picks=True, recent_picks=False)


def test_small_cells_show_only_their_count():
    rows = judged([.8] * 9, [1] * 9)
    assert study.report(rows)["model"] == dict(n=9) and study.picks(rows) == dict(minimum=.75, n=9)
    assert study.calibration(rows) == [dict(lower=.8, upper=.9, n=9)]
    study.check_output(study.report(rows))


@pytest.mark.parametrize("bad", [
    {"mac_id": "NCAAM_1"}, {"games": [1, 2]}, {"NCAAM_1": {"n": 20}}, {"Secretville": 1}, {"spec": "Secretville"},
    {"scored_seasons": ["Secretville"]}, {"run_date_utc": "NCAAM_1"}, {"n": [1, 2, 3]}, {"delta": float("nan")},
    {"interval_95": [.1, .2, .3]}, {"calibration": [{"n": 20}] * 11}, {"n": 3, "accuracy": 1.}, {"delta": None},
    {"delta": "0.5"}, {2026: 1}])
def test_output_whitelist(bad):
    with pytest.raises(ncaa.SourceError, match="Refused") as caught:
        study.check_output(bad)
    assert "Secretville" not in str(caught.value) and "NCAAM" not in str(caught.value)


def test_foreign_errors_are_withheld(tmp_path, capsys, monkeypatch, small_league):
    def broken(code, frame):
        raise KeyError("NCAAM_123 Secretville 80-70")
    monkeypatch.setattr(study.competition_model, "walk_forward", broken)
    with pytest.raises(SystemExit) as caught:
        study.guarded(lambda: study.run(tmp_path / "out", Source(), NOW))
    message = str(caught.value)
    assert "KeyError at" in message and "test_us_college.py" in message
    assert "Secretville" not in message and "NCAAM_123" not in message
    assert caught.value.__context__ is None and caught.value.__cause__ is None
    assert not (tmp_path / "out").exists() and capsys.readouterr().out == ""
    with pytest.raises(SystemExit, match="HTTP 401"):
        study.guarded(lambda: client([http_error(401)]).get("/teams"))


def test_workflow_limits():
    text = (ROOT / ".github/workflows/research.yml").read_text(encoding="utf-8")
    assert "if: github.ref == 'refs/heads/main'" in text and "contents: read" in text and "write" not in text
    assert "inputs" not in text and "schedule" not in text and "push:" not in text and "cache" not in text.split("jobs:")[1]
    assert text.count("secrets.") == 1 and "timeout-minutes: 330" in text
    before, step = text.split("      - name: Evaluate\n")
    assert "CBBD_API_KEY" not in before and "CBBD_API_KEY: ${{ secrets.CBBD_API_KEY }}" in step
    paths = re.search(r"path: \|\n((?: {12}\S+\n)+)", step)[1].split()
    assert paths == ["us-college/result.json", "us-college/summary.md"]
    assert all(re.search(r"@[0-9a-f]{40} #", line) for line in text.splitlines() if "uses:" in line)
