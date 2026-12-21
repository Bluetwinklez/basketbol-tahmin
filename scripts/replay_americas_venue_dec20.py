"""Research-only exact settlement of the two frozen Dec 20 Argentina pairs and the NBA clock holds."""
import argparse
import hashlib
import json
from datetime import datetime
from math import log
from pathlib import Path
import re
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup

from bbtahmin.veri.argentina import team

MANIFEST = "a1edd24913930a97acea59da9430b88b752a3e11d33444550ad4edd36679b66c"
PUBLIC = datetime.fromisoformat("2026-12-17T04:55:24Z")
ZONE = ZoneInfo("America/Argentina/Buenos_Aires")
SLICE = {"ARG_LNB_20fc55a7d5ac1369877b6f4f", "ARG_LNB_bae07513995086b0621073b6"}
PRIOR = "26a6356bd24eba02e6f203156959a2795607fc84f2a057441891aac5bd8f1e4b"
MONTHS = ("enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre").split()


def unique(root, selector):
    nodes = root.select(selector)
    if len(nodes) != 1:
        raise ValueError(f"Not exactly one {selector}")
    return nodes[0]


def official_detail(html):
    soup = BeautifulSoup(html, "html.parser")
    header = unique(soup, ".contenedor-info-partido-no-comenzado")
    status = unique(header, "#status-partido").get_text(strip=True).casefold()
    if status != "finalizado":
        raise ValueError("Detail is not a final")
    dt = unique(header, ".info-fecha-campo").select("span")
    day, month, year = dt[0].get_text(strip=True).casefold().split()
    local = datetime.fromisoformat(f"{year}-{MONTHS.index(month)+1:02d}-{int(day):02d}T{dt[1].get_text(strip=True)}")
    identities, scores = [], []
    for side in ("local", "visitante"):
        score = unique(header, f"#score-{side}")
        holder = score.find_parent(class_="contenedor-equipo-no-comenzado")
        identities.append(team(unique(holder, ".nombre").get_text(strip=True)))
        scores.append(int(score.get_text(strip=True)))
    ending = unique(soup, "li.accion.FINAL-PARTIDO")
    periods = [int(unique(x, ".titulo span").get_text(strip=True))
               for x in soup.select("li.accion.FINAL-PERIODO")]
    terminal = int(unique(ending, ".titulo span").get_text(strip=True))
    if (terminal < 4 or sorted(periods) != list(range(1, terminal + 1))
            or min(scores) <= 0 or max(scores) > 250 or scores[0] == scores[1]):
        raise ValueError("Incomplete period sequence or invalid score")
    return tuple(identities), tuple(scores), local.replace(tzinfo=ZONE), terminal


def official_board(html):
    rows = []
    for row in BeautifulSoup(html, "html.parser").select("tr.fila-tabla-calendarios"):
        labels = tuple(team(x.get_text(strip=True)) for x in row.select("td.celda-nombre"))
        raw = [x.get_text(strip=True) for x in row.select("td.resultados")]
        if len(labels) != 2 or len(raw) != 2 or not all(s.isdecimal() for s in raw):
            continue
        local = datetime.strptime(unique(row, "td.fecha-campo strong").get_text(" ", strip=True),
                                  "%d/%m/%Y %H:%M").replace(tzinfo=ZONE)
        slug = unique(row, "a[href*='/laliga/partido/']")["href"].split("/")[-1]
        rows.append((labels, tuple(map(int, raw)), local, slug))
    return rows


