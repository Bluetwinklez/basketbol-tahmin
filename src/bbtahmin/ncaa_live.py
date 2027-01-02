"""US college forecasts for bulletin games: name join, one shared fit, freeze, settlement (docs/us-college.md).

Features and fit are ozellik.build_features and competition_model.fit, unchanged, with the season split of
competition_model.walk_forward. The repository is public: run() writes forecasts of bulletin games, the
final score of those games and counts. Messages carry fixed words and counts. The check_ functions repeat
every rule on the finished files in the refresh job, which takes nothing else from the job with the key.
"""
import hashlib
import html
import json
import re
from bisect import bisect_left
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

from . import prospective
from .atomic import create_exclusive
from .check_delta import CheckReader, difference
from .competition_model import SPEC, fit
from .odds import no_vig
from .ozellik import build_features
from .quality import assess, timestamp, validate_prediction
from .target_picks import TOLERANCE, wilson
from .veri import ncaa
from .veri.iddaa import LEAGUES, key

# Least max(p, 1-p) at freeze time. Games below it are counted, not frozen, so their scores stay private.
MIN_CONFIDENCE = 0.75
WINDOW, JOIN = pd.Timedelta(hours=30), pd.Timedelta(minutes=15)
BULLETIN_AGE, SOURCE_AGE, RECORD_AGE = (pd.Timedelta(hours=hours) for hours in (12, 6, 12))
# The source can reissue a game under a new id; the same teams this close are the same game.
SAME_GAME = pd.Timedelta(hours=36)
# prospective.settle() refuses a game that moved further than this.
MOVED, OVERDUE = pd.Timedelta(hours=6), pd.Timedelta(days=2)
CONFIRMATIONS = 2
MIN_RATE, MIN_EVENTS = .8, 10
# A group smaller than MIN_CELL states its size only, as in the retrospective report.
READ_PICKS, READ_TARGET, READ_MINIMUMS, MIN_CELL = 100, .75, (.75, .80), 10
OUTSIDE = "outside Division I"

IDENTIFIED = ("frozen", "already_frozen", "below_confidence", "neutral_or_unknown_site", "not_division_one", "exhibition")
FAILED = ("unresolved_name", "no_source_fixture", "home_away_differs", "ambiguous_event", "gate_refused")
REASONS = IDENTIFIED + FAILED + ("started", "outside_window")
COUNTS = REASONS + ("old_bulletin", "learned_names", "contradicted_names", "forecasts", "settled", "open", "overdue",
                    "needs_review", "changed_after_settlement", "read_games")

SOURCE_URL = ncaa.BASE + "/games"
RECORDS, READ = "data/ncaa_ledger/forecasts/", "primary_read.json"
# The read is registered for 2026-27 only.
READ_SEASON = 2027
READ_SPEC, PROTOCOL = "ncaa-served-population-read-v1", "docs/us-college.md"
NOTE = ("US college men, experimental. Tested retrospectively only, where the market was better on priced games. "
        "Not betting advice.")
FIXTURE = {"event_id", "league", "home", "away", "home_name", "away_name", "start_utc", "status", "captured_at",
           "source_url", "bulletin_event_id", "bulletin_captured_at"}
PREDICTION = {"lig", "ev", "dep", "tarih_utc", "model", "ev_kazanir", "ev_skor", "dep_skor", "fark", "fark_80", "toplam",
              "toplam_80", "uzatma", "az_veri", "calibration_season", "experimental", "dataset_sha256",
              "prediction_fingerprint", "ncaa_live_sha256", "note", "data_quality", "recommendation_validated",
              "selection_eligible"}
QUALITY = ("status", "issues", "diagnostic_gate_passed", "information_cutoff_utc", "recommendation_validated")
PAYLOAD = {"spec", "recorded_at_utc", "git_revision", "source_code_sha256", "datasets", "forecasts", "selection_rule",
           "note", "payload_sha256"}
CODE_ID, HEX, SEASON = re.compile(rf"{ncaa.CODE}_\d{{1,12}}"), re.compile(r"[0-9a-f]{64}"), re.compile(r"20\d\d-\d\d")


class LiveError(ValueError):
    """A failure whose message is safe to print in a public log."""


def require(condition, problem):
    if not condition:
        raise LiveError(f"Refused: {problem}")


