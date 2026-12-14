"""Read-only replay of already-frozen BSL records and captured beIN rounds."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from urllib.parse import urlparse

import pandas as pd

from bbtahmin import daily, prospective
from bbtahmin.quality import timestamp
from bbtahmin.veri import turkey

ROUNDS = range(5, 12)
YEAR = 2026
LEAGUE = "TR_BSL"
SEASON_ID = 3986
# Cross-source names explicitly reviewed, including sponsor-name variants.
TBF_TEAMS = {
    "Aliağa Petkim Spor": 81, "Bahçeşehir Koleji": 78, "Beşiktaş": 9,
    "Beşiktaş Fuzul": 9, "Biotekno Körfez Basket": 86, "Bursaspor Basketbol": 79,
    "Esenler Erokspor": 92, "Fenerbahçe Tarfin": 4, "Galatasaray MCT Technic": 10,
    "Glint Çayırova Belediyesi": 94, "Karşıyaka": 11, "Pizzabulls Bordo Bandırma": 95,
    "Tofaş": 20, "Trabzonspor": 93, "Türk Telekom": 3, "Yukatel Denizli Basket": 84,
    "Anadolu Efes": 1,
}


def read(path):
    return json.loads(path.read_bytes())


def frozen_bsl(repository):
    folder = repository / "data/basketball_ledger"
    paths = set((folder / "forecasts").glob("*.json"))
    checks = [read(path) for path in folder.glob("check_*.json")]
    external = {batch["record"].replace("\\", "/")
                for check in checks for batch in check["settlements"]}
    for name in ("data/argentina_ledger/forecasts", "docs/kanit/prospective"):
        paths.update(p for p in (repository / name).glob("*.json")
                     if p.relative_to(repository).as_posix() in external)
    found = {}
    for path in sorted(paths):
        record = prospective.verify(read(path))
        recorded = timestamp(record["recorded_at_utc"])
        for item in record["forecasts"]:
            fixture = item["fixture"]
            if fixture["league"] != LEAGUE:
                continue
            if recorded >= timestamp(fixture["start_utc"]):
                raise ValueError("Frozen BSL forecast was not before the fixture")
            key = fixture["event_id"]
            if key not in found or recorded < timestamp(found[key][0]["recorded_at_utc"]):
                found[key] = record, fixture
    scored_keys = {(batch["forecast_sha256"], game["event_id"])
                   for check in checks for batch in check["settlements"] for game in batch["games"]
                   if game["status"] == "final"}
    return {k: (r, f) for k, (r, f) in found.items()
            if (r["payload_sha256"], k) not in scored_keys}


def clock(path):
    return timestamp(path.read_text(encoding="utf-8").strip())


def fixture_agrees(fixture, result):
    return (tuple(fixture[k] for k in ("event_id", "home", "away", "league")) ==
            tuple(result[k] for k in ("event_id", "home", "away", "league")) and
            timestamp(fixture["start_utc"]) == timestamp(result["start_utc"]))


def tbf_results(path):
    """Consume normalized facts from the official weekly reports, not HTML."""
    rows = {}
    for fact in read(path):
        url = urlparse(fact["url"])
        if (url.scheme != "https" or url.netloc not in ("www.tbf.org.tr", "tbf.org.tr")
                or f"-nde-{fact['week']}-hafta-" not in url.path or fact["week"] not in ROUNDS):
            raise ValueError("Unverified federation round link")
        point = pd.Timestamp(f"{fact['date']}T{fact['local_time']}").tz_localize(
            "Europe/Istanbul").tz_convert("UTC")
        teams = tuple(f"TR_BSL_{TBF_TEAMS[fact[k]]}" for k in ("home", "away"))
        pair = fact["home_score"], fact["away_score"]
        key = (fact["week"], *teams, point)
        if key in rows or teams[0] == teams[1] or any(type(x) is not int or x <= 0 for x in pair) or pair[0] == pair[1]:
            raise ValueError("Invalid or duplicate federation final")
        rows[key] = pair
    return rows


def replay(repository, evidence, validated_finals=None):
    frozen = frozen_bsl(repository)
    registry = read(repository / "data/competitions/TR_BSL_fixture_ids.json")
    federation_path = evidence / "tbf-results.json"
    federation = tbf_results(federation_path)
    standings_file = evidence / "standings.html"
    standings_clock = clock(evidence / "standings.utc")
    table = turkey.next_data(standings_file.read_text(encoding="utf-8"), YEAR)
    snapshot = turkey.standings_rows(table, YEAR, standings_clock.isoformat())
    standings = turkey.recent_results(
        table, YEAR, standings_clock.isoformat(), include_local_today=True)
    inventory = {r["team_id"] for r in snapshot["tables"]["general"]}
    if snapshot["round"] != max(ROUNDS):
        raise ValueError("Expected round 11 standings for this replay")
    boards, exact = {}, {}
    historical_clock = standings_clock
    paths = [standings_file, evidence / "standings.utc", federation_path]
    for week in ROUNDS:
        item, stamp = (evidence / f"bein-r{week}.{ext}" for ext in ("json", "utc"))
        paths.extend((item, stamp))
        captured = clock(stamp)
        raw = read(item)["Data"]
        if any(row["round"] != week or row["stage"]["name"] != "Regular Season"
               for row in raw):
            raise ValueError("Incorrect season stage or week in captured board")
        source = turkey.FIXTURE_API + f"a=l&o=393&s={SEASON_ID}&r={week}&st=0"
        normal = turkey.fixtures({"data": raw}, YEAR, captured.isoformat(), registry)
        teams = [r[k] for r in normal for k in ("ev", "dep")]
        if len(teams) != len(inventory) or set(teams) != inventory:
            raise ValueError("Incomplete board team coverage")
        combined_clock = max(captured, standings_clock)
        historical_clock = max(historical_clock, combined_clock)
        for raw_row, fixture in zip(raw, normal, strict=True):
            identity = fixture["mac_id"]
            if identity in boards:
                raise ValueError("Duplicate fixture across captured boards")
            boards[identity] = dict(week=week, source_event_id=fixture["source_event_id"],
                                    status=raw_row["liteMatchStatus"], home=fixture["ev"],
                                    away=fixture["dep"], start_utc=fixture["tarih_utc"])
        # Do not accept a final whose tip was after the fixture board capture.
        for final in turkey.exact_finals(raw, normal, standings, combined_clock.isoformat(), source):
            if timestamp(final["start_utc"]) < captured:
                exact[final["event_id"]] = final
    weekly, matches = {}, []
    for event, (record, fixture) in sorted(frozen.items()):
        board = boards.get(event)
        week = "missing" if board is None else str(board["week"])
        bucket = weekly.setdefault(week, Counter())
        result = exact.get(event)
        bucket["frozen"] += 1
        if board is None:
            bucket["no_board_identity"] += 1
        elif not fixture_agrees(fixture, dict(event_id=event, league=LEAGUE, **board)):
            bucket["identity_or_tip_differs"] += 1
        elif board["status"] != "matchEnded":
            bucket["not_final"] += 1
        elif result is None:
            bucket["not_corroborated"] += 1
        elif federation.get((board["week"], board["home"], board["away"], board["start_utc"])) != (
            result["home_score"], result["away_score"]
        ):
            bucket["federation_missing_or_mismatch"] += 1
        else:
            check = prospective.settle(record, [result], now=historical_clock)
            game = next(g for g in check["games"] if g["event_id"] == event)
            if game["status"] != "final":
                raise ValueError("Exact result did not settle")
            if validated_finals is not None:
                validated_finals.append((record["payload_sha256"], game))
            bucket["matched_local"] += 1
            matches.append(dict(week=int(week), event_id=event, source_event_id=board["source_event_id"],
                                frozen_sha256=record["payload_sha256"],
                                correct=game["winner_correct"], brier=game["brier"],
                                log_loss=game["log_loss"]))
    return dict(
        spec="bsl-pending-coverage-replay-v1", clock_utc=historical_clock.isoformat(),
        pending_in_pinned_ledger=len(frozen), weekly={k: dict(v) for k, v in sorted(weekly.items())},
        matched_locally=len(matches), matches=matches,
        source_sha256={p.name: sha256(p.read_bytes()).hexdigest() for p in paths},
        published=False,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    args = parser.parse_args()
    fixtures, finals = daily.source_facts(LEAGUE)
    report = replay(args.repository, args.evidence)
    report["reader_bsl_fixtures_at_checkout"] = len(fixtures)
    report["reader_bsl_finals_at_checkout"] = len(finals)
    print(json.dumps(report, indent=2, allow_nan=False))
