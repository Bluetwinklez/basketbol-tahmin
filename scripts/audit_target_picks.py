"""Read-only audit: what happened to every pick the published list showed.

The scorecard counts scored games only, so a listed pick that is pending or excluded is not
visible there. This rebuilds the listed picks from the git history of target_picks.json and
gives each one a state: counted, pending, excluded or overdue. Scoring is the project's own.

A pick is listed if a committed version published before its kickoff held it in "picks"
(withheld rows do not count). Published means the later of generated_at_utc and the commit
time on the first-parent history of HEAD. Works offline and writes nothing to the repository.

Exit code 0: every check passed. 1: a check failed. 2: the audit could not run.
"""

import argparse
import contextlib
import json
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(CODE), str(CODE / "src")]

import pandas as pd  # noqa: E402

from bbtahmin.daily import KNOWN_OVERDUE, OVERDUE_DAYS, source_facts  # noqa: E402
from bbtahmin.football.data import load as load_football  # noqa: E402
from bbtahmin.live_scorecard import _basketball_games, _football_games, _target_games  # noqa: E402
from bbtahmin.quality import timestamp  # noqa: E402
from bbtahmin.target_picks import (LOOKS, _choose, _core_settled, _earliest, _group_suspensions,  # noqa: E402
                                   _listed, groups, hit, load_policy, read_looks, score_list)
from scripts.live_scorecard import POLICY, load_inputs  # noqa: E402

LIST = "docs/kanit/live_scorecard/target_picks.json"
SCORECARD = "docs/kanit/live_scorecard/scorecard.json"
SHOWN = ("market", "pick", "start_utc", "forecast_sha256", "model_probability", "threshold")


class AuditError(Exception):
    """The audit cannot give an answer; this is not a pass."""


def _git(root, *args, data=None):
    try:
        return subprocess.run(["git", "-C", str(root), *args], input=data, capture_output=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError) as exc:
        detail = getattr(exc, "stderr", b"").decode("utf-8", "replace").strip()
        raise AuditError(f"git {args[0]} failed: {detail or exc}") from exc


def versions(root):
    """(commit, published at, list) of every committed version of the pick list, oldest first."""
    if _git(root, "rev-parse", "--is-shallow-repository").strip() != b"false":
        raise AuditError("This is a shallow clone, so older published lists are missing. "
                         "Run 'git fetch --unshallow' and audit again.")
    log = _git(root, "log", "--first-parent", "--reverse", "--format=%H %ct", "--", LIST).decode().split("\n")
    commits = [line.split() for line in log if line]
    if not commits:
        raise AuditError(f"No committed version of {LIST}")
    stream = _git(root, "cat-file", "--batch", data="".join(f"{sha}:{LIST}\n" for sha, _ in commits).encode())
    found, position = [], 0
    for sha, committed in commits:
        end = stream.index(b"\n", position)
        header, position = stream[position:end].split(), end + 1
        if header[-1] == b"missing":  # The commit removed the file.
            continue
        size = int(header[-1])
        try:
            content = json.loads(stream[position:position + size].decode("utf-8"))
            published = max(timestamp(content["generated_at_utc"]), pd.Timestamp(int(committed), unit="s", tz="UTC"))
            found.append((sha, published, content))
        except (ValueError, KeyError, TypeError) as exc:
            raise AuditError(f"Unreadable pick list at commit {sha}: {exc}") from exc
        position += size + 1
    return found


def listed_picks(history, registered):
    """Listed picks by game, each with its distinct shown variants, and duplicate failures."""
    listed, duplicates = defaultdict(dict), []
    for sha, published, content in history:
        seen = set()
        for row in content["picks"]:
            start = timestamp(row["start_utc"])
            if start < registered or published >= start:
                continue
            key = row["sport"], row["league"], row["event_id"]
            if key in seen:
                duplicates.append(f"{_name(key)} is listed twice in commit {sha[:8]}")
            seen.add(key)
            variant = tuple(row.get(field) for field in SHOWN) + (row.get("registered_at_utc"),)
            listed[key].setdefault(variant, dict(row, first_commit=sha[:8]))
    return {key: list(variants.values()) for key, variants in listed.items()}, duplicates