def stamp(when):
    return when.strftime("%Y%m%dT%H%M%S%fZ")


# Bulletin.

def college(snapshot):
    """Capture time and the college events of one archived bulletin, by event id."""
    captured = timestamp(snapshot["captured_at_utc"])
    return captured, {str(row["event_id"]): dict(event_id=str(row["event_id"]), home=row["home"], away=row["away"],
                                                 start=timestamp(row["start_utc"]), captured=captured,
                                                 moneyline=row.get("moneyline"))
                      for row in snapshot["events"] if LEAGUES.get(key(row["league_name"])) == ncaa.CODE}


def read_bulletins(folder, season):
    """Of this season's snapshots: every listing, each event as last seen before its start, and the newest."""
    listings, before, newest = set(), {}, None
    first = f"iddaa_{season - 1}1001"
    for path in sorted(Path(folder).glob("iddaa_*.json")):
        if path.name < first:
            continue
        try:
            captured, events = college(json.loads(path.read_text(encoding="utf-8")))
        except (KeyError, TypeError, ValueError, AttributeError):
            continue  # Not the newest then, so a damaged last snapshot shows as an old bulletin.
        listings.update((row["home"], row["away"], row["start"]) for row in events.values())
        before.update((name, row) for name, row in events.items() if captured < row["start"])
        newest = captured, events
    return listings, before, newest


# Names.

def name_key(value):
    return " ".join(re.sub(r"[^a-z0-9]+", " ", re.sub(r"['`]", "", key(html.unescape(str(value))))).split())


def spellings(row):
    text = {name: row[name] for name in ("school", "mascot", "displayName", "shortDisplayName")
            if isinstance(row.get(name), str)}
    found = [value for name, value in text.items() if name != "mascot"]
    if "school" in text and "mascot" in text:
        found.append(f"{text['school']} {text['mascot']}")
    return {name_key(value) for value in found} - {""}


def directory(members, outsiders):
    """Team code, OUTSIDE or, for a name with several claims, None by normalised source spelling."""
    claims, named = defaultdict(set), 0
    for row in members:
        found = spellings(row)
        named += bool(found)
        for name in found:
            claims[name].add(f"{ncaa.CODE}_{row['id']}")
    if named < .9 * len(members):
        raise LiveError("/teams has no usable team names")
    for row in outsiders:
        for name in spellings(row):
            claims[name].add(OUTSIDE)
    return {name: next(iter(teams)) if len(teams) == 1 else None for name, teams in claims.items()}


@dataclass(frozen=True)
class Game:
    mac_id: str
    start: pd.Timestamp
    teams: tuple
    neutral: object
    status: str
    reason: str | None = None  # Why it is no regular game between two Division I teams.


class Source:
    """This season's games of the archive, by team and start."""

    def __init__(self, archive, season):
        members = {row["id"] for row in archive.teams.get(season, [])}
        finals = archive.games[archive.games.sezon == ncaa.label(season)]
        games = [Game(row.mac_id, row.tarih_utc, (row.ev, row.dep), bool(row.tarafsiz_saha), "final")
                 for row in finals.itertuples()]
        games += [Game(f"{ncaa.CODE}_{row['id']}", timestamp(row["startDate"]),
                       tuple(f"{ncaa.CODE}_{row[side]}" for side in ("homeTeamId", "awayTeamId")), row.get("neutralSite"),
                       # A final that waits has no usable score.
                       "unscored" if row["status"] == "final" else row["status"], ncaa.drop_reason(dict(row, status="final"), members))
                  for row in archive.waiting if row["season"] == season]
        self.by_team = defaultdict(list)
        for game in sorted(games, key=lambda game: (game.start, game.mac_id)):
            for team in game.teams:
                self.by_team[team].append(game)

    def near(self, team, start):
        games = self.by_team.get(team, [])
        first = bisect_left(games, start - JOIN, key=lambda game: game.start)
        return [game for game in games[first:first + 5] if game.start <= start + JOIN]


