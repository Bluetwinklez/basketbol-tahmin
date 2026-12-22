"""Record a second NBA forecast within 24 hours of the start and compare it once with the first one.

Registration: docs/nba-day-before.md. No published forecast, pick or default changes.
Paths are relative to the repository root, as in the daily run.
"""
import argparse
import json
import os
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd
from threadpoolctl import threadpool_limits

from bbtahmin import tahmin
from bbtahmin.daily import nba_history_warnings, record_path, source_facts, stored_nba_results
from bbtahmin.football.data import write_json
from bbtahmin.prospective import freeze, prediction_fingerprint, settle, verify
from bbtahmin.quality import timestamp
from bbtahmin.shadow import checked, save_new
from scripts.evaluate_basketball_lead_time import compare, decide

REPO = Path(__file__).resolve().parents[1]
LEDGER = Path("data/basketball_ledger")
ROOT = Path("data/nba_day_before")
SPEC = "nba-day-before-v1"
# Registered before the first record. A change needs a new output directory and a new registration.
START, END = "2026-12-24T00:00:00+00:00", "2027-07-01T00:00:00+00:00"
PRIMARY_PAIRS = 650
DAY = pd.Timedelta(hours=24)
MARGIN = pd.Timedelta(minutes=5)
SAME = ("event_id", "league", "home", "away")


class Refused(ValueError):
    """The registered rules do not allow a record now."""


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def first_forecasts():
    """Earliest checksum-verified (record, item) of each NBA game in the daily ledger."""
    first = {}
    for path in sorted((LEDGER / "forecasts").glob("*.json")):
        record = verify(read(path))
        for item in record["forecasts"]:
            fixture = item["fixture"]
            old = first.get(fixture["event_id"])
            if fixture["league"] == "NBA" and (
                    old is None or timestamp(record["recorded_at_utc"]) < timestamp(old[0]["recorded_at_utc"])):
                first[fixture["event_id"]] = record, item
    return first


def refresh_problems(results, clock):
    """Why the daily run that just finished cannot support a new forecast."""
    paths = sorted(LEDGER.glob("check_*.json"))
    if not paths:
        return ["No daily check"]
    check = read(paths[-1])
    if not clock - DAY <= timestamp(check["checked_at_utc"]) <= clock:
        return ["The latest daily check is not from the last 24 hours"]
    source = check["sources"].get("NBA", {})
    if source.get("status") != "refreshed":
        return ["The NBA refresh failed or did not run"]
    return nba_history_warnings(results, source)


def pair_problem(first, fixture, recorded):
    """The registered conditions on the first forecast."""
    if first is None:
        return "No first forecast"
    record, item = first
    old = item["fixture"]
    if any(old[key] != fixture[key] for key in SAME) or timestamp(old["start_utc"]) != timestamp(fixture["start_utc"]):
        return "Teams or start time differ from the first forecast"
    if not recorded - timestamp(record["recorded_at_utc"]) > DAY:
        return "First forecast is not more than 24 hours older"
    if item["prediction"].get("selection_eligible") is not True:
        return "First forecast did not pass the data gate"
    return None


def first_link(first):
    record, item = first
    return dict(payload_sha256=record["payload_sha256"], recorded_at_utc=record["recorded_at_utc"],
                ev_kazanir=item["prediction"]["ev_kazanir"])


def record_game(path, fixture, first, problems, code, clock):
    """Write the later forecast of one game, or raise Refused. clock is called again before the write."""
    start = timestamp(fixture["start_utc"])
    if fixture.get("neutral_site") is True:
        raise Refused("Neutral NBA venue; the model assumes home advantage")
    if fixture["status"] != "scheduled":
        raise Refused("Fixture is not confirmed scheduled")
    if not clock() - DAY <= timestamp(fixture["captured_at"]) <= clock():
        raise Refused("Fixture capture is stale or in the future")
    reason = pair_problem(first, fixture, clock())
    if reason or problems:
        raise Refused(reason or "; ".join(problems))
    with threadpool_limits(limits=1):
        prediction = tahmin.tahmin_et("NBA", [(fixture["home"], fixture["away"])], fixture["start_utc"])[0]
    if prediction.get("selection_eligible") is not True:
        issues = prediction.get("data_quality", {}).get("blocking_issues", [])
        raise Refused("; ".join(["Later forecast did not pass the data gate", *issues]))
    if prediction["model"] != first[1]["prediction"]["model"]:
        raise Refused("The production model changed after the first forecast")
    with TemporaryDirectory() as folder:
        record = freeze([prediction], [fixture], Path(folder) / "record.json", now=clock())
    # The model and the input hashes take seconds, so the start is checked again here.
    if clock() >= start - MARGIN:
        raise Refused("Too close to the start")
    save_new(path, dict(spec=SPEC, event_id=fixture["event_id"], prediction_code_sha256=code,
                        first=first_link(first), later=record))