def _name(key):
    return f"{key[1]} {key[2]}"


def _stored_finals(checks, football_report, frozen):
    """Final score of each game as the ledgers store it, read without the scorecard."""
    finals, basketball = {}, {}
    for check in checks:
        for batch in check["settlements"]:
            for game in batch["games"]:
                if game["status"] == "final":
                    key = batch["forecast_sha256"], game["event_id"]
                    old = basketball.get(key)
                    if old is None or timestamp(game["captured_at"]) < timestamp(old["captured_at"]):
                        basketball[key] = game
    for key, (_, checksum, _, _) in frozen["basketball"].items():
        game = basketball.get((checksum, key[1]))
        if game:
            finals["basketball", *key] = game["actual_home"], game["actual_away"]
    for row in (football_report or {}).get("forecasts", []):
        if row["status"] == "publisher_final":
            fixture = row["fixture"]
            finals["football", fixture["league"], fixture["event_id"]] = (
                row["result"]["actual_home"], row["result"]["actual_away"])
    return finals


def _exclusion(key, records, report, evidence):
    """Why the scorecard's own football reader leaves this game out, or None if it is only pending."""
    rows = [row for row in (report or {}).get("forecasts", [])
            if (row["fixture"]["league"], row["fixture"]["event_id"]) == key[1:]]
    if not rows:
        return None
    own = [record for record in records if (record["fixture"]["league"], record["fixture"]["event_id"]) == key[1:]]
    _, _, availability, conflicts = _football_games(own, dict(report, forecasts=rows), evidence)
    counts = availability[key[1]]
    if counts["final_conflict"]:
        return f"final_conflict: {conflicts[0]['reason']}"
    for reason in ("fixture_review", "no_verified_kickoff"):
        if counts[reason]:
            return reason
    # Alone it scores, yet the full report did not: another row holds the same publisher fixture.
    return "duplicate_provider" if counts["scored"] or counts["duplicate_provider"] else None


def readiness(root, leagues, now):
    """This season's stored finals that could settle a forecast, per listed league."""
    season = pd.Timestamp(year=now.year if now.month >= 7 else now.year - 1, month=7, day=1, tz="UTC")
    rows, frame = [], None
    for sport, league in sorted(leagues):
        note = None
        try:
            if sport == "basketball":
                # settle(): a final after its start, captured after that start, from an HTTPS source.
                with contextlib.chdir(root):
                    results = source_facts(league)[1]
                usable = sum(
                    season <= timestamp(r["start_utc"]) < timestamp(r["captured_at"]) <= now
                    and str(r.get("source_url", "")).startswith("https://")
                    and all(type(r.get(k)) is int and r[k] > 0 for k in ("home_score", "away_score"))
                    and r["home_score"] != r["away_score"] for r in results)
            else:
                # Football settles by date in football/daily.py, not through settle().
                if frame is None:
                    frame = load_football(root / "data/football")
                games = frame[(frame.league == league) & (frame.status == "final")
                              & (frame.date >= f"{season:%Y-%m-%d}") & (frame.date < f"{now:%Y-%m-%d}")]
                usable = int(games.source_url.astype(str).str.startswith("https://").sum())
        except Exception as exc:  # A league whose archive cannot be read has no usable final.
            usable, note = 0, f"{type(exc).__name__}: {exc}"
        rows.append(dict(sport=sport, league=league, usable_finals=usable, note=note))
    return dict(season_from=f"{season:%Y-%m-%d}", leagues=rows,
                without_finals=[row["league"] for row in rows if not row["usable_finals"]])


def _sum_failures(source, section):
    """Bands and rules must add up to the total, in every group."""
    failures = []
    for number, group in enumerate([section, *section.get("groups", [])]):
        for part in ("probability_bands", "rules"):
            for field in ("n", "hits"):
                added = sum(row[field] for row in group[part])
                if added != group["total"][field]:
                    failures.append(f"{source}, group {number}: {part} {field} add up to {added}, "
                                    f"total is {group['total'][field]}")
    return failures