def learn(listings, exact, source):
    """Bulletin names taken from the opponent: a known team plays one game at a time.

    A name needs CONFIRMATIONS different opponents. A second team for the same name removes it. Everything is
    replayed from the archived snapshots on each run, so nothing is stored and a removed name stays removed.
    """
    evidence = defaultdict(lambda: defaultdict(set))
    for home, away, start in listings:
        names = name_key(home), name_key(away)
        teams = [exact.get(name) for name in names]
        for side in (0, 1):
            known, name = teams[side], names[1 - side]
            if known in (None, OUTSIDE) or teams[1 - side] is not None or not name:
                continue
            games = source.near(known, start)
            if len(games) == 1 and games[0].teams[side] == known and games[0].reason is None:
                evidence[name][games[0].teams[1 - side]].add(known)
    usable = {name: next(iter(teams)) for name, teams in evidence.items()
              if len(teams) == 1 and len(next(iter(teams.values()))) >= CONFIRMATIONS}
    return usable, sum(len(teams) > 1 for teams in evidence.values())


def join(event, names, source):
    """The source game of a bulletin event and None, or None and the reason it cannot be served."""
    sides = [names.get(name_key(event[side])) for side in ("home", "away")]
    members = [team for team in sides if team not in (None, OUTSIDE)]
    games = {game.mac_id: game for team in members for game in source.near(team, event["start"])}
    if len(members) == 2:
        games = {name: game for name, game in games.items() if set(game.teams) == set(members)}
        if not games:
            return None, "no_source_fixture" if members[0] != members[1] else "unresolved_name"
    if len(games) > 1:
        return None, "ambiguous_event"
    if not games:
        return None, "not_division_one" if OUTSIDE in sides else "unresolved_name"
    game = next(iter(games.values()))
    if game.reason:
        return None, game.reason
    if game.neutral is not False:
        return None, "neutral_or_unknown_site"
    if len(members) < 2:
        return None, "unresolved_name"
    return (game, None) if game.teams == tuple(sides) else (None, "home_away_differs")


def choose(newest, names, source, frozen, now):
    """Games to forecast, each with its bulletin event, counts by reason and the unresolved spellings."""
    counts, unresolved, chosen = Counter(), set(), defaultdict(list)
    captured, events = newest
    known = {value for fixture in frozen for value in (fixture["event_id"], fixture["bulletin_event_id"])}
    for event in events.values():
        start, game = event["start"], None
        if start <= captured or (event["event_id"] in known and start <= now):
            continue
        if event["event_id"] in known:
            reason = "already_frozen"
        elif start <= now:
            reason = "started"
        elif start > now + WINDOW:
            reason = "outside_window"
        else:
            game, reason = join(event, names, source)
        if game is None:
            counts[reason] += 1
            if reason == "unresolved_name":
                unresolved.update(event[side] for side in ("home", "away") if names.get(name_key(event[side])) is None)
        elif game.mac_id in known or any(
                (fixture["home"], fixture["away"]) == game.teams
                and abs(timestamp(fixture["start_utc"]) - game.start) <= SAME_GAME for fixture in frozen):
            counts["already_frozen"] += 1
        elif game.status != "scheduled" or game.start <= now:
            counts["started"] += 1
        else:
            chosen[game.mac_id].append((game, event))
    counts["ambiguous_event"] += sum(len(pairs) for pairs in chosen.values() if len(pairs) > 1)
    return [pairs[0] for pairs in chosen.values() if len(pairs) == 1], counts, sorted(unresolved)


def match_rate(counts):
    """Identified share of the bulletin events in the window, and their number."""
    identified = sum(counts[name] for name in IDENTIFIED)
    listed = identified + sum(counts[name] for name in FAILED)
    return identified / listed if listed else 1., listed


# Model.

