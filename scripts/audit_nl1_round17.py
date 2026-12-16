"""Read-only audit of the KNVB matchweek-17 forecast cohort."""

import argparse
import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd

from bbtahmin.football.data import load
from bbtahmin.football.health import assess

AMSTERDAM = ZoneInfo("Europe/Amsterdam")
UTC = ZoneInfo("UTC")
POSTPONED = "NL1_d0540f2fba29557b5fbb59ca"
BLOCKED = {"NL1_25e40d3cf3ce3da835fd58c6", "NL1_6d1ba2e198fc8c204ab636f8"}
# Hand-reviewed joins from the KNVB appointment sheet to exact repository keys.
WEEK = (
    (285, "18T20:00", "telstar 1963", "willem ii tilburg"),
    (52, "19T16:30", "sbv excelsior", "az"),
    (213, "19T18:45", "fortuna sittard", "sparta rotterdam"),
    (73, "19T21:00", "fc utrecht", "sc heerenveen"),
    (134, "20T12:15", "nec", "ado den haag"),
    (82, "20T14:30", "feyenoord rotterdam", "fc twente '65"),
    (174, "20T14:30", "sc cambuur-leeuwarden", "fc groningen"),
    (227, "20T16:45", "go ahead eagles", "afc ajax"),
    (128, "20T20:00", "psv", "pec zwolle"),
)


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def audit(frame, ledger):
    rows = frame.to_dict("records")
    prior = [r for r in rows if r["event_id"] == POSTPONED]
    require(len(prior) == 1, "postponed row missing or duplicated")
    pending = prior[0]
    require((pending["league"], pending["season"], pending["date"], pending["home"], pending["away"])
            == ("NL1", "2026-27", "2026-12-06", "ado den haag", "sbv excelsior"), "wrong prior identity")
    require(pending["status"] == "unverified" and pd.isna(pending["home_goals"])
            and pd.isna(pending["away_goals"]), "prior status changed; review evidence")
    forecasts = {r["fixture"]["event_id"]: r for r in ledger["forecasts"]}
    skipped = {s["event_id"]: s["reason"] for s in ledger["skipped"]}
    require(len(forecasts) == len(ledger["forecasts"]), "duplicate forecasts")
    require(len(skipped) == len(ledger["skipped"]), "duplicate skips")
    checked = datetime.fromisoformat(ledger["checked_at_utc"])
    output = []
    for number, suffix, home, away in WEEK:
        local = datetime.fromisoformat("2026-12-" + suffix).replace(tzinfo=AMSTERDAM)
        utc = local.astimezone(UTC)
        require(checked < utc, "report is not pregame for the full round")
        target = [r for r in rows if (r["league"], r["season"], r["date"], r["home"], r["away"])
                  == ("NL1", "2026-27", local.date().isoformat(), home, away)]
        require(len(target) == 1 and target[0]["status"] == "scheduled", "target mismatch")
        eid = target[0]["event_id"]
        if eid in BLOCKED:
            team = home if home == "sbv excelsior" else away
            reason = f"{team}: 1 unresolved past fixtures"
            require(reason in skipped.get(eid, "") and eid not in forecasts, "skip no longer agrees")
            health = assess(frame, target[0], checked)
            unresolved = sorted({item for t in health["teams"].values()
                                 for item in t["unresolved_past_fixture_ids"]})
            require(unresolved == [POSTPONED], "another past fixture is unresolved")
            tag = "blocked_by_documented_postponement"
        else:
            f = forecasts.get(eid)
            require(f is not None and f["status"] == "pending" and eid not in skipped, "expected pending pick")
            fixture = f["fixture"]
            require((fixture["home"], fixture["away"]) == (home, away), "frozen ordered teams disagree")
            require(datetime.fromisoformat(fixture["verified_start_utc"]) == utc, "kickoff mismatch")
            require(datetime.fromisoformat(f["recorded_at_utc"]) < utc, "not frozen before kickoff")
            tag = "frozen_clock_agrees"
        output.append(dict(knvb_match=number, event_id=eid, kickoff_utc=utc.isoformat(), status=tag))
    require({r["event_id"] for r in output if r["status"].startswith("blocked")} == BLOCKED,
            "coverage cases changed")
    return dict(checked_at=checked.isoformat(), postponed=POSTPONED, round17=output)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path, help="Football data directory with licensed overlays")
    cli.add_argument("ledger", type=Path)
    args = cli.parse_args()
    print(json.dumps(audit(load(args.archive), json.loads(args.ledger.read_bytes())), sort_keys=True))
