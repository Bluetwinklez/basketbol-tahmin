"""Capture versioned inputs for prospective EN1/EN2 and EuroLeague research."""

import csv
import hashlib
import io
import json
from pathlib import Path
import subprocess
from urllib.error import URLError
from urllib.request import urlopen

import pandas as pd

from bbtahmin.football.data import key

SOURCES = {"EN1": "E0", "EN2": "E1"}
CLUB = {
    "ABA_CZV": "RED",
    "ABA_DUB": "DUB",
    "ABA_PAR": "PAR",
    "TR_BSL_1": "IST",
    "TR_BSL_4": "ULK",
    "TR_BSL_9": "BES",
}
ALIASES = {
    "Man City": "manchester city",
    "Man United": "manchester united",
    "Wolves": "wolverhampton wanderers",
    "Nott'm Forest": "nottingham forest",
    "QPR": "queens park rangers",
    "Sheffield Weds": "sheffield wednesday",
    "West Brom": "west bromwich albion",
    "Brighton": "brighton & hove albion",
    "Tottenham": "tottenham hotspur",
}


def now():
    return pd.Timestamp.now(tz="UTC")


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf8",
    )
    temp.replace(path)


def read(path, default):
    return json.loads(path.read_bytes()) if path.exists() else default


def shot_snapshot(root, league, history, season, cache):
    division = SOURCES[league]
    short = season[2:4] + season[-2:]
    official = f"https://www.football-data.co.uk/mmz4281/{short}/{division}.csv"
    candidates = [official]
    try:
        revision = subprocess.check_output(
            [
                "gh",
                "api",
                "repos/Char2mant/futbol-veri-aynasi/commits/HEAD",
                "--jq",
                ".sha",
            ],
            text=True,
            timeout=15,
        ).strip()
        candidates.append(
            f"https://raw.githubusercontent.com/Char2mant/futbol-veri-aynasi/{revision}/data/fd/{short}/{division}.csv"
        )
    except (OSError, subprocess.SubprocessError):
        pass
    by_match = {
        (r.date, r.home, r.away): r
        for r in history.itertuples()
        if r.league == league and r.season == season and r.status == "final"
    }
    clubs = {t for _, h, a in by_match for t in (h, a)}

    def club(name):
        simple = key(ALIASES.get(name, name))
        matches = [
            c
            for c in clubs
            if (
                key(c).removeprefix("afc ").removesuffix(" afc").removesuffix(" fc")
                == simple
                or key(c).startswith(simple + " ")
            )
        ]
        return matches[0] if len(matches) == 1 else None

    errors = []
    for url in candidates:
        try:
            with urlopen(url, timeout=10) as response:
                raw = response.read()
            seen = now()
            reader = csv.DictReader(
                io.StringIO(raw.decode("utf-8-sig", errors="replace"))
            )
            if not {
                "HST",
                "AST",
                "FTHG",
                "FTAG",
                "HomeTeam",
                "AwayTeam",
                "Date",
            } <= set(reader.fieldnames or []):
                raise ValueError("missing score or shot fields")
            observations = {}
            rejected = 0
            for line in reader:
                if not line["Date"]:
                    continue
                date = pd.to_datetime(line["Date"], dayfirst=True).date().isoformat()
                game = by_match.get(
                    (date, club(line["HomeTeam"]), club(line["AwayTeam"]))
                )
                if (
                    game is None
                    or date >= seen.date().isoformat()
                    or not all(
                        str(line[k]).isdigit() for k in ("HST", "AST", "FTHG", "FTAG")
                    )
                    or (game.home_goals, game.away_goals)
                    != (int(line["FTHG"]), int(line["FTAG"]))
                ):
                    rejected += 1
                    continue
                if game.event_id in observations:
                    raise ValueError("duplicate shot match")
                observations[game.event_id] = [
                    date,
                    game.home,
                    game.away,
                    int(line["HST"]),
                    int(line["AST"]),
                ]
            if not observations:
                raise ValueError("no matching completed matches")
            digest = hashlib.sha256(raw).hexdigest()
            cache.mkdir(parents=True, exist_ok=True)
            raw_path = cache / (digest + ".csv")
            if not raw_path.exists():
                raw_path.write_bytes(raw)
            mapping = hashlib.sha256(
                json.dumps(observations, sort_keys=True).encode()
            ).hexdigest()[:16]
            path = root / "sources" / f"{league}-{digest}-{mapping}.json"
            snapshot = read(path, {})
            if not snapshot:
                snapshot = dict(
                    url=url,
                    raw_sha256=digest,
                    seen_utc=seen.isoformat(),
                    season=season,
                    excluded=rejected,
                    games=observations,
                )
                write(path, snapshot)
            return path.name, snapshot, errors
        except (URLError, OSError, ValueError, TimeoutError) as exc:
            errors.append(f"{url}: {exc}")
    return None, {}, errors


def calendar_snapshot(repo, out, revision):
    games = {}
    for competition in ("ABA", "TR_BSL"):
        frame = pd.read_parquet(repo / f"data/competitions/{competition}.parquet")
        for r in frame.itertuples():
            clubs = [CLUB[t] for t in (r.ev, r.dep) if t in CLUB]
            if (
                not clubs
                or getattr(r, "status", "final") != "final"
                or min(r.ev_skor, r.dep_skor) <= 0
                or r.ev_skor == r.dep_skor
            ):
                continue
            captured, played = (
                pd.Timestamp(r.captured_at_utc),
                pd.Timestamp(r.tarih_utc),
            )
            if (
                not played <= captured <= now()
                or played < now().normalize() - pd.Timedelta(days=40)
            ):
                continue
            games[r.mac_id] = dict(
                clubs=clubs,
                played=played.isoformat(),
                captured=captured.isoformat(),
                precision=r.date_precision,
                source=r.source_url,
                competition=competition,
                provider_teams=[r.ev, r.dep],
                score=[int(r.ev_skor), int(r.dep_skor)],
            )
    digest = hashlib.sha256(json.dumps(games, sort_keys=True).encode()).hexdigest()
    path = out / "sources" / f"calendar-{digest}.json"
    if not path.exists():
        write(path, dict(revision=revision, seen_utc=now().isoformat(), games=games))
    return path.name, games