def season_fit(history, games, season, past=()):
    """Predictions for games without a result and for the finals named in past, from one feature pass.

    The split is that of walk_forward for the current season: coefficients from seasons before the previous
    one, spread and columns from the previous season, then both for the final coefficients.
    """
    text, previous = ncaa.label(season), ncaa.label(season - 1)
    earlier = sorted(name for name in history.sezon.unique() if name < text)
    if len(earlier) < 2 or earlier[-1] != previous:
        raise LiveError("The archive lacks the two seasons before this one")
    frame = history
    if games:
        rows = pd.DataFrame([dict(mac_id=game.mac_id, lig=ncaa.CODE, sezon=text, tarih_utc=game.start, ev=game.teams[0],
                                  dep=game.teams[1], ev_skor=np.nan, dep_skor=np.nan, tarafsiz_saha=False)
                             for game in games])
        rows["tarih_utc"] = pd.to_datetime(rows.tarih_utc, utc=True).dt.as_unit("ns")
        frame = pd.concat([history, rows])
    frame = frame.sort_values(["tarih_utc", "mac_id"]).reset_index(drop=True)
    require(frame.mac_id.is_unique, "a game to forecast already has a result")
    test = frame.mac_id.isin({game.mac_id for game in games} | set(past)).to_numpy()
    values, errors = fit(build_features(frame), frame, (frame.sezon < previous).to_numpy(),
                         (frame.sezon == previous).to_numpy(), test)
    sigma = errors[0]["sigma"], errors[1]["sigma"]
    return {name: dict(p=float(norm.cdf(margin / sigma[0])), margin=float(margin), total=float(total + errors[1]["bias"]),
                       sigma=sigma)
            for name, margin, total in zip(frame.mac_id[test], *values)}


class Predictor:
    """Turns fitted values into repository predictions, with the unchanged data gate."""

    def __init__(self, history, season):
        self.history = history
        self.sides = [history.groupby(side).indices for side in ("ev", "dep")]
        hashed = pd.util.hash_pandas_object(history, index=False).to_numpy()
        self.facts = dict(calibration_season=ncaa.label(season - 1), experimental=True,
                          dataset_sha256=hashlib.sha256(hashed.tobytes()).hexdigest(),
                          prediction_fingerprint=prospective.prediction_fingerprint(Path(__file__).resolve().parents[2]),
                          ncaa_live_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), note=NOTE)

    def __call__(self, teams, start, value, now):
        # As competition_model.predict: no negative score.
        total = max(0., value["total"])
        margin = float(np.clip(value["margin"], -total, total))
        z, (sm, st) = norm.ppf(.9), value["sigma"]
        result = dict(lig=ncaa.CODE, ev=teams[0], dep=teams[1], tarih_utc=start.isoformat(), model=SPEC,
                      ev_kazanir=value["p"], ev_skor=(total + margin) / 2, dep_skor=(total - margin) / 2,
                      fark=margin, fark_80=[float(margin - z * sm), float(margin + z * sm)],
                      toplam=total, toplam_80=[float(max(0., total - z * st)), float(total + z * st)], uzatma=None,
                      az_veri=[], **self.facts)
        # The gate reads only games of these two teams, so it gets only those.
        places = [side[team] for side in self.sides for team in teams if team in side]
        rows = self.history.iloc[np.unique(np.concatenate(places))] if places else self.history.iloc[:0]
        quality = assess(result, rows, now)
        # team_history would publish facts about the private archive.
        return dict(result, data_quality={name: quality[name] for name in QUALITY}, recommendation_validated=False,
                    selection_eligible=quality["diagnostic_gate_passed"])


def confident(prediction, minimum=None):
    p = prediction["ev_kazanir"]
    return max(p, 1 - p) >= (MIN_CONFIDENCE if minimum is None else minimum) - TOLERANCE


# Served-population read.

def cell(n, hits):
    return dict(n=n) if n < MIN_CELL else dict(n=n, hits=hits, hit_rate=hits / n, wilson_95=wilson(hits / n, n))


def past_games(before, names, source):
    """Finals of this season that were in a bulletin before tip-off and pass the join rules, with that listing."""
    found = defaultdict(list)
    for event in before.values():
        game, _ = join(event, names, source)
        if game and game.status == "final" and event["captured"] < game.start:
            found[game.mac_id].append((game, event))
    return [pairs[0] for pairs in found.values() if len(pairs) == 1]


def market_favours_home(quote):
    try:
        return bool(no_vig(float(quote["home_odds"]), float(quote["away_odds"]))[0] >= .5)
    except (KeyError, TypeError, ValueError):
        return None


def read_decision(pick):
    """The fixed rule of docs/us-college.md: at least 100 picks and an upper bound under 75% block the list."""
    return dict(picks_enough=pick["n"] >= READ_PICKS,
                list_blocked=pick["n"] >= READ_PICKS and pick["wilson_95"][1] < READ_TARGET)


