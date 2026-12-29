"""Research-only comparison of the registered December 22 local Argentina slate."""
import argparse
import hashlib
import json
from datetime import datetime, timedelta
from math import log
from pathlib import Path
import re
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup

from bbtahmin.check_delta import CheckReader
from bbtahmin.veri.argentina import team

MANIFEST = "a1edd24913930a97acea59da9430b88b752a3e11d33444550ad4edd36679b66c"
PUBLIC = datetime.fromisoformat("2026-12-17T04:55:24Z")
ZONE = ZoneInfo("America/Argentina/Buenos_Aires")
EVENTS = {
    "ARG_LNB_0528cee7c8bb43dd6bfa0a73", "ARG_LNB_565f26fd065a2775aef79fbb",
    "ARG_LNB_71dce49dc9c0bad69da97053", "ARG_LNB_dd06174872334762b2d7a823",
}
PRIOR = "0ca7c5b25828481c67ff46752f460ff7e6f260c22003f935929d2faa18c233c3"
DAY = "2026-12-22"
BASE = "e905ae7c05b37d4442014987c6509aad7c828f15"
LEDGER = "data/basketball_ledger/check_20261223T003508075133Z.json"
MONTHS = ("enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre").split()


def unique(root, selector):
    nodes = root.select(selector)
    if len(nodes) != 1:
        raise ValueError(f"Not exactly one {selector}")
    return nodes[0]


def terminal_period(actions):
    """Accept a repeated identical closure pair only at the head of the reverse feed."""
    finish, quarter = "FINAL-PARTIDO", "FINAL-PERIODO"
    if not actions or actions[0][0] != finish:
        raise ValueError("Missing final action")
    terminal = actions[0][1]
    endings = sum(name == finish for name, _ in actions)
    prefix = [(finish, terminal), (quarter, terminal)] * endings
    earlier = [n for name, n in actions[len(prefix):] if name == quarter]
    if (terminal < 4 or endings not in (1, 2) or actions[:len(prefix)] != prefix
            or earlier != list(range(terminal - 1, 0, -1))):
        raise ValueError("Incomplete or conflicting final-period sequence")
    return terminal, endings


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
    actions = []
    for node in soup.select("li.accion"):
        marks = set(node.get("class", ())) & {"FINAL-PARTIDO", "FINAL-PERIODO"}
        if len(marks) > 1:
            raise ValueError("Ambiguous terminal marker")
        actions.append((next(iter(marks)), int(unique(node, ".titulo span").get_text(strip=True)))
                       if marks else ("other", 0))
    terminal, closures = terminal_period(actions)
    if min(scores) <= 0 or max(scores) > 250 or scores[0] == scores[1]:
        raise ValueError("Invalid score")
    return tuple(identities), tuple(scores), local.replace(tzinfo=ZONE), terminal, closures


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
    clubs, scores, start, periods, closures = detail
    slug = urlsplit(row["fixture_source"]).path.split("/")[-1]
    observed = datetime.fromisoformat(observed)
    if (observed.utcoffset() != timedelta(0)
            or clubs != (row["home"], row["away"]) or start != datetime.fromisoformat(row["scheduled_tip_utc"])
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

    return dict(event_id=row["event_id"], scores=scores, periods=periods, terminal_closure_pairs=closures,
                official_url=row["fixture_source"], scheduled_tip_utc=row["scheduled_tip_utc"],
                match_local_date=start.date().isoformat(), reference_sha256=row["reference_sha256"],
                already_in_main_ledger=ledger_row is not None, reference=metrics(row["reference_home"]),
                candidate=metrics(row["candidate_home"]))


def exact_reference(batches, pair):
    matches = [
        row | {"reference_sha256": batch["forecast_sha256"]}
        for batch in batches if batch["forecast_sha256"] == pair["reference_sha256"]
        for row in batch["games"] if row["event_id"] == pair["event_id"]
    ]
    if (len(matches) != 1 or matches[0]["status"] not in {"pending", "final"}
            or any(matches[0][side] != pair[side] for side in ("home", "away"))):
        raise ValueError("Missing or conflicting exact reference")
    return matches[0]


def extend(previous, rows, arm):
    if previous["n"] != 40 or len(rows) != 4:
        raise ValueError("Unexpected checkpoint size")
    return {
        "n": 44, "correct": previous["correct"] + sum(row[arm]["correct"] for row in rows),
        **{k: (40 * previous[k] + sum(row[arm][k] for row in rows)) / 44
           for k in ("brier", "log_loss")},
    }


def run(root, captured):
    def digest(b):
        return hashlib.sha256(b).hexdigest()

    manifest = json.loads((captured / "pairs.json").read_bytes())
    claimed = manifest.pop("payload_sha256")
    encoded = json.dumps(manifest, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    if claimed != MANIFEST or digest(encoded.encode()) != MANIFEST:
        raise ValueError("Preregistered input mismatch")
    prior_bytes = (captured / "prior.json").read_bytes()
    if digest(prior_bytes) != PRIOR:
        raise ValueError("Previous checkpoint mismatch")
    prior = json.loads(prior_bytes)
    pairs = [p for p in manifest["rows"] if p["league"] == "ARG_LNB"
             and datetime.fromisoformat(p["scheduled_tip_utc"]).astimezone(ZONE).date().isoformat() == DAY]
    if len(pairs) != 4 or {p["event_id"] for p in pairs} != EVENTS:
        raise ValueError("Incomplete Argentina local-date slice")
    board_bytes = (captured / "board.html").read_bytes()
    board_stamp = (captured / "board.utc").read_text(encoding="utf-8").strip()
    board = official_board(board_bytes)
    ledger_bytes = (root / LEDGER).read_bytes()
    batches = CheckReader().read(root / LEDGER)["settlements"]
    results = []
    for pair in pairs:
        reference = exact_reference(batches, pair)
        event = pair["event_id"]
        raw = (captured / f"{event}.html").read_bytes()
        stamp = (captured / f"{event}.utc").read_text(encoding="utf-8").strip()
        for t in (stamp, board_stamp):
            if datetime.fromisoformat(t).utcoffset() != timedelta(0):
                raise ValueError("Capture timestamps must be UTC")
        row = compare(pair, official_detail(raw), board,
                      min(stamp, board_stamp, key=datetime.fromisoformat),
                      reference if reference["status"] == "final" else None)
        row.update(main_status=reference["status"], source_sha256=digest(raw), detail_capture_utc=stamp)
        results.append(row)
    arms = ("reference", "candidate")
    return dict(
        main=BASE, date=DAY, research_only=True, n_registered=len(manifest["rows"]),
        manifest_sha256=MANIFEST, prior_sha256=PRIOR, ledger_sha256=digest(ledger_bytes),
        board_sha256=digest(board_bytes), board_capture_utc=board_stamp, rows=results,
        added={a: {k: sum(row[a][k] for row in results) / (1 if k == "correct" else 4)
                   for k in ("correct", "brier", "log_loss")} for a in arms},
        epoch={a: extend(prior["epoch"][a], results, a) for a in arms},
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    parser.add_argument("captures", type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.repo, args.captures), indent=2, sort_keys=True, allow_nan=False))