def compare(row, detail, board, observed, ledger_row=None):
    clubs, scores, start, periods = detail
    slug = urlsplit(row["fixture_source"]).path.split("/")[-1]
    observed = datetime.fromisoformat(observed)
    if (clubs != (row["home"], row["away"]) or start != datetime.fromisoformat(row["scheduled_tip_utc"])
            or not datetime.fromisoformat(row["reference_frozen_at"]) < PUBLIC
            < start.replace(hour=0, minute=0) <= start < observed):
        raise ValueError("Ordered teams, kickoff, or chronology mismatch")
    rows = [b for b in board if (b[0], b[2], b[3]) == (clubs, start, slug)]
    if len(rows) != 1 or rows[0][1] != scores:
        raise ValueError("Official listing and detail do not agree")
    y = scores[0] > scores[1]
    if ledger_row is not None:
        if not (ledger_row["reference_sha256"] == row["reference_sha256"]
                and (ledger_row["home"], ledger_row["away"]) == clubs
                and (ledger_row["actual_home"], ledger_row["actual_away"]) == scores
                and ledger_row["winner_correct"] == ((row["reference_home"] >= .5) == y)):
            raise ValueError("Ledger conflicts with the original and official final")

    def metrics(p):
        return dict(correct=int((p >= .5) == y), brier=(p-y)**2, log_loss=-log(p if y else 1-p))

    return dict(event_id=row["event_id"], scores=scores, periods=periods,
                official_url=row["fixture_source"], scheduled_tip_utc=row["scheduled_tip_utc"],
                match_local_date=start.date().isoformat(), reference_sha256=row["reference_sha256"],
                already_in_main_ledger=ledger_row is not None, reference=metrics(row["reference_home"]),
                candidate=metrics(row["candidate_home"]))


# Source aliases are constrained to verified publisher club IDs.
NBA_SLUGS = ("was-vs-bkn", "hou-vs-tor", "phx-vs-mem", "uta-vs-cle", "sac-vs-mia",
             "okc-vs-atl", "sas-vs-nop", "det-vs-bos", "gsw-vs-mil", "ind-vs-lac")
ALIASES = {
    "BRK": ("BKN", "BKN", 1610612751, "17"), "WAS": ("WAS", "WSH", 1610612764, "27"),
    "PHO": ("PHX", "PHX", 1610612756, "21"), "UTA": ("UTA", "UTAH", 1610612762, "26"),
    "NOP": ("NOP", "NO", 1610612740, "3"), "SAS": ("SAS", "SA", 1610612759, "24"),
    "GSW": ("GSW", "GS", 1610612744, "9"),
}


def nba_review(row, page, summary, game_id, captured):
    header, playback = page["game"], page["playByPlay"]
    event, = summary["header"]["competitions"]
    start = datetime.fromisoformat(row["scheduled_tip_utc"])
    source_starts = [datetime.fromisoformat(s) for s in (header["gameTimeUTC"], event["date"])]
    if (header["gameId"] != game_id or playback["gameId"] != game_id
            or event["id"] != row["event_id"] or source_starts != [start, start]
            or not datetime.fromisoformat(row["reference_frozen_at"]) < PUBLIC < start):
        raise ValueError("NBA cross-source identity or chronology mismatch")
    sides = {r["homeAway"]: r for r in event["competitors"]}
    if len(event["competitors"]) != 2 or set(sides) != {"home", "away"}:
        raise ValueError("NBA ordered sides not unique")
    for side, peer in sides.items():
        official, code = header[side+"Team"], row[side]
        a, b, nba_club, espn_club = ALIASES.get(code, (code, code, None, None))
        if ((official["teamTricode"], peer["team"]["abbreviation"]) != (a, b)
                or (nba_club is not None and (official["teamId"], str(peer["team"]["id"])) != (nba_club, espn_club))):
            raise ValueError("NBA club identity mismatch")
    actions = playback["actions"]
    status = event["status"]["type"]
    if header["gameStatus"] == 2 and status["completed"] is False and status["name"] == "STATUS_IN_PROGRESS":
        return {"evidence": "in_progress_not_scored", "period": header["period"],
                "official_clock": header["gameStatusText"],
                "explicit_nba_first_action_utc": actions[0].get("timeActual") if actions else None}
    period = header["period"]
    if (header["gameStatus"] != 3 or header["gameClock"] != "PT00M00.00S"
            or period != 4 or header["gameStatusText"] != "Final"
            or status["completed"] is not True or status["name"] != "STATUS_FINAL"):
        raise ValueError("Unverified NBA terminal state")
    score = []
    for side in ("home", "away"):
        official = header[side+"Team"]
        quarters = official["periods"]
        points = [q["score"] for q in quarters]
        if ([q["period"] for q in quarters] != [1, 2, 3, 4] or any(type(x) is not int or x < 0 for x in points)
                or sum(points) != official["score"] or official["score"] != int(sides[side]["score"])):
            raise ValueError("NBA final scores or period totals disagree")
        score.append(official["score"])
    first, last = summary["plays"][0], summary["plays"][-1]
    begin, end = (datetime.fromisoformat(x["wallclock"]) for x in (first, last))
    if (first["type"]["text"] != "Jumpball" or first["period"]["number"] != 1
            or last["type"]["text"] != "End Game" or last["period"]["number"] != 4
            or [last["homeScore"], last["awayScore"]] != score
            or not (start <= begin < end <= captured) or min(score) <= 0 or len(set(score)) != 2):
        raise ValueError("NBA secondary exact events do not agree")
    # At this capture the official final feed lacked second-precision endpoints.
    # If a later capture exposes them, require separate action-clock corroboration.
    if not actions or actions[0].get("timeActual") or actions[-1].get("timeActual"):
        raise ValueError("Official action coverage changed; review exact clocks separately")
    return dict(evidence="official_final_but_exact_nba_clock_missing_not_scored",
                score=score, espn_tip_utc=first["wallclock"], espn_final_utc=last["wallclock"])