def served_read(pairs, values, predictor, season, now):
    """Aggregates only, or None while there are too few picks for the rule. The result never decides when."""
    rows, refused = [], 0
    finals = predictor.history.set_index("mac_id")
    for game, event in pairs:
        prediction = predictor(game.teams, game.start, values[game.mac_id], game.start)
        if not prediction["selection_eligible"]:
            refused += 1
            continue
        won = bool(finals.ev_skor[game.mac_id] > finals.dep_skor[game.mac_id])
        market = market_favours_home(event["moneyline"])
        rows.append((prediction, (prediction["ev_kazanir"] >= .5) == won, None if market is None else market == won))
    picks = [[hit for prediction, hit, _ in rows if confident(prediction, minimum)] for minimum in READ_MINIMUMS]
    if len(picks[0]) < READ_PICKS:
        return None
    priced = [(hit, market) for _, hit, market in rows if market is not None]
    result = dict(spec=READ_SPEC, protocol=PROTOCOL, read_at_utc=now.isoformat(), season=ncaa.label(season),
                  gate_refused=refused, all_games=cell(len(rows), sum(hit for _, hit, _ in rows)),
                  picks_75=cell(len(picks[0]), sum(picks[0])), picks_80=cell(len(picks[1]), sum(picks[1])),
                  priced_model=cell(len(priced), sum(hit for hit, _ in priced)),
                  priced_market=cell(len(priced), sum(market for _, market in priced)))
    return dict(result, decision=read_decision(result["picks_75"]))


# Ledger.

def read_records(ledger):
    """Frozen records by file name."""
    return {path.name: prospective.verify(json.loads(path.read_text(encoding="utf-8")))
            for path in sorted((Path(ledger) / "forecasts").glob("*.json"))}


def last_check(ledger):
    path = max(Path(ledger).glob("check_*.json"), default=None)
    return path, CheckReader().read(path) if path else dict(settlements=[])


def finals_of(report):
    return {(batch["forecast_sha256"], game["event_id"]): game for batch in report["settlements"]
            for game in batch["games"] if game["status"] == "final"}


def settle(records, previous, archive, now):
    """Settle every open forecast from the archive. A recorded final is carried over as it was first written."""
    finals = {row.mac_id: row for row in archive.games.itertuples()}
    kept, counts, batches = finals_of(previous), Counter(), []
    for name, record in sorted(records.items()):
        results = []
        for item in record["forecasts"]:
            fixture = item["fixture"]
            start, row = timestamp(fixture["start_utc"]), finals.get(fixture["event_id"])
            old = kept.get((record["payload_sha256"], fixture["event_id"]))
            counts["forecasts"] += 1
            if old:
                counts["settled"] += 1
                counts["changed_after_settlement"] += row is not None and (
                    (row.ev, row.dep, row.ev_skor, row.dep_skor)
                    != tuple(old[field] for field in ("home", "away", "actual_home", "actual_away")))
            elif row is None:
                counts["open"] += 1
                counts["overdue"] += now - start > OVERDUE
            elif ((row.ev, row.dep) != (fixture["home"], fixture["away"]) or abs(row.tarih_utc - start) > MOVED
                    or not timestamp(record["recorded_at_utc"]) < row.tarih_utc < archive.updated):
                counts["open"] += 1
                counts["needs_review"] += 1
            else:
                counts["settled"] += 1
                results.append(dict(event_id=row.mac_id, home=row.ev, away=row.dep, league=ncaa.CODE, status="final",
                                    start_utc=row.tarih_utc.isoformat(), captured_at=archive.updated.isoformat(),
                                    source_url=SOURCE_URL, home_score=int(row.ev_skor), away_score=int(row.dep_skor)))
        check = prospective.settle(record, results, now)
        batches.append(dict(record=RECORDS + name, forecast_sha256=record["payload_sha256"], checked_at_utc=now.isoformat(),
                            games=[kept.get((record["payload_sha256"], game["event_id"]), game) for game in check["games"]]))
    return dict(spec="daily-research-v1", league=ncaa.CODE, checked_at_utc=now.isoformat(), settlements=batches), counts


def full_text(value):
    return json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)


