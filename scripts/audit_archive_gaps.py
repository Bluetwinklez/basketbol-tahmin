"""Report past football games with no final score after the licensed overlay; read only, offline."""
import argparse
import json
from pathlib import Path

import pandas as pd

from bbtahmin.football.data import load, write_json
from bbtahmin.football.health import held_fixture_reviews

SPEC = "archive-gaps-audit-v1"
GRACE_DAYS = 7
POSTPONED_OR_CANCELLED = ("postponed", "cancelled", "canceled")


def pick_leagues(policy):
    """Football leagues named in the published pick-list policy."""
    return sorted({r["league"] for r in policy["rules"] if r["sport"] == "football"})


def gap_rows(frame, as_of, picks, held=()):
    """Per league and season: past games (more than 7 days before as_of) without a final score."""
    cutoff = (pd.Timestamp(as_of) - pd.Timedelta(days=GRACE_DAYS)).strftime("%Y-%m-%d")
    past = frame.loc[frame.date < cutoff]
    rows = []
    for (league, season), group in past.groupby(["league", "season"]):
        unscored = group.loc[group.status != "final"]
        apart = unscored.event_id.isin(held) | unscored.status.isin(POSTPONED_OR_CANCELLED)
        missing = unscored.loc[~apart]
        rows.append(dict(league=league, season=season, pick_list=league in picks,
                         past_games=len(group), final=int((group.status == "final").sum()),
                         missing=len(missing),
                         first_missing=missing.date.min() if len(missing) else None,
                         last_missing=missing.date.max() if len(missing) else None,
                         postponed_or_cancelled=int(apart.sum())))
    rows.sort(key=lambda r: (not r["pick_list"], r["league"], r["season"]))
    return rows


def run(root, as_of, policy_path):
    root = Path(root)
    frame = load(root)
    reviews = json.loads((root / "fixture_reviews.json").read_text(encoding="utf8"))["reviews"] \
        if (root / "fixture_reviews.json").exists() else {}
    held = set(held_fixture_reviews(reviews))
    picks = pick_leagues(json.loads(Path(policy_path).read_text(encoding="utf8")))
    rows = gap_rows(frame, as_of, picks, held)
    totals = {k: sum(r[k] for r in rows) for k in ("past_games", "final", "missing", "postponed_or_cancelled")}
    return dict(spec=SPEC, as_of=as_of, cutoff_before=(pd.Timestamp(as_of) - pd.Timedelta(days=GRACE_DAYS)).strftime("%Y-%m-%d"),
                pick_list_leagues=picks, rows=rows, totals=totals,
                note="Read only. Scores after the licensed overlay. Postponed, interrupted or cancelled games "
                     "are counted apart from missing ones. No label, forecast or scorecard changes.")


def markdown(report):
    lines = [f"# Archive gaps as of {report['as_of']}", "",
             f"Games dated before {report['cutoff_before']} (more than {GRACE_DAYS} days past) with no final score "
             "after the licensed overlay. Pick-list leagues are marked and listed first. Seasons without a gap are only in the JSON. "
             "A season that was abandoned, such as FR1 and NL1 2019-20, also shows as missing.", "",
             "| Pick list | League | Season | Past games | Final | Missing | First missing | Last missing | Postponed or cancelled |",
             "|---|---|---|---:|---:|---:|---|---|---:|"]
    for r in report["rows"]:
        if not r["missing"] and not r["postponed_or_cancelled"]:
            continue
        lines.append(f"| {'yes' if r['pick_list'] else ''} | {r['league']} | {r['season']} | {r['past_games']} | "
                     f"{r['final']} | {r['missing']} | {r['first_missing'] or ''} | {r['last_missing'] or ''} | "
                     f"{r['postponed_or_cancelled']} |")
    t = report["totals"]
    lines += ["", f"Totals: {t['past_games']} past games, {t['final']} final, {t['missing']} missing, "
              f"{t['postponed_or_cancelled']} postponed or cancelled.", "", report["note"], ""]
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--as-of", required=True, help="Date YYYY-MM-DD; the only clock used.")
    parser.add_argument("--root", type=Path, default=Path("data/football"))
    parser.add_argument("--policy", type=Path, default=Path("docs/kanit/target_picks/policy.json"))
    parser.add_argument("--json", type=Path, help="Write the JSON report here.")
    parser.add_argument("--markdown", type=Path, help="Write the Markdown report here.")
    args = parser.parse_args()
    report = run(args.root, args.as_of, args.policy)
    if args.json:
        write_json(args.json, report)
    if args.markdown:
        args.markdown.parent.mkdir(parents=True, exist_ok=True)
        args.markdown.write_text(markdown(report), encoding="utf8")
    print(markdown(report))
