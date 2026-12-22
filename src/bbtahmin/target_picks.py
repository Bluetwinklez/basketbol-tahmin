"""Pick list: which game and which market clear a hit-rate rule fixed on earlier seasons.

The rules are data (docs/kanit/target_picks/policy.json). This module only reads frozen
forecasts, so it never changes a probability or a forecast record.
"""
import hashlib
import json
from collections import Counter

from .football.daily import digest as football_digest
from .football.exports import _double_chance
from .prospective import canonical, unsupported_euro_neutral, verify
from .quality import timestamp

SPEC = "target-picks-policy-v1"
MARKETS = {"basketball": ("winner",),
           "football": ("1x2", "double_chance", "over_under_2.5", "both_teams_score")}
# Keeps an away favourite computed as 1 - p_home on the threshold.
TOLERANCE = 1e-9
Z95 = 1.959963984540054


def wilson(rate, n):
    """95% Wilson score interval for a hit rate."""
    denominator = 1 + Z95**2 / n
    center = (rate + Z95**2 / (2 * n)) / denominator
    radius = Z95 * (rate * (1 - rate) / n + Z95**2 / (4 * n**2)) ** .5 / denominator
    return [float(max(0, center - radius)), float(min(1, center + radius))]


def _favourite(chances):
    # max keeps the first entry on ties, the class order used by the scorecard.
    return max(chances.items(), key=lambda pair: pair[1])


def candidates(sport, prediction):
    """The model's favourite pick and its probability in every market of one forecast."""
    if sport == "basketball":
        home = prediction["ev_kazanir"]
        return {"winner": _favourite({"home": home, "away": 1 - home})}
    chances = {name: prediction["probabilities"][name] for name in ("home", "draw", "away")}
    picks = {"1x2": _favourite(chances), "double_chance": _favourite(_double_chance(chances))}
    over = (prediction.get("over") or {}).get("2.5")
    if over is not None:
        picks["over_under_2.5"] = _favourite({"over": over, "under": 1 - over})
    both = prediction.get("both_teams_score")
    if both is not None:
        picks["both_teams_score"] = _favourite({"yes": both, "no": 1 - both})
    return picks


def hit(market, pick, home, away):
    """Did the pick occur, given the final score?"""
    outcome = "home" if home > away else "away" if home < away else "draw"
    if market in ("winner", "1x2"):
        return pick == outcome
    if market == "double_chance":
        return outcome != {"1X": "away", "X2": "home", "12": "draw"}[pick]
    if market == "over_under_2.5":
        return pick == ("over" if home + away > 2.5 else "under")
    if market == "both_teams_score":
        return pick == ("yes" if home > 0 and away > 0 else "no")
    raise ValueError(f"Unknown market {market}")


MARKET_NAMES = {"winner": "Winner", "1x2": "1X2", "double_chance": "Double chance",
                "over_under_2.5": "Over/under 2.5 goals", "both_teams_score": "Both teams to score"}
NOTE = ("Model probabilities and past records only. This is not betting advice and past hit rates "
        "do not guarantee future results.")


def load_policy(path):
    """Read the policy and check that it still belongs to the evidence next to it."""
    policy = json.loads(path.read_text(encoding="utf-8"))
    if policy.get("spec") != SPEC:
        raise ValueError("Unexpected target pick policy schema")
    timestamp(policy["registered_at_utc"])
    for name in ("evidence", "extension"):
        if name not in policy and name == "extension":
            continue
        content = json.loads((path.parent / policy[name]["file"]).read_text(encoding="utf-8"))
        # The parsed content is hashed, so line endings of a checkout do not matter.
        if hashlib.sha256(canonical(content)).hexdigest() != policy[name]["canonical_sha256"]:
            raise ValueError(f"Target pick policy does not match its {name} file")
    return policy


def required(policy, rule):
    """The rule's threshold, never below the policy's minimum for any single pick."""
    return max(rule["threshold"], policy.get("minimum_probability", 0.))


