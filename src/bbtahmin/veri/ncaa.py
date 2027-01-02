"""US college basketball (men) from the CollegeBasketballData API, held in memory only.

The terms bar republishing raw data and this repository is public, so nothing here writes a file
or prints; ncaa_store seals the live archive before it is stored. Error messages carry fixed words,
season labels and counts: never a key, a URL or a row.
"""
import json
import math
import re
import statistics
import time
import urllib.error
import urllib.request
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime
from http.client import HTTPException
from urllib.parse import urlencode

import pandas as pd

from ..odds import american_decimal, no_vig

CODE = "NCAAM"
BASE = "https://api.collegebasketballdata.com"
ROW_LIMIT = 3000
CALL_CAP = 120
ATTEMPTS = 4
MAX_BYTES = 50_000_000
# The source names a season by its second year; every row's label is checked against this.
SEASONS = tuple(range(2019, 2028))
# The first two seasons are never scored, so their lines are not fetched.
LINE_SEASONS = SEASONS[2:]
DIVISION_ONE_TEAMS = (300, 400)
STATUSES = {"scheduled", "in_progress", "final", "postponed", "cancelled"}
SEASON_TYPES = {"regular", "postseason", "preseason"}
GAME_FIELDS = ("id", "seasonLabel", "season", "seasonType", "startDate", "startTimeTbd", "neutralSite", "gameType",
               "status", "homeTeamId", "homePoints", "awayTeamId", "awayPoints")
KEY = re.compile(r"[A-Za-z0-9+/=_.~-]+")
LABEL = re.compile(r"(20\d\d)[-/]?(?:20)?(\d\d)")


class SourceError(ValueError):
    """A failure whose message is safe to print in a public log."""


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """urllib would send the Authorization header on to the redirect target."""

    def redirect_request(self, *args, **kwargs):
        return None


class Client:
    def __init__(self, key, cap=CALL_CAP, delay=1.0, opener=None, sleep=time.sleep):
        key = (key or "").strip()
        # http.client would quote a malformed header value, key included, in its own error.
        if not KEY.fullmatch(key):
            raise SourceError("CBBD_API_KEY is missing or malformed")
        self._headers = {"Authorization": f"Bearer {key}", "Accept": "application/json",
                         "User-Agent": "bbtahmin/0.3 research"}
        self._open = opener or urllib.request.build_opener(_NoRedirect).open
        self._sleep = sleep
        self.cap, self.delay, self.calls = cap, delay, 0

    def _once(self, url):
        """Body, problem, whether to retry and the wait the server asked for."""
        try:
            with self._open(urllib.request.Request(url, headers=self._headers), timeout=60) as response:
                raw = response.read(MAX_BYTES + 1)
                # read(amt) returns a short body instead of raising when the server closes early.
                missing = getattr(response, "length", None)
        except urllib.error.HTTPError as error:
            code = error.code
            after = error.headers.get("Retry-After") if error.headers else None
            error.close()
            wait = int(after) if after and after.isdigit() else 0
            return None, f"HTTP {code}", (code == 429 or 500 <= code < 600) and wait <= 120, wait
        except (OSError, HTTPException):
            return None, "network failure", True, 0
        if len(raw) > MAX_BYTES:
            return None, "response too large", False, 0
        if isinstance(missing, int) and missing > 0:
            return None, "incomplete response", True, 0
        return raw, None, False, 0

    def get(self, path, **query):
        """Rows of one endpoint. Errors are raised outside except blocks, so nothing is chained to them."""
        url = f"{BASE}{path}?{urlencode(query)}"
        for attempt in range(ATTEMPTS):
            if self.calls >= self.cap:
                raise SourceError(f"Call cap of {self.cap} reached")
            if self.calls:
                self._sleep(self.delay)
            self.calls += 1
            raw, problem, retry, wait = self._once(url)
            if problem is None:
                break
            if not retry or attempt == ATTEMPTS - 1:
                raise SourceError(f"{path}: {problem}")
            self._sleep(max(wait, 5 * 2 ** attempt))
        try:
            rows = json.loads(raw)
        except ValueError:
            rows = None
        if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
            raise SourceError(f"{path}: not a JSON list of objects")
        if len(rows) >= ROW_LIMIT:
            raise SourceError(f"{path}: {ROW_LIMIT} rows or more, the response may be cut")
        return rows


def label(season):
    return f"{season - 1}-{season % 100:02d}"


def label_matches(text, season):
    match = LABEL.fullmatch(text) if isinstance(text, str) else None
    return bool(match) and int(match[1]) == season - 1 and int(match[2]) == season % 100