def run(archive, ledger, odds, output, clock):
    """Write the new record, check and read into output. Return the public counts and unresolved spellings."""
    now, output, ledger = clock(), Path(output), Path(ledger)
    if not pd.Timedelta(0) <= now - archive.updated <= SOURCE_AGE:
        raise LiveError("The archive was not updated in this run")
    season, records, (path, previous) = ncaa.season_of(now), read_records(ledger), last_check(ledger)
    frozen = [item["fixture"] for record in records.values() for item in record["forecasts"]]
    listings, before, newest = read_bulletins(odds, season)
    exact = directory(archive.teams.get(season, []), archive.outsiders.get(season, []))
    source = Source(archive, season)
    learned, contradicted = learn(listings, exact, source)
    names = {**exact, **learned}
    fresh = newest is not None and pd.Timedelta(0) <= now - newest[0] <= BULLETIN_AGE
    chosen, counts, unresolved = choose(newest, names, source, frozen, now) if fresh else ([], Counter(), [])
    counts.update(old_bulletin=int(not fresh), learned_names=len(learned), contradicted_names=contradicted)

    past = [] if season != READ_SEASON or (ledger / READ).exists() else past_games(before, names, source)
    counts["read_games"] = len(past)
    past = past if len(past) >= READ_PICKS else []
    if chosen or past:
        values = season_fit(archive.games, [game for game, _ in chosen], season, [game.mac_id for game, _ in past])
        predictor = Predictor(archive.games, season)
        read = served_read(past, values, predictor, season, clock()) if past else None
        if read:
            create_exclusive(output / READ, full_text(read) + "\n")
        ready, after = [], clock()
        for game, event in chosen:
            prediction = predictor(game.teams, event["start"], values[game.mac_id], after)
            if not prediction["selection_eligible"]:
                counts["gate_refused"] += 1
            elif not confident(prediction):
                counts["below_confidence"] += 1
            else:
                ready.append((prediction, dict(
                    event_id=game.mac_id, league=ncaa.CODE, home=game.teams[0], away=game.teams[1],
                    home_name=event["home"], away_name=event["away"], start_utc=event["start"].isoformat(),
                    status="scheduled", captured_at=archive.updated.isoformat(), source_url=SOURCE_URL,
                    bulletin_event_id=event["event_id"], bulletin_captured_at=event["captured"].isoformat()), game))
        # The fit takes time, so the clock is read again: nothing is recorded after its tip-off.
        recorded = clock()
        late = [row for row in ready if min(row[2].start, timestamp(row[1]["start_utc"])) <= recorded]
        counts["started"] += len(late)
        ready = sorted((row for row in ready if row not in late), key=lambda row: (row[1]["start_utc"], row[1]["event_id"]))
        counts["frozen"] = len(ready)
        if ready:
            name = stamp(recorded) + ".json"
            records[name] = prospective.freeze([row[0] for row in ready], [row[1] for row in ready],
                                               output / "forecasts" / name, now=recorded)
    if records:
        checked = clock()
        report, settled = settle(records, previous, archive, checked)
        counts += settled
        create_exclusive(output / f"check_{stamp(checked)}.json", difference(path, report) or full_text(report))
    return dict({name: int(counts[name]) for name in COUNTS}, unresolved_names=unresolved,
                bulletin_captured_at_utc=newest[0].isoformat() if newest else None)


# Checks in the refresh job.

def iso(text):
    return isinstance(text, str) and timestamp(text).isoformat() == text


def listing(odds, captured):
    """The events of the snapshot taken at that time, from this checkout."""
    path = Path(odds) / f"iddaa_{stamp(timestamp(captured))}.json"
    require(iso(captured) and path.is_file(), "a bulletin that is not in the repository")
    return college(json.loads(path.read_text(encoding="utf-8")))[1]