def choose_pick(policy, sport, fixture, prediction):
    """The single best rule this frozen forecast meets, or None."""
    if sport == "basketball" and (not prediction.get("selection_eligible") or unsupported_euro_neutral(fixture)):
        return None
    options = candidates(sport, prediction)
    met = []
    for rule in policy["rules"]:
        if (rule["sport"], rule["league"]) != (sport, fixture["league"]) or rule["market"] not in options:
            continue
        if prediction.get("model", "").split("/")[0] not in rule["models"]:
            continue  # The record belongs to another model.
        pick, probability = options[rule["market"]]
        if probability >= required(policy, rule) - TOLERANCE:
            met.append(dict(rule=rule, market=rule["market"], pick=pick, probability=probability))
    # Rules are compared by their record on the unseen season, never by today's probability.
    return max(met, key=lambda row: (row["rule"]["confirm"]["ci95"][0], row["market"]), default=None)


def _earliest(records, sport):
    """Earliest checksum-verified frozen forecast per game."""
    found = {}
    for record in records:
        if sport == "basketball":
            verify(record)
            items = [(item["fixture"], item["prediction"]) for item in record["forecasts"]]
        else:
            payload = dict(record)
            checksum = payload.pop("payload_sha256")
            if football_digest(payload) != checksum:
                raise ValueError("Invalid frozen football forecast")
            items = [(record["fixture"], record["prediction"])]
        for fixture, prediction in items:
            key = fixture["league"], fixture["event_id"]
            candidate = timestamp(record["recorded_at_utc"]), record["payload_sha256"], fixture, prediction
            if key not in found or candidate[:2] < found[key][:2]:
                found[key] = candidate
    return found


def _confirmed(sport, report):
    """Games the latest saved report still shows as scheduled at the frozen time."""
    if report is None:
        return set()
    if sport == "basketball":
        return {(row["fixture"]["league"], row["fixture"]["event_id"]) for row in report["upcoming"]
                if row.get("source_confirmation_fresh") and not row.get("selection_blocker")}
    return {(row["fixture"]["league"], row["fixture"]["event_id"]) for row in report["forecasts"]
            if row["status"] == "pending" and not row.get("fixture_review")}


def build_list(policy, basketball_records, basketball_report, football_records, football_report, now):
    """Qualifying picks among frozen forecasts whose game has not started, earliest first."""
    now, registered = timestamp(now), timestamp(policy["registered_at_utc"])
    picks, withheld, upcoming = [], [], 0
    for sport, records, report in (("basketball", basketball_records, basketball_report),
                                   ("football", football_records, football_report)):
        confirmed = _confirmed(sport, report)
        for key, (recorded, checksum, fixture, prediction) in _earliest(records, sport).items():
            value = fixture.get("start_utc" if sport == "basketball" else "verified_start_utc")
            if not value:
                continue
            start = timestamp(value)
            if start <= now or recorded > now or recorded >= start:
                continue
            upcoming += 1
            chosen = choose_pick(policy, sport, fixture, prediction)
            if chosen is None or start < registered:
                continue
            rule = chosen["rule"]
            row = dict(sport=sport, league=key[0], event_id=key[1], start_utc=start.isoformat(),
                       start_istanbul=start.tz_convert("Europe/Istanbul").isoformat(),
                       home=fixture.get("home_name") or fixture["home"], away=fixture.get("away_name") or fixture["away"],
                       market=chosen["market"], pick=chosen["pick"], model_probability=chosen["probability"],
                       threshold=required(policy, rule), history=rule.get("history", rule["confirm"]),
                       forecast_recorded_at_utc=recorded.isoformat(), forecast_sha256=checksum)
            (picks if key in confirmed else withheld).append(row)
    for rows in (picks, withheld):
        rows.sort(key=lambda row: (row["start_utc"], row["league"], row["event_id"]))
    return dict(spec="target-picks-v1", generated_at_utc=now.isoformat(), registered_at_utc=registered.isoformat(),
                in_force=now >= registered, minimum_probability=policy.get("minimum_probability"),
                record=policy.get("record"), upcoming_forecasts=upcoming, picks=picks, withheld=withheld, note=NOTE)


def _pick_text(row):
    side = {"home": row["home"], "away": row["away"], "draw": "Draw", "yes": "Yes", "no": "No",
            "over": "Over 2.5", "under": "Under 2.5"}.get(row["pick"], row["pick"])
    return f"{MARKET_NAMES[row['market']]}: {side}"