def parse_time(text):
    """Aware time, or None for a missing, unreadable or naive one."""
    try:
        when = datetime.fromisoformat(text)
    except (TypeError, ValueError):
        return None
    return when if when.utcoffset() is not None else None


def windows(season, now):
    """Five windows a season, each far below the row limit; windows still in the future are left out."""
    days = (f"{season - 1}-10-01", f"{season - 1}-11-16", f"{season - 1}-12-16", f"{season}-01-16",
            f"{season}-02-11", f"{season}-07-01")
    edges = [pd.Timestamp(day, tz="UTC") for day in days]
    return [(start, end) for start, end in zip(edges, edges[1:]) if start < now]


def fetch_window(client, path, season, start, end, fields):
    # Both ends are inclusive at the source.
    part = client.get(path, season=season, startDateRange=start.strftime("%Y-%m-%dT%H:%M:%SZ"),
                      endDateRange=(end - pd.Timedelta(seconds=1)).strftime("%Y-%m-%dT%H:%M:%SZ"))
    times = [parse_time(row.get("startDate")) for row in part]
    outside = sum(when is not None and not start <= when < end for when in times)
    if outside:
        raise SourceError(f"{path} {label(season)}: {outside} rows outside the requested window")
    return [{field: row.get(field) for field in fields} for row in part]


def fetch_windows(client, path, season, now, fields):
    return [row for start, end in windows(season, now)
            for row in fetch_window(client, path, season, start, end, fields)]


def division_one(rows, season):
    """Ids of the teams that have a conference in that season."""
    ids = [row.get("id") for row in rows]
    if any(type(value) is not int for value in ids) or len(set(ids)) != len(ids):
        raise SourceError(f"/teams {label(season)}: missing or duplicate team id")
    teams = {row["id"] for row in rows if isinstance(row.get("conference"), str) and row["conference"].strip()}
    low, high = DIVISION_ONE_TEAMS
    if not low <= len(teams) <= high:
        raise SourceError(f"/teams {label(season)}: {len(teams)} teams with a conference, expected {low} to {high}")
    return teams


def structure_defect(row, season, seen):
    if type(row.get("id")) is not int:
        return "missing game id"
    if row["id"] in seen:
        return "duplicate game id"
    seen.add(row["id"])
    if parse_time(row.get("startDate")) is None:
        return "missing or naive time"
    if row.get("season") != season or not label_matches(row.get("seasonLabel"), season):
        return "unknown season label"
    if row.get("status") not in STATUSES:
        return "unknown status"
    if row.get("seasonType") not in SEASON_TYPES:
        return "unknown season type"
    if type(row.get("neutralSite")) is not bool:
        return "missing neutral mark"
    if type(row.get("homeTeamId")) is not int or type(row.get("awayTeamId")) is not int \
            or row["homeTeamId"] == row["awayTeamId"]:
        return "missing or identical teams"
    return None


def drop_reason(row, teams):
    if row["status"] != "final":
        return "not_final"
    if row["seasonType"] == "preseason" or "EXH" in str(row.get("gameType") or "").upper():
        return "exhibition"
    if row["homeTeamId"] not in teams or row["awayTeamId"] not in teams:
        return "not_division_one"
    return None


def score_defect(row):
    home, away = row.get("homePoints"), row.get("awayPoints")
    if type(home) is not int or type(away) is not int or min(home, away) <= 0:
        return "missing final score"
    return "equal final score" if home == away else None


def games_frame(rows, teams):
    """The frame walk_forward expects, and the counts per season.

    rows and teams are keyed by the source's season. All defects are counted first, so one run shows them all.
    """
    records, counts, defects, seen = [], {}, Counter(), set()
    for season in sorted(rows):
        count = counts[label(season)] = Counter(kept=0, neutral=0, time_to_be_decided=0, not_final=0, exhibition=0,
                                                not_division_one=0)
        for row in rows[season]:
            defect = structure_defect(row, season, seen)
            reason = None if defect else drop_reason(row, teams[season])
            if reason:
                count[reason] += 1
                continue
            defect = defect or score_defect(row)
            if defect:
                defects[f"{label(season)} {defect}"] += 1
                continue
            count["kept"] += 1
            count["neutral"] += row["neutralSite"]
            count["time_to_be_decided"] += row.get("startTimeTbd") is True
            records.append(dict(mac_id=f"{CODE}_{row['id']}", lig=CODE, sezon=label(season),
                                tarih_utc=parse_time(row["startDate"]), ev=f"{CODE}_{row['homeTeamId']}",
                                dep=f"{CODE}_{row['awayTeamId']}", ev_skor=row["homePoints"],
                                dep_skor=row["awayPoints"], tarafsiz_saha=row["neutralSite"]))
    if defects:
        raise SourceError("Source defects: " + "; ".join(f"{name}: {n}" for name, n in sorted(defects.items())))
    if not records:
        raise SourceError("No usable games")
    frame = pd.DataFrame(records)
    frame["tarih_utc"] = pd.to_datetime(frame.tarih_utc, utc=True)
    return (frame.sort_values(["tarih_utc", "mac_id"]).reset_index(drop=True),
            {name: dict(count) for name, count in counts.items()})