def _page_failures(page, counted):
    """Finished picks on the published page must agree with the scorecard's own counting."""
    failures = []
    for row in page["picks"]:
        key = row["sport"], row["league"], row["event_id"]
        if row["state"] not in ("hit", "miss"):
            continue
        own = counted.get(key)
        if own is None:
            failures.append(f"{_name(key)} is shown as {row['state']} on the page but is not counted")
        elif ((row["state"] == "hit"), row["market"], row["pick"], row["home_score"], row["away_score"]) != (
                bool(own["hit"]), own["market"], own["pick"], *own["score"]):
            failures.append(f"{_name(key)} is shown differently on the page than it is counted")
    return failures


def _core_failures(section, rows, policy, looks, page):
    """The core tier may only be a view of the main list, counted from its own start."""
    core = policy["core"]
    settled, total = _core_settled(core, rows, looks), section["core"]["total"]
    failures = []
    if (len(settled), sum(row["hit"] for row in settled)) != (total["n"], total["hits"]):
        failures.append("Core tier: counted picks do not match its scorecard total")
    for field in ("n", "hits"):
        if sum(row[field] for row in section["core"]["leagues"]) != total[field]:
            failures.append(f"Core tier: league {field} do not add up to its total")
    if any(row["group"] or row["order"][0] < timestamp(core["registered_at_utc"]) for row in settled):
        failures.append("Core tier counts a pick of another group or from before its registration")
    main = [row for row in page["picks"] if "registered_at_utc" not in row]
    for row in page.get("core", {}).get("picks", []):
        if {name: value for name, value in row.items() if name != "marked"} not in main:
            failures.append(f"{row['league']} {row['event_id']} is on the core list but not on the main list")
    return failures


