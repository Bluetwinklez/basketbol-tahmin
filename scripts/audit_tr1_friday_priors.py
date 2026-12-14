"""Read-only prospective enrollment of Friday TR1 lineup history."""
import argparse
from datetime import datetime, timedelta
from hashlib import sha256
import json
from pathlib import Path
from zoneinfo import ZoneInfo

if __package__:
    from .audit_football_lineup_cutoff import utc
    from .normalize_tff_lineup import MAX_BYTES, MatchFields
else:
    from audit_football_lineup_cutoff import utc
    from normalize_tff_lineup import MAX_BYTES, MatchFields

PLANS = {
    "317920": {
        "KASIMPAŞA A.Ş.": ("317895", "317902", "317918"),
        "FENERBAHÇE A.Ş.": ("317898", "317903", "317916"),
    },
    "317922": {
        "AMED SPORTİF FAALİYETLER": ("317892", "317904", "317915"),
        "GÖZTEPE A.Ş.": ("317896", "317902", "317914"),
    },
}
KICKOFF = utc("2026-12-18T17:00:00+00:00")
CUTOFF = KICKOFF - timedelta(minutes=30)
ISTANBUL = ZoneInfo("Europe/Istanbul")


def source_url(match):
    return f"https://www.tff.org/Default.aspx?macId={match}&pageID=29"


def fields(root, match):
    raw = (root / f"{match}.html").read_bytes()
    captured = utc((root / f"{match}.utc").read_text(encoding="utf-8").strip())
    if not raw or len(raw) > MAX_BYTES or not captured < CUTOFF:
        raise ValueError(f"Missing, oversized or late capture: {match}")
    p = MatchFields()
    p.feed(raw.decode("windows-1254"))
    p.close()
    if "Süper Lig" not in p.label("_dtMacBilgisi_lblOrganizasyonAdi"):
        raise ValueError(f"Not Süper Lig: {match}")
    displayed = datetime.strptime(p.label("_dtMacBilgisi_lblTarih"), "%d.%m.%Y - %H:%M")
    when = displayed.replace(tzinfo=ISTANBUL)
    teams = [p.label(f"_dtMacBilgisi_lnkTakim{i}") for i in (1, 2)]
    scores = [p.label("_dtMacBilgisi_lblTakim1Skor"), p.label("_dtMacBilgisi_Label12")]
    return p, when, teams, scores, dict(match_id=match, url=source_url(match),
                                        captured_utc=captured.isoformat(), sha256=sha256(raw).hexdigest())


def enrolled_prior(root, match, team):
    p, when, teams, scores, receipt = fields(root, match)
    if teams.count(team) != 1 or not all(score.isdecimal() for score in scores):
        raise ValueError(f"Missing ordered club or settled score: {match}")
    if not when < utc(receipt["captured_utc"]) < CUTOFF:
        raise ValueError(f"Prior match is on or after source capture: {match}")
    side = teams.index(team) + 1
    players = p.roster(side, "Kadrolar")
    if p.label(f"_grdTakim{side}_rptKadrolar_ctl00_Label1") != "İlk 11" or len(set(players)) != 11:
        raise ValueError(f"Missing or incomplete historical XI: {match}")
    return when, frozenset(players), receipt


def counts(ordered):
    if len(ordered) != 3 or not ordered[0][0] < ordered[1][0] < ordered[2][0]:
        raise ValueError("Three distinct strictly chronological XIs required")
    a, b, c = [r[1] for r in ordered]
    return dict(starters_all_three=len(a & b & c), newest_vs_previous=len(c & b),
                newest_vs_oldest=len(c & a))


def run(root):
    matches = []
    for match, plan in PLANS.items():
        p, when, teams, scores, receipt = fields(root, match)
        if teams != list(plan) or when != KICKOFF or any(scores):
            raise ValueError(f"Changed enrollment identity, kickoff or status: {match}")
        clubs = {}
        for team, history in plan.items():
            prior = [enrolled_prior(root, id_, team) for id_ in history]
            clubs[team] = dict(**counts(prior), prior_matches=[row[2] for row in prior])
        matches.append(dict(**receipt, tff_match_code=p.label("_dtMacBilgisi_lblKod"), clubs=clubs))
    return dict(spec="tr1-friday-prior-lineups-v1", target_kickoff_utc=KICKOFF.isoformat(),
                deadline_utc=CUTOFF.isoformat(), target_xis_captured=False, matches=matches)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.evidence), indent=2, ensure_ascii=False, allow_nan=False))