def home_probability(line):
    """Margin-free home probability of one provider, or None without two usable moneylines."""
    prices = line.get("homeMoneyline"), line.get("awayMoneyline")
    if any(isinstance(price, bool) or not isinstance(price, (int, float)) or not math.isfinite(price)
           or abs(price) < 100 for price in prices):
        return None
    return float(no_vig(*(american_decimal(price) for price in prices))[0])


def market_probabilities(rows):
    """Median margin-free home probability over providers, by mac_id."""
    result, seen = {}, set()
    for row in rows:
        game, lines = row.get("gameId"), row.get("lines") or []
        if type(game) is not int or game in seen:
            raise SourceError("/lines: missing or duplicate game id")
        seen.add(game)
        if not isinstance(lines, list) or not all(isinstance(line, dict) for line in lines):
            raise SourceError("/lines: unexpected line format")
        providers = {}
        for line in lines:
            probability = home_probability(line)
            if probability is not None:
                providers.setdefault(line.get("provider"), []).append(probability)
        if providers:
            result[f"{CODE}_{game}"] = statistics.median(statistics.median(values) for values in providers.values())
    return result


def collect(client, now):
    """Fetch everything before anything is scored: games frame, counts per season, market probabilities."""
    teams = {season: division_one(client.get("/teams", season=season), season) for season in SEASONS}
    rows = {season: fetch_windows(client, "/games", season, now, GAME_FIELDS) for season in SEASONS}
    frame, counts = games_frame(rows, teams)
    lines = [row for season in LINE_SEASONS
             for row in fetch_windows(client, "/lines", season, now, ("gameId", "lines"))]
    return frame, counts, market_probabilities(lines)


# The live archive: every final once, kept current with one ranged call a day.
LOOK_BACK, LOOK_AHEAD, MAX_BACK = pd.Timedelta(days=3), pd.Timedelta(days=2), pd.Timedelta(days=30)
# One /games and one /teams call, every attempt counted.
UPDATE_CALLS = 2 * ATTEMPTS
REBUILD_CALLS, SPARE_CALLS = 60, 6
# The thinnest completed season (2020-21) has 3,944 games; far fewer means a cut answer.
MIN_SEASON_GAMES = 3000
OPEN = {"scheduled", "in_progress"}


@dataclass
class Archive:
    games: pd.DataFrame
    teams: dict  # season: its Division I rows of /teams
    waiting: list  # games of the last window that have no usable final yet
    updated: pd.Timestamp
    # Newest season: its other rows of /teams. Their names tell a lower-division game from a failed name match.
    outsiders: dict = field(default_factory=dict)


def season_of(now):
    return now.year + (now.month >= 7)


def stale(archive, now):
    """Whether one window can no longer reach back to the last successful update."""
    return now - archive.updated > MAX_BACK - LOOK_BACK


def update_window(archive, now):
    """From 3 days before the last update to 2 days ahead, or None between seasons.

    It starts earlier after missed updates, or while an older game still waits for its final.
    MAX_BACK bounds it, so a game that never gets a final is given up after 30 days.
    """
    late = [pd.Timestamp(row["startDate"]) for row in archive.waiting]
    start = max(min([now - LOOK_BACK, archive.updated - LOOK_BACK, *late]), now - MAX_BACK).floor("D")
    season = season_of(now)
    first, last = (pd.Timestamp(day, tz="UTC") for day in (f"{season - 1}-10-01", f"{season}-07-01"))
    start, end = max(start, first), min((now + LOOK_AHEAD).ceil("D"), last)
    return (start, end) if start < end else None