def check_record(name, record, frozen, odds, root, now):
    """Refuse a new record unless every game is a bulletin game and every field is a known one."""
    require(set(record) == PAYLOAD and record["spec"] == prospective.SPEC, "record fields")
    prospective.verify(record)
    recorded = timestamp(record["recorded_at_utc"])
    require(iso(record["recorded_at_utc"]) and name == stamp(recorded) + ".json", "record name")
    require(-pd.Timedelta(minutes=5) <= now - recorded <= RECORD_AGE, "record time")
    require(HEX.fullmatch(record["source_code_sha256"])
            and (record["git_revision"] is None or re.fullmatch(r"[0-9a-f]{40}", record["git_revision"])), "code identity")
    require(all(HEX.fullmatch(value) and re.fullmatch(r"data/[\w./-]+", path) and ".." not in path and (Path(root) / path).is_file()
                for path, value in record["datasets"].items()), "dataset names")
    # Fixed sentences of prospective.freeze.
    require(all(len(record[field]) < 250 and not re.search(r"\d", record[field]) for field in ("selection_rule", "note")),
            "record text")
    taken = {value for fixture in frozen for value in (fixture["event_id"], fixture["bulletin_event_id"])}
    bulletins = {}
    for item in record["forecasts"]:
        require(set(item) == {"fixture", "prediction"}, "forecast fields")
        fixture, p = item["fixture"], item["prediction"]
        require(set(fixture) == FIXTURE and set(p) == PREDICTION and set(p["data_quality"]) == set(QUALITY), "forecast fields")
        require(all(CODE_ID.fullmatch(fixture[field]) for field in ("event_id", "home", "away")), "game identity")
        require((fixture["league"], fixture["status"], fixture["source_url"]) == (ncaa.CODE, "scheduled", SOURCE_URL),
                "fixture constants")
        require(not taken & {fixture["event_id"], fixture["bulletin_event_id"]}, "a second forecast for one game")
        taken |= {fixture["event_id"], fixture["bulletin_event_id"]}
        captured = fixture["bulletin_captured_at"]
        if captured not in bulletins:
            bulletins[captured] = listing(odds, captured)
        event = bulletins[captured].get(fixture["bulletin_event_id"])
        start = timestamp(fixture["start_utc"])
        require(event and (event["home"], event["away"], event["start"].isoformat())
                == (fixture["home_name"], fixture["away_name"], fixture["start_utc"]), "a game that is not in the bulletin")
        require(iso(fixture["captured_at"]) and recorded - SOURCE_AGE <= timestamp(fixture["captured_at"]) <= recorded < start
                <= recorded + WINDOW
                # The fit runs after the bulletin is chosen.
                and pd.Timedelta(0) <= recorded - timestamp(captured) <= BULLETIN_AGE + pd.Timedelta(hours=1), "fixture times")
        numbers = [p[field] for field in ("ev_kazanir", "ev_skor", "dep_skor", "fark", "toplam")]
        require(all(type(value) is float for value in numbers)
                and all(len(p[field]) == 2 and all(type(value) is float for value in p[field]) for field in ("fark_80", "toplam_80")),
                "prediction numbers")
        validate_prediction(p)
        require((p["lig"], p["ev"], p["dep"], p["tarih_utc"], p["model"], p["note"], p["uzatma"], p["az_veri"])
                == (ncaa.CODE, fixture["home"], fixture["away"], fixture["start_utc"], SPEC, NOTE, None, []), "prediction identity")
        require(all(HEX.fullmatch(p[field]) for field in ("dataset_sha256", "prediction_fingerprint", "ncaa_live_sha256"))
                and SEASON.fullmatch(p["calibration_season"]), "prediction provenance")
        quality = p["data_quality"]
        require(p["selection_eligible"] is p["experimental"] is quality["diagnostic_gate_passed"] is True
                and p["recommendation_validated"] is quality["recommendation_validated"] is False
                and (quality["status"], quality["issues"]) == ("observed_history_available", [])
                and iso(quality["information_cutoff_utc"]) and confident(p), "a game that fails the serving rules")


def check_report(report, records, previous, now):
    """Refuse a check that leaves out a forecast, changes a recorded final or holds another score."""
    require(set(report) == {"spec", "league", "checked_at_utc", "settlements"}
            and (report["spec"], report["league"]) == ("daily-research-v1", ncaa.CODE), "check fields")
    checked, kept = timestamp(report["checked_at_utc"]), finals_of(previous)
    require(iso(report["checked_at_utc"]) and checked <= now + pd.Timedelta(minutes=5), "check time")
    require([batch["record"] for batch in report["settlements"]] == [RECORDS + name for name in sorted(records)],
            "the records of a check")
    for batch, name in zip(report["settlements"], sorted(records)):
        record = records[name]
        require(set(batch) == {"record", "forecast_sha256", "checked_at_utc", "games"}
                and batch["forecast_sha256"] == record["payload_sha256"]
                and batch["checked_at_utc"] == report["checked_at_utc"] and len(batch["games"]) == len(record["forecasts"]),
                "settlement fields")
        for game, item in zip(batch["games"], record["forecasts"]):
            fixture = item["fixture"]
            identity = {field: fixture[field] for field in ("event_id", "home", "away")}
            old = kept.pop((record["payload_sha256"], fixture["event_id"]), None)
            if old or game.get("status") != "final":
                require(game == (old or dict(identity, status="pending")), "a changed settlement")
                continue
            expected = dict(identity, status="final", result_source=SOURCE_URL, captured_at=game.get("captured_at"),
                            **prospective.score(item["prediction"], game.get("actual_home"), game.get("actual_away")))
            require(set(game) == set(expected) and all(
                type(game[field]) is type(value) and (np.isclose(game[field], value) if type(value) is float
                                                      else game[field] == value)
                for field, value in expected.items()), "a settlement that does not follow from its score")
            # A moved game is settled within MOVED of its frozen start.
            require(iso(game["captured_at"]) and max(timestamp(fixture["start_utc"]) - MOVED, timestamp(record["recorded_at_utc"]))
                    < timestamp(game["captured_at"]) <= checked, "settlement time")
    require(not kept, "a settlement that disappeared")