def saved_records(output, first, start, end):
    """Reread every record and check it against its first forecast and the registered rules."""
    records = {}
    for path in sorted((output / "forecasts").glob("*.json")):
        saved = checked(read(path))
        later = verify(saved["later"])
        item, = later["forecasts"]
        fixture, recorded = item["fixture"], timestamp(later["recorded_at_utc"])
        old, tip = first.get(fixture["event_id"]), timestamp(fixture["start_utc"])
        if (saved["spec"] != SPEC or saved["event_id"] != fixture["event_id"]
                or path.name != record_path(output, fixture).name or pair_problem(old, fixture, recorded)
                or saved["first"] != first_link(old)
                or not start <= tip < end or not tip - DAY <= recorded < tip
                or item["prediction"]["selection_eligible"] is not True
                or item["prediction"]["model"] != old[1]["prediction"]["model"]):
            raise ValueError(f"Saved record breaks the registered rules: {path.name}")
        records[fixture["event_id"]] = saved
    return records


def settled_pairs(records, first, results, clock):
    """Pairs whose two forecasts both settle on the same stored final, by start and event ID."""
    rows, problems = [], []
    for event, saved in records.items():
        final = results.get(event)
        if final is None:
            continue
        try:
            # The production settlement checks teams, times and provenance for each forecast.
            game, _ = (next(g for g in settle(record, [final], now=clock)["games"] if g["event_id"] == event)
                       for record in (first[event][0], saved["later"]))
        except ValueError as exc:
            problems.append(dict(event_id=event, reason=str(exc)))
            continue
        item, = saved["later"]["forecasts"]
        start = timestamp(item["fixture"]["start_utc"])
        rows.append(dict(
            event_id=event, start_utc=start.isoformat(), day=start.tz_convert("America/New_York").strftime("%Y-%m-%d"),
            y=int(game["actual_home"] > game["actual_away"]), home_score=game["actual_home"],
            away_score=game["actual_away"], record_sha256=saved["sha256"],
            first=saved["first"]["ev_kazanir"], later=item["prediction"]["ev_kazanir"]))
    return sorted(rows, key=lambda row: (timestamp(row["start_utc"]), row["event_id"])), problems


def primary_read(path, rows, clock):
    """The one registered read: the first 650 settled pairs, written once and never recomputed."""
    if path.exists():
        return checked(read(path))
    if len(rows) < PRIMARY_PAIRS:
        return None
    chosen = rows[:PRIMARY_PAIRS]
    # The study's code names the arms fresh and stale.
    result = compare(pd.DataFrame(chosen).rename(columns=dict(later="fresh", first="stale")))
    decision = decide(result)
    result["arms"] = dict(first=result["arms"]["stale"], later=result["arms"]["fresh"])
    result["later_minus_first"] = result.pop("fresh_minus_stale")
    return save_new(path, dict(spec="nba-day-before-primary-read-v1", read_at_utc=clock.isoformat(), start_utc=START,
                               result=result, decision=decision, games=chosen))


def markdown(report):
    lines = ["# NBA day-before forecasts", "",
             f"Checked {report['checked_at_utc'][:16].replace('T', ' ')} UTC. Games from {report['start_utc'][:10]}.", "",
             f"- Recorded: {report['records']} ({report['new_records']} new). Settled pairs: {report['settled_pairs']} "
             f"of the {PRIMARY_PAIRS} needed.",
             f"- Started without a day-before record: {report['started_without_record']}."]
    primary = report["primary_read"]
    if primary:
        result, change = primary["result"], primary["result"]["later_minus_first"]
        n, first, later = result["games"], result["arms"]["first"], result["arms"]["later"]

        def ci(name, scale, digits):
            low, high = change[name]["ci95"]
            return f"{scale * change[name]['delta']:+.{digits}f} [{scale * low:+.{digits}f}, {scale * high:+.{digits}f}]"

        def picks(arm):
            row = arm["picks_at_least_75"]
            return f"{row['hits']} of {row['n']} ({row['hit_rate']:.1%})" if row["n"] else "none"
        lines += ["", f"## The one read ({primary['read_at_utc'][:10]}): "
                  f"{'passed' if primary['decision']['passed'] else 'not passed'}", "",
                  f"{n} games on {result['dates']} dates. Intervals resample match dates.", "",
                  "| | First | Later | Later minus first (95% interval) |", "|---|---:|---:|---:|",
                  f"| Log loss | {first['log_loss']:.5f} | {later['log_loss']:.5f} | {ci('log_loss', 1, 5)} |",
                  f"| Correct picks | {first['correct']} ({first['correct'] / n:.1%}) | {later['correct']} "
                  f"({later['correct'] / n:.1%}) | {ci('correct', 100, 2)} pp |",
                  f"| Brier | {first['brier']:.5f} | {later['brier']:.5f} | {ci('brier', 1, 5)} |",
                  f"| Picks of at least 75% | {picks(first)} | {picks(later)} | not paired |"]
    else:
        lines.append(f"- Counts only until the one read at {PRIMARY_PAIRS} settled pairs.")
    for title, rows in (("Refused in this run", report["refused"]), ("Not settled", report["settlement_problems"])):
        if rows:
            lines += ["", f"## {title}", ""]
            lines += [f"- {row['event_id']}{' ' + row['game'] if row.get('game') else ''}: "
                      f"{str(row['reason']).replace(chr(10), ' ')}" for row in rows]
    return "\n".join(lines + ["", "Research only. Published forecasts and picks do not use these records.", ""])