def sift(rows, teams, season, seen):
    """Usable finals, games still open and defects by name.

    A defective row is left out and counted, so one bad game cannot block the league. Many of them
    mean that the format changed, and that is an error.
    """
    finals, waiting, defects = [], [], Counter()
    for row in rows:
        defect = structure_defect(row, season, seen)
        if defect is None and drop_reason(row, teams) is None:
            defect = score_defect(row)
            (waiting if defect else finals).append(row)
        elif defect is None and row["status"] in OPEN:
            waiting.append(row)
        if defect:
            defects[defect] += 1
    if defects.total() > 5 + len(rows) // 100:
        raise SourceError(f"/games {label(season)}: {defects.total()} of {len(rows)} rows are defective: "
                          + "; ".join(f"{name}: {n}" for name, n in sorted(defects.items())))
    return finals, waiting, defects


def season_teams(client, season):
    """Rows of the Division I teams, and of all other teams."""
    rows = client.get("/teams", season=season)
    members, parts = division_one(rows, season), ([], [])
    for row in rows:
        parts[row["id"] not in members].append({name: value for name, value in row.items() if isinstance(value, (str, int))})
    return parts


def merge_finals(games, new):
    """Add unseen finals. A stored final is never overwritten; the second value counts those that differ."""
    both = new.merge(games, on="mac_id", suffixes=("", "_stored"))
    fields = [name for name in games.columns if name != "mac_id"]
    changed = sum(any(row[name] != row[f"{name}_stored"] for name in fields) for _, row in both.iterrows())
    fresh = new[~new.mac_id.isin(games.mac_id)]
    if len(fresh):
        games = pd.concat([games, fresh]).sort_values(["tarih_utc", "mac_id"]).reset_index(drop=True)
    return games, changed


def facts(archive, now, new, changed, defects):
    starts = [parse_time(row["startDate"]) for row in archive.waiting]
    return dict(new_finals=new, changed_finals=changed, defective_rows=defects.total(),
                overdue=sum(when < now - pd.Timedelta(hours=6) for when in starts),
                upcoming=sum(when > now for when in starts))


def update(client, archive, now):
    """The archive with the finals of one ranged call merged in, and counts that are safe to publish."""
    window, season = update_window(archive, now), season_of(now)
    if window is None:
        archive = Archive(archive.games, archive.teams, [], now, archive.outsiders)
        return archive, facts(archive, now, 0, 0, Counter())
    rows = fetch_window(client, "/games", season, *window, GAME_FIELDS)
    teams, outsiders, games, changed = archive.teams, archive.outsiders, archive.games, 0
    # An archive from before outsiders were kept asks once more.
    if rows and (season not in teams or season not in outsiders):
        members, others = season_teams(client, season)
        teams, outsiders = {**teams, season: teams.get(season, members)}, {season: others}
    finals, waiting, defects = sift(rows, {row["id"] for row in teams.get(season, [])}, season, set())
    if finals:
        frame, _ = games_frame({season: finals}, {season: {row["id"] for row in teams[season]}})
        games, changed = merge_finals(games, frame)
    # A stored final that the source has reopened or withdrawn also stays as it is.
    stored, usable = set(archive.games.mac_id), {row["id"] for row in finals}
    undone = {row["id"] for row in rows if type(row["id"]) is int and f"{CODE}_{row['id']}" in stored} - usable
    waiting = [row for row in waiting if row["id"] not in undone]
    new = len(games) - len(archive.games)
    archive = Archive(games, teams, waiting, now, outsiders)
    return archive, facts(archive, now, new, changed + len(undone), defects)


def live_seasons(now):
    return range(SEASONS[0], season_of(now) + 1)


def rebuild_calls(now):
    return max(REBUILD_CALLS, SPARE_CALLS + sum(1 + len(windows(season, now)) for season in live_seasons(now)))


def rebuild(client, now):
    """The whole archive from the source, without lines."""
    teams, outsiders, finals, waiting, defects, seen = {}, {}, {}, [], Counter(), set()
    for season in live_seasons(now):
        rows = fetch_windows(client, "/games", season, now, GAME_FIELDS)
        if rows:
            teams[season], others = season_teams(client, season)
            outsiders = {season: others}
            finals[season], waiting, found = sift(rows, {row["id"] for row in teams[season]}, season, seen)
            defects += found
        if season < season_of(now) and len(finals.get(season, [])) < MIN_SEASON_GAMES:
            raise SourceError(f"/games {label(season)}: too few finals for a completed season")
    games, _ = games_frame(finals, {season: {row["id"] for row in rows} for season, rows in teams.items()})
    waiting = [row for row in waiting if now - MAX_BACK <= parse_time(row["startDate"]) < now + LOOK_AHEAD]
    archive = Archive(games, teams, waiting, now, outsiders)
    return archive, facts(archive, now, len(games), 0, defects)
