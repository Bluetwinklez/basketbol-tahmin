"""Research-only exact settlement of the five frozen Dec 18–19 Argentina pairs."""
import hashlib
import json
from datetime import datetime
from math import log
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup

from bbtahmin.veri.argentina import team

MANIFEST = "a1edd24913930a97acea59da9430b88b752a3e11d33444550ad4edd36679b66c"
PUBLIC = datetime.fromisoformat("2026-12-17T04:55:24Z")
ZONE = ZoneInfo("America/Argentina/Buenos_Aires")
ROUND_END = datetime.fromisoformat("2026-12-19T23:00:00Z")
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


def frozen_rows(manifest):
    body = dict(manifest)
    recorded = body.pop("payload_sha256")
    encoded = json.dumps(body, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    if recorded != MANIFEST or hashlib.sha256(encoded).hexdigest() != MANIFEST:
        raise ValueError("Preregistration mismatch")
    rows = [r for r in body["rows"] if r["league"] == "ARG_LNB"
            and datetime.fromisoformat(r["scheduled_tip_utc"]) < ROUND_END]
    if len(rows) != 5 or len({r["event_id"] for r in rows}) != 5:
        raise ValueError("Wrong Argentina cohort")
    return rows
