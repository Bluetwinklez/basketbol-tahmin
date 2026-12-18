"""Audit fixed-cohort coverage of verified starting lineups; never write forecasts."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

LEAD = timedelta(minutes=30)
HOSTS = {
    "EN1": {"www.premierleague.com", "www.liverpoolfc.com"},
    "TR1": {"www.tff.org"},
}
ID = re.compile(r"[A-Za-z0-9_-]{1,40}")
SHA256 = re.compile(r"[a-f0-9]{64}")


def utc(text):
    if not isinstance(text, str) or "T" not in text:
        raise ValueError("An exact UTC observation is required")
    result = datetime.fromisoformat(text)
    if result.utcoffset() != timedelta(0):
        raise ValueError("Timezone must be explicitly UTC")
    return result


def match_key(row):
    league, fixture = row["league"], row["fixture_id"]
    if league not in HOSTS or not isinstance(fixture, str) or not ID.fullmatch(fixture):
        raise ValueError("Unknown lineup league or invalid fixture identity")
    return league, fixture


def fixture_info(row):
    league, _ = match_key(row)
    tip, enrolment = utc(row["kickoff_utc"]), utc(row["enrolled_at_utc"])
    if enrolment >= tip-LEAD:
        raise ValueError("Declare target before the common pregame cutoff")
    home, away = row["home"], row["away"]
    if not isinstance(home, str) or not isinstance(away, str) or not home.strip() or not away.strip() or home == away:
        raise ValueError("Distinct fixture team names required")
    url = urlsplit(row["source_url"])
    if (url.scheme != "https" or url.netloc not in HOSTS[league]
            or not url.path or url.fragment):
        raise ValueError("Use the preregistered official fixture page")
    return enrolment, tip-LEAD


def observation_status(fixture, observation, snapshots, clock):
    start, deadline = fixture_info(fixture)
    if any(observation.get(k) != fixture[k] for k in ("home", "away", "source_url")):
        return "wrong_team_order_or_source"
    try:
        capture, observed_tip = utc(observation["capture_utc"]), utc(observation["kickoff_utc"])
    except (KeyError, TypeError, ValueError):
        return "invalid_clock"
    if observed_tip != utc(fixture["kickoff_utc"]):
        return "kickoff_conflict"
    if capture > clock or capture < start:
        return "outside_observation_window"
    if capture > deadline:
        return "late"
    if observation.get("state") != "confirmed_pregame":
        return "not_confirmed"
    home, away = observation.get("home_starters"), observation.get("away_starters")
    if any(not isinstance(x, list) or len(x)!=11
           or any(not isinstance(y,str) or not ID.fullmatch(y) for y in x)
           or len(set(x))!=11 for x in (home, away)) or set(home)&set(away):
        return "incomplete_or_duplicate_starters"
    digest = observation.get("snapshot_sha256")
    if not isinstance(digest, str) or not SHA256.fullmatch(digest):
        return "invalid_snapshot_sha256"
    # The caller supplies independently retrieved evidence. A digest binds the
    # file bytes, not the authenticity of a self-reported capture time.
    path = snapshots / (digest+".evidence")
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 5_000_000 or (
            hashlib.sha256(path.read_bytes()).hexdigest() != digest):
        return "snapshot_missing_or_changed"
    return "eligible"


def audit(fixtures, observations, snapshots, clock):
    planned = {}
    for fixture in fixtures:
        k = match_key(fixture)
        if k in planned:
            raise ValueError("Duplicate preregistered fixture")
        fixture_info(fixture)
        planned[k] = fixture
    if not planned:
        raise ValueError("A nonempty locked cohort is required")
    grouped = defaultdict(list)
    for row in observations:
        k = match_key(row)
        if k not in planned:
            raise ValueError("Observation not in the locked cohort")
        grouped[k].append(row)
    rows = []
    for (league, fixture_id), fixture in sorted(planned.items()):
        _, cutoff = fixture_info(fixture)
        statuses = Counter()
        eligible = []
        for item in grouped[league, fixture_id]:
            status = observation_status(fixture, item, snapshots, clock)
            statuses[status] += 1
            if status == "eligible":
                eligible.append(item)
        eligible.sort(key=lambda item: (utc(item["capture_utc"]), item["snapshot_sha256"]))
        selected = eligible[0] if eligible else None
        # Conflicting lists stamped at exactly the first time cannot be ordered.
        if selected and any(utc(item["capture_utc"]) == utc(selected["capture_utc"])
                            and lineup(item) != lineup(selected) for item in eligible):
            statuses["ambiguous_first_capture"] += 1
            selected = None
        rows.append(dict(league=league, fixture_id=fixture_id, cutoff_utc=cutoff.isoformat(),
                         status=("available" if selected else "pending" if clock < cutoff else "missing"),
                         snapshot_sha256=selected["snapshot_sha256"] if selected else None,
                         capture_utc=selected["capture_utc"] if selected else None,
                         changed_later=bool(selected and any(lineup(item) != lineup(selected) for item in eligible)),
                         observation_statuses=dict(sorted(statuses.items()))))
    result = {}
    for league in sorted({r["league"] for r in rows}):
        part = [r for r in rows if r["league"] == league]
        counts = Counter(r["status"] for r in part)
        result[league] = dict(fixtures=len(part), available=counts["available"], missing=counts["missing"],
                              pending=counts["pending"])
    return dict(evidence_kind="preregistered_source_availability", cutoff_minutes=30, by_league=result, rows=rows,
                note="Availability only. Keep non-available fixtures; any future comparison uses baseline fallback.")


def lineup(item):
    return tuple(frozenset(item[f"{side}_starters"]) for side in ("home", "away"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("fixtures", "observations", "snapshots", "output"):
        parser.add_argument(f"--{arg}", type=Path, required=True)
    parser.add_argument("--as-of", required=True)
    args = parser.parse_args()
    if utc(args.as_of) > datetime.now(timezone.utc):
        parser.error("The audit clock cannot be in the future")
    def read(path):
        return json.loads(path.read_text(encoding="utf8"))
    result = audit(read(args.fixtures), read(args.observations), args.snapshots, utc(args.as_of))
    with args.output.open("x", encoding="utf8") as stream:
        json.dump(result, stream, indent=2, ensure_ascii=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