def audit(root, now=None):
    root = Path(root).resolve()
    now = timestamp(now if now is not None else pd.Timestamp.now(tz="UTC"))
    history = versions(root)
    policy = load_policy(root / POLICY)
    looks = read_looks(root / LOOKS, policy)
    records, checks, football_records, football_report, evidence, _ = load_inputs(root)
    basketball = _basketball_games(records, checks)[0]
    football = _football_games(football_records, football_report, evidence)[0]
    games = _target_games(basketball, football)
    section = score_list(policy, games, looks)
    frozen = {"basketball": _earliest(records, "basketball"), "football": _earliest(football_records, "football")}
    finals = _stored_finals(checks, football_report, frozen)
    scored = {(game[0], game[2]["league"], game[2]["event_id"]): game for game in games}
    # order is (start, event id, sport, league).
    by_text = {(sport, league, str(event)): (sport, league, event) for sport, league, event in scored}
    counted = {by_text[row["order"][2], row["order"][3], row["order"][1]]: row
               for row in _listed(policy, games, looks)}
    suspended = _group_suspensions(policy, looks)
    listed, failures = listed_picks(history, timestamp(policy["registered_at_utc"]))
    acknowledged = {}
    if (root / KNOWN_OVERDUE).exists():
        acknowledged = {(r["league"], r["event_id"]): r["reason"]
                        for r in json.loads((root / KNOWN_OVERDUE).read_text(encoding="utf-8"))}

    picks, changed = [], []
    for key, variants in sorted(listed.items(), key=lambda item: (item[1][0]["start_utc"], item[0])):
        sport, league, event = key
        shown = variants[0]
        start = timestamp(shown["start_utc"])
        if len(variants) > 1:
            changed.append(dict(league=league, event_id=event, variants=[
                {field: row.get(field) for field in (*SHOWN, "registered_at_utc", "first_commit")}
                for row in variants]))
        states, reason = [], None
        if key in counted:
            states.append("counted")
        if (league, event) in frozen[sport]:
            excluded = None
            if sport == "football" and key not in scored:
                excluded = _exclusion(key, football_records, football_report, evidence)
            elif key in scored and key not in counted:
                excluded = "no pick under the current policy"
            if excluded:
                states.append("excluded")
                reason = excluded
            elif key not in finals:
                if now - start > pd.Timedelta(days=OVERDUE_DAYS):
                    states.append("overdue")
                    reason = acknowledged.get((league, event))
                else:
                    states.append("pending")
        if len(states) != 1:
            failures.append(f"{_name(key)} has {'no state' if not states else 'states ' + ', '.join(states)}"
                            + ("" if (league, event) in frozen[sport] else " (no frozen forecast in the ledger)"))
        if key in counted:
            row, game = counted[key], scored[key]
            _, chosen = _choose(policy, sport, game[2], game[3], game[1], game[6], suspended)
            for variant in variants:
                if (variant["market"], variant["pick"]) != (chosen["market"], chosen["pick"]):
                    failures.append(f"{_name(key)} was shown as {variant['market']} {variant['pick']} "
                                    f"but counted as {chosen['market']} {chosen['pick']}")
                elif key not in finals:
                    failures.append(f"{_name(key)} is counted without a stored final")
                elif hit(variant["market"], variant["pick"], *finals[key]) != row["hit"]:
                    failures.append(f"{_name(key)}: hit from the stored final differs from the scorecard's")
                number = next((n for n, group in enumerate(groups(policy)) if n and variant.get("registered_at_utc")
                               and timestamp(group["registered_at_utc"]) == timestamp(variant["registered_at_utc"])), 0)
                if number != row["group"]:
                    failures.append(f"{_name(key)} was shown in group {number} but counted in group {row['group']}")
        picks.append(dict(sport=sport, league=league, event_id=event, start_utc=shown["start_utc"],
                          market=shown["market"], pick=shown["pick"], state=", ".join(states) or "missing",
                          reason=reason, group=counted[key]["group"] if key in counted else None,
                          hit=counted[key]["hit"] if key in counted else None))

    never_shown = [dict(sport=key[0], league=key[1], event_id=key[2], group=row["group"],
                        start_utc=row["order"][0].isoformat(), hit=row["hit"])
                   for key, row in counted.items() if key not in listed]
    totals = []
    for number, (group, result) in enumerate(zip(groups(policy), [section, *section.get("groups", [])])):
        rows = [row for row in counted.values() if row["group"] == number]
        if (len(rows), sum(row["hit"] for row in rows)) != (result["total"]["n"], result["total"]["hits"]):
            failures.append(f"Group {number}: counted picks do not match its scorecard total")
        if any(row["order"][0] < timestamp(group["registered_at_utc"]) for row in rows):
            failures.append(f"Group {number} counts a game that started before its registration")
        totals.append(dict(group=number, registered_at_utc=timestamp(group["registered_at_utc"]).isoformat(),
                           n=result["total"]["n"], hits=result["total"]["hits"]))
    failures += _sum_failures("Computed scorecard", section)
    core = None
    if "core" in section:
        failures += _core_failures(section, list(counted.values()), policy, looks, history[-1][2])
        core = dict(registered_at_utc=section["core"]["registered_at_utc"], n=section["core"]["total"]["n"],
                    hits=section["core"]["total"]["hits"], withdrawn=bool(section["core"]["withdrawn"]))

    notes = []
    path = root / SCORECARD
    published = json.loads(path.read_text(encoding="utf-8")).get("target_picks") if path.exists() else None
    if published is None:
        notes.append("No committed scorecard with target picks to compare with.")
    else:
        failures += _sum_failures("Committed scorecard", published)
        old = [(g["total"]["n"], g["total"]["hits"]) for g in (published, *published.get("groups", []))]
        if old != [(t["n"], t["hits"]) for t in totals]:
            notes.append(f"Committed scorecard totals (n, hits) {old} differ from the ledgers now; it may be stale.")
    page = history[-1][2].get("results")
    if page:
        failures += _page_failures(page, counted)
        page_totals = [(t["n"], t["hits"]) for t in page["totals"]]
        if published is not None and page_totals != old:
            notes.append(f"Page totals (n, hits) {page_totals} differ from the committed scorecard {old}; "
                         "one of the two was not written in the last run.")
        elif published is not None:
            notes.append(f"Page totals equal the committed scorecard: {page_totals}.")
    elif "results" in history[-1][2]:
        notes.append("The last published page has no results; that step failed.")
    if not any(t["n"] for t in totals):
        notes.append("No settled listed or counted picks yet, so no hit has been checked.")

    states = Counter(row["state"] for row in picks)
    return dict(spec="target-picks-audit-v1", checked_at_utc=now.isoformat(), head=history[-1][0],
                registered_at_utc=timestamp(policy["registered_at_utc"]).isoformat(), versions=len(history),
                listed=len(picks), states={name: states[name] for name in ("counted", "pending", "excluded", "overdue")},
                picks=picks, changed=changed, totals=totals, core=core, never_shown=never_shown,
                readiness=readiness(root, {(row["sport"], row["league"]) for row in picks}, now),
                notes=notes, failures=failures)