def check_read(value, now):
    cells = ("all_games", "picks_75", "picks_80", "priced_model", "priced_market")
    require(set(value) == {"spec", "protocol", "read_at_utc", "season", "gate_refused", "decision", *cells}
            and (value["spec"], value["protocol"]) == (READ_SPEC, PROTOCOL) and value["season"] == ncaa.label(READ_SEASON)
            and type(value["gate_refused"]) is int and iso(value["read_at_utc"])
            and timestamp(value["read_at_utc"]) <= now + pd.Timedelta(minutes=5), "read fields")
    for name in cells:
        n, hits = value[name].get("n"), value[name].get("hits", 0)
        require(type(n) is int and type(hits) is int and 0 <= hits <= n and value[name] == cell(n, hits), "read numbers")
    require(value["picks_75"]["n"] >= READ_PICKS and value["decision"] == read_decision(value["picks_75"]), "read decision")


def accept(source, ledger, odds, root, now):
    """Checked texts by path for the new files of an artifact. Writes nothing."""
    source, ledger = Path(source), Path(ledger)
    files = {path.relative_to(source).as_posix(): path for path in source.rglob("*") if not path.is_dir() or path.is_symlink()}
    kinds = [[name for name in files if re.fullmatch(pattern, name)]
             for pattern in (r"forecasts/\d{8}T\d{12}Z\.json", r"check_\d{8}T\d{12}Z\.json", re.escape(READ))]
    require(set(files) == {"budget.json", "latest.json"}.union(*kinds) and all(len(names) <= 1 for names in kinds),
            "unexpected file names")
    texts = {}
    for name in sum(kinds, []):
        path = files[name]
        require(path.is_file() and not path.is_symlink() and path.stat().st_size <= 20_000_000, "not a regular file")
        text = path.read_text(encoding="utf-8")
        if (ledger / name).exists():
            # The same artifact taken twice; a frozen file is never changed.
            require((ledger / name).read_text(encoding="utf-8") == text, "a frozen file was changed")
        else:
            texts[name] = text
    records = read_records(ledger)
    frozen = [item["fixture"] for record in records.values() for item in record["forecasts"]]
    forecast, check, read = (next((name for name in names if name in texts), None) for names in kinds)
    values = {name: json.loads(text) for name, text in texts.items()}
    if forecast:
        check_record(Path(forecast).name, values[forecast], frozen, odds, root, now)
        # The exact form in which run() writes it, so a repeated key cannot hide other text.
        require(texts[forecast] == full_text(values[forecast]), "file format")
        records[Path(forecast).name] = values[forecast]
        require(check, "a forecast without a check")
    if check:
        path, previous = last_check(ledger)
        require(path is None or path.name < check, "a check older than the published one")
        reader = CheckReader(lambda path: values[check] if path.name == check
                             else json.loads(path.read_text(encoding="utf-8")))
        report = reader.read(ledger / check)
        require(check == f"check_{stamp(timestamp(report['checked_at_utc']))}.json", "check name")
        check_report(report, records, previous, now)
        require(texts[check] == (difference(path, report) or full_text(report)), "file format")
    if read:
        check_read(values[read], now)
        require(texts[read] == full_text(values[read]) + "\n", "file format")
    return texts