def _rate(row):
    if not row["n"]:
        return "—"
    return f"{row['hit_rate']:.1%} [{row['ci95'][0]:.1%}, {row['ci95'][1]:.1%}]"


def list_markdown(report):
    def cell(value):
        return str(value).replace("|", "/").replace("\n", " ").replace("\r", " ")
    generated = timestamp(report["generated_at_utc"]).tz_convert("Europe/Istanbul")
    lines = ["# Target picks", "", f"Generated {generated:%d %b %Y %H:%M} (Istanbul). "
             f"{report['upcoming_forecasts']} upcoming frozen forecasts checked, {len(report['picks'])} picks.", ""]
    if not report["in_force"]:
        lines += [f"The policy takes effect at {report['registered_at_utc']}. Earlier games are not listed.", ""]
    if report["record"]:
        past = report["record"]
        lines += [f"Only picks with a model probability of at least {report['minimum_probability']:.0%} are listed. "
                  f"With the same rules, {_rate(past['confirm'])} of {past['confirm']['n']} picks hit in the last "
                  f"completed season and {_rate(past['select'])} of {past['select']['n']} in earlier seasons.", ""]
    if report["picks"]:
        lines += ["| Kickoff (Istanbul) | League | Match | Pick | Model probability | Rule's hit rate, "
                  "last completed season (95% CI) | Games |", "|---|---|---|---|---:|---:|---:|"]
        for row in report["picks"]:
            start = timestamp(row["start_utc"]).tz_convert("Europe/Istanbul")
            lines.append(f"| {start:%a %d %b %H:%M} | {row['league']} | {cell(row['home'])} – {cell(row['away'])} | "
                         f"{cell(_pick_text(row))} | {row['model_probability']:.1%} | {_rate(row['history'])} | "
                         f"{row['history']['n']} |")
        lines += ["", "The hit rate is the average over every pick of that rule. A pick with a lower model "
                  "probability is weaker than that average."]
    else:
        lines.append("No picks. No upcoming forecast meets a published rule.")
    if report["withheld"]:
        lines += ["", f"Withheld: {len(report['withheld'])} qualifying forecasts whose fixture the latest "
                  "schedule check does not confirm."]
        lines += [f"- {row['league']}: {cell(row['home'])} – {cell(row['away'])}" for row in report["withheld"]]
    return "\n".join(lines + ["", report["note"], ""])


def score_list(policy, games):
    """Hit rate of the policy's picks for scored games that started at or after registration.

    games yields (sport, start, fixture, prediction, home score, away score).
    """
    registered = timestamp(policy["registered_at_utc"])
    hits = Counter()
    counts = Counter()
    seen = 0
    for sport, start, fixture, prediction, home, away in games:
        if start < registered:
            continue
        seen += 1
        chosen = choose_pick(policy, sport, fixture, prediction)
        if chosen is None:
            continue
        key = sport, fixture["league"], chosen["market"]
        counts[key] += 1
        hits[key] += hit(chosen["market"], chosen["pick"], home, away)

    def row(n, good):
        return dict(n=n, hits=good, hit_rate=good / n if n else None, ci95=wilson(good / n, n) if n else None)
    rules = [dict(sport=r["sport"], league=r["league"], market=r["market"], threshold=required(policy, r),
                  history=r.get("history", r["confirm"]), **row(counts[key], hits[key]))
             for r in policy["rules"] for key in [(r["sport"], r["league"], r["market"])]]
    return dict(registered_at_utc=registered.isoformat(), scored_games=seen,
                total=row(sum(counts.values()), sum(hits.values())), rules=rules)


def score_markdown(section):
    lines = ["", "## Target picks", "",
             f"Games that started at or after {section['registered_at_utc']}, scored with the rules fixed "
             "before then. Earlier results are never added. " + NOTE, "",
             "| League | Market | Threshold | n | Hit rate (95% CI) | Rule's hit rate, last completed season |",
             "|---|---|---:|---:|---:|---:|",
             f"| Total | All | | {section['total']['n']} | {_rate(section['total'])} | |"]
    for row in section["rules"]:
        lines.append(f"| {row['league']} | {MARKET_NAMES[row['market']]} | {row['threshold']:.0%} | {row['n']} | "
                     f"{_rate(row)} | {_rate(row['history'])} |")
    return lines