def text(report):
    states = ", ".join(f"{name} {count}" for name, count in report["states"].items())
    lines = [f"Target pick audit at {report['checked_at_utc']}",
             f"{report['versions']} committed versions, latest {report['head'][:8]}. Registration start "
             f"{report['registered_at_utc']}.", f"Listed picks: {report['listed']} ({states})."]
    for row in report["picks"]:
        outcome = "" if row["hit"] is None else " hit" if row["hit"] else " miss"
        reason = f" [{row['reason']}]" if row["reason"] else ""
        lines.append(f"  {row['state']}{outcome}{reason}: {row['start_utc']} {row['league']} {row['event_id']} "
                     f"{row['market']} {row['pick']}")
    lines.append(f"Picks that changed between versions: {len(report['changed'])}.")
    for item in report["changed"]:
        lines.append(f"  {item['league']} {item['event_id']}")
        lines += [f"    from {v['first_commit']}: {v['market']} {v['pick']}, p={v['model_probability']}, "
                  f"start {v['start_utc']}, forecast {str(v['forecast_sha256'])[:8]}" for v in item["variants"]]
    for total in report["totals"]:
        label = "Main total" if not total["group"] else f"Group from {total['registered_at_utc']} (apart)"
        lines.append(f"{label}: n={total['n']}, hits={total['hits']}.")
    if report["core"]:
        lines.append(f"Core tier from {report['core']['registered_at_utc']} (also in the main total): "
                     f"n={report['core']['n']}, hits={report['core']['hits']}"
                     + (", withdrawn." if report["core"]["withdrawn"] else "."))
    lines.append(f"Counted but never shown: {len(report['never_shown'])}.")
    lines += [f"  {row['start_utc']} {row['league']} {row['event_id']}" for row in report["never_shown"]]
    ready = report["readiness"]
    lines.append(f"Readiness (usable stored finals since {ready['season_from']}):")
    lines += [f"  {row['league']}: {row['usable_finals']}" + (f" ({row['note']})" if row["note"] else "")
              for row in ready["leagues"]]
    lines.append("Listed leagues with none: " + (", ".join(ready["without_finals"]) or "none") + ".")
    lines += report["notes"]
    lines.append(f"FAILED: {len(report['failures'])} checks." if report["failures"] else "All checks passed.")
    lines += [f"  {failure}" for failure in report["failures"]]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--root", type=Path, default=CODE, help="repository to audit")
    parser.add_argument("--json", type=Path, help="also write the report here, outside the repository")
    parser.add_argument("--now", help="clock for the overdue state, ISO 8601 with a timezone")
    options = parser.parse_args(argv)
    with contextlib.suppress(AttributeError, OSError):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        if options.json and options.json.resolve().is_relative_to(options.root.resolve()):
            raise AuditError("--json must point outside the audited repository")
        report = audit(options.root, options.now)
    except (AuditError, OSError, ValueError, KeyError) as exc:
        print(f"Audit could not run: {exc}", file=sys.stderr)
        return 2
    if options.json:
        options.json.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                                encoding="utf-8")
    print(text(report))
    return 1 if report["failures"] else 0


if __name__ == "__main__":
    sys.exit(main())