def run(root, manifest_path, prior_path):
    manifest = json.loads(manifest_path.read_bytes())
    claimed = manifest.pop("payload_sha256")
    encode = json.dumps(manifest, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    if claimed != MANIFEST or hashlib.sha256(encode).hexdigest() != MANIFEST:
        raise ValueError("Changed preregistered manifest")
    prior_raw = prior_path.read_bytes()
    if hashlib.sha256(prior_raw).hexdigest() != PRIOR:
        raise ValueError("Changed prior research receipt")
    prior = json.loads(prior_raw)
    rows = {r["event_id"]: r for r in manifest["rows"]}
    board_raw = (root / "arg/listing20.html").read_bytes()
    board_at = (root / "arg/listing20.utc").read_text(encoding="utf8").strip()
    board = official_board(board_raw)
    arg = []
    for key in sorted(SLICE):
        f = root / f"arg/{key}.html"
        body = f.read_bytes()
        observed = f.with_suffix(".utc").read_text(encoding="utf8").strip()
        r = compare(rows[key], official_detail(body), board, observed)
        # No live-ledger query here. It is a separate scope from this replay.
        r.pop("already_in_main_ledger")
        arg.append(dict(r, observed_utc=observed, sha256=hashlib.sha256(body).hexdigest()))
    nba = []
    for i, slug in enumerate(NBA_SLUGS):
        key, nba_id = str(401910149+i), f"0022600{400+i}"
        f = root / f"src/{slug}-{nba_id}.play-by-play"
        n = Path(str(f)+".html").read_bytes()
        e = (root / f"src/{key}.json").read_bytes()
        match = re.search(rb'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', n)
        page = json.loads(match[1])["props"]["pageProps"]
        ntime = Path(str(f)+".utc").read_text(encoding="utf8").strip()
        etime = (root / f"src/{key}.utc").read_text(encoding="utf8").strip()
        checked = min(datetime.fromisoformat(t) for t in (ntime, etime))
        result = nba_review(rows[key], page, json.loads(e), nba_id, checked)
        nba.append(dict(result, event_id=key, nba_url=f"https://www.nba.com/game/{slug}-{nba_id}/play-by-play",
                        espn_event_id=key, nba_captured=ntime, espn_captured=etime,
                        nba_sha256=hashlib.sha256(n).hexdigest(), espn_sha256=hashlib.sha256(e).hexdigest()))
    new, total = {}, {}
    for arm in ("reference", "candidate"):
        old, count = prior["epoch"][arm], len(arg)
        sums = {m: sum(r[arm][m] for r in arg) for m in ("correct", "brier", "log_loss")}
        n = old["n"] + count
        new[arm] = dict(n=count, correct=sums["correct"], brier=sums["brier"]/count, log_loss=sums["log_loss"]/count)
        total[arm] = dict(n=n, correct=old["correct"]+sums["correct"], **{
            k: (old[k]*old["n"]+sums[k])/n for k in ("brier", "log_loss")
        })
    return dict(research_only=True, n_registered=len(rows), manifest_sha256=MANIFEST, prior_sha256=PRIOR,
                board_sha256=hashlib.sha256(board_raw).hexdigest(), board_captured=board_at,
                argentina=arg, nba_audit=nba, new_argentina=new, epoch=total)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    for arg in ("captures", "manifest", "previous"):
        ap.add_argument(arg, type=Path)
    a = ap.parse_args()
    print(json.dumps(run(a.captures, a.manifest, a.previous), sort_keys=True, indent=2, allow_nan=False))