def run(output=ROOT, *, now=None, start=START, end=END):
    """now, start and end are for tests and dry runs. The command line always uses the real clock."""
    output, start, end = Path(output), timestamp(start), timestamp(end)

    def clock():
        return timestamp(now() if callable(now) else now or pd.Timestamp.now(tz="UTC"))
    first = first_forecasts()
    records = saved_records(output, first, start, end)  # A damaged record stops the run before anything is written.
    fixtures, results = source_facts("NBA")
    started, refused, new = clock(), [], []
    reading_done = (output / "primary_read.json").exists()
    due = [f for f in fixtures if started < timestamp(f["start_utc"]) <= started + DAY
           and start <= timestamp(f["start_utc"]) < end and f["event_id"] not in records and not reading_done]
    repeated = {event for event, n in Counter(f["event_id"] for f in due).items() if n > 1}
    problems = refresh_problems(results, started) if due else []
    code = prediction_fingerprint(REPO)
    for fixture in sorted(due, key=lambda f: (f["start_utc"], f["event_id"])):
        event = fixture["event_id"]
        try:
            if event in repeated:
                raise Refused("Duplicate fixture in schedule")
            record_game(record_path(output, fixture), fixture, first.get(event), problems, code, clock)
            new.append(event)
        except Exception as exc:  # One bad game must not lose the others.
            reason = str(exc) if isinstance(exc, Refused) else f"{type(exc).__name__}: {exc}"
            refused.append(dict(event_id=event, game=f"{fixture['away']} at {fixture['home']}",
                                start_utc=fixture["start_utc"], reason=reason))
    records = saved_records(output, first, start, end)
    rows, unsettled = [], []
    try:
        finals = {row["event_id"]: row for row in [*results, *stored_nba_results()]}
        rows, unsettled = settled_pairs(records, first, finals, clock())
    except Exception as exc:  # New records must survive a problem in the results. The read then waits.
        unsettled = [dict(event_id="all", reason=f"{type(exc).__name__}: {exc}")]
    missed = [event for event, (_, item) in first.items() if event not in records
              and start <= timestamp(item["fixture"]["start_utc"]) < min(end, clock())]
    report = dict(
        spec="nba-day-before-report-v1", checked_at_utc=clock().isoformat(), start_utc=start.isoformat(),
        end_utc=end.isoformat(), primary_pairs=PRIMARY_PAIRS, records=len(records), new_records=len(new),
        new_event_ids=new, settled_pairs=len(rows), started_without_record=len(missed), refused=refused,
        settlement_problems=unsettled, primary_read=primary_read(output / "primary_read.json", rows, clock()),
        production_default_changed=False)
    output.mkdir(parents=True, exist_ok=True)
    write_json(output / "latest.json", report)
    (output / "latest.md").write_text(markdown(report), encoding="utf-8", newline="\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT)
    report = run(parser.parse_args().output)
    summary = ("### NBA day-before forecasts\n\n"
               f"New records: {report['new_records']}. All: {report['records']}. Refused: {len(report['refused'])}. "
               f"Settled pairs: {report['settled_pairs']} of {PRIMARY_PAIRS}. "
               f"Settlement problems: {len(report['settlement_problems'])}. "
               f"Primary read: {'done' if report['primary_read'] else 'not yet'}.\n")
    summary += "".join(f"\n- {row['game']}: {row['reason']}" for row in report["refused"]) + "\n"
    print(summary, end="")
    if path := os.getenv("GITHUB_STEP_SUMMARY"):
        with Path(path).open("a", encoding="utf-8") as stream:
            stream.write(summary)


if __name__ == "__main__":
    main()
