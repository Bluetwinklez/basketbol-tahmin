"""Pick list: which game and which market clear a hit-rate rule fixed on earlier seasons.

The rules are data (docs/kanit/target_picks/policy.json). This module only reads frozen
forecasts, so it never changes a probability or a forecast record.
"""
import hashlib
import json
from collections import Counter, defaultdict

from .football.daily import digest as football_digest
from .football.exports import _double_chance
from .japan_names import english_name
from .prospective import canonical, unsupported_euro_neutral, verify
from .quality import timestamp

SPEC = "target-picks-policy-v1"
MARKETS = {"basketball": ("winner",),
           "football": ("1x2", "double_chance", "over_under_2.5", "both_teams_score")}
# Keeps an away favourite computed as 1 - p_home on the threshold.
TOLERANCE = 1e-9
Z95 = 1.959963984540054
LOOK_SPEC = "target-picks-look-v1"
# One write-once file per stop-rule look.
LOOKS = "data/target_pick_looks"
# Descriptive only; fixed before the first listed pick settled.
PROBABILITY_BANDS = (
    ("75%–80%", .75, .80),
    ("80%–90%", .80, .90),
    ("90%–100%", .90, 1.0),
)
# The second list (docs/second-list.md) has this one band; its group carries a maximum_probability.
SECOND_BAND = "70%–75%"
# The core tier is a view of the first group's picks, with its own start, count and looks.
CORE_LOOK_SPEC = "target-picks-core-look-v1"


def _band(probability):
    """Fixed descriptive probability band name, or None outside 75% to 100%."""
    if not .75 - TOLERANCE <= probability <= 1.0 + TOLERANCE:
        return None
    for label, _, upper in PROBABILITY_BANDS[:-1]:
        if probability < upper - TOLERANCE:
            return label
    return PROBABILITY_BANDS[-1][0]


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


def groups(policy):
    """Registration groups in priority order; each has its own start, rules and stop rule.

    The policy itself is the first group. Later ones are in its "groups" list.
    """
    return [policy, *policy.get("groups", [])]


def _check_stop_rule(stop):
    if (not isinstance(stop, dict) or set(stop) != {"look_every", "min_picks", "upper_bound_below"}
            or any(type(stop[key]) is not int or stop[key] < 1 for key in ("look_every", "min_picks"))
            or type(stop["upper_bound_below"]) is not float or not 0 < stop["upper_bound_below"] < 1):
        raise ValueError("Invalid target pick stop rule")


def _hashed(folder, source, name):
    content = json.loads((folder / source["file"]).read_text(encoding="utf-8"))
    # The parsed content is hashed, so line endings of a checkout do not matter.
    if hashlib.sha256(canonical(content)).hexdigest() != source["canonical_sha256"]:
        raise ValueError(f"Target pick policy does not match its {name} file")
    return content


def _check_group(folder, group):
    """A later group must carry a stop rule and only rules that passed in its own evidence."""
    if set(group) - {"maximum_probability"} != {"registered_at_utc", "minimum_probability", "stop_rule", "evidence",
                                                "rules"}:
        raise ValueError("Unexpected target pick group schema")
    _check_stop_rule(group["stop_rule"])
    evidence = _hashed(folder, group["evidence"], "group evidence")
    if group.get("maximum_probability") != evidence.get("maximum_probability"):
        raise ValueError("Target pick group maximum does not match its evidence")
    passed = {(pair["sport"], pair["league"], pair["market"]): pair for pair in evidence["pairs"] if pair["passed"]}
    for rule in group["rules"]:
        pair = passed.get((rule["sport"], rule["league"], rule["market"]))
        if (pair is None or not group["minimum_probability"] == rule["threshold"] == evidence["minimum_probability"]
                or rule["select"] != pair["select"] or rule["history"] != rule["confirm"]
                or {key: value for key, value in rule["confirm"].items() if key != "season"} != pair["confirm"]):
            raise ValueError("Target pick group rule does not match its evidence")


def _check_core(folder, policy):
    """The core tier must repeat its evidence, which must belong to the main list's present rules."""
    core = policy["core"]
    if set(core) != {"registered_at_utc", "minimum_probability", "marked_probability", "stop_rule", "evidence",
                     "record"}:
        raise ValueError("Unexpected core tier schema")
    stop = core["stop_rule"]
    if (not isinstance(stop, dict) or set(stop) != {"look_every", "upper_bound_below"}
            or type(stop["look_every"]) is not int or stop["look_every"] < 1
            or type(stop["upper_bound_below"]) is not float or not 0 < stop["upper_bound_below"] < 1):
        raise ValueError("Invalid core tier stop rule")
    if timestamp(core["registered_at_utc"]) <= timestamp(policy["registered_at_utc"]):
        raise ValueError("The core tier must be registered after the main list")
    evidence = _hashed(folder, core["evidence"], "core tier evidence")
    rules = [dict(sport=rule["sport"], league=rule["league"], market=rule["market"], threshold=rule["threshold"],
                  rank=rule["confirm"]["ci95"][0]) for rule in policy["rules"]]
    if evidence["rules"] != rules or evidence["main_minimum_probability"] != policy.get("minimum_probability"):
        raise ValueError("The core tier evidence was measured with other main list rules")
    for name, field in (("core", "minimum_probability"), ("marked", "marked_probability")):
        measured = {period: evidence["periods"][period]["floors"][f"{evidence[field]:.2f}"]["all"]
                    for period in ("confirm", "select")}
        if core[field] != evidence[field] or core["record"].get(name) != measured:
            raise ValueError("The core tier does not match its evidence")


def load_policy(path):
    """Read the policy and check that every group still belongs to its evidence."""
    policy = json.loads(path.read_text(encoding="utf-8"))
    if policy.get("spec") != SPEC:
        raise ValueError("Unexpected target pick policy schema")
    timestamp(policy["registered_at_utc"])
    if "stop_rule" in policy:
        _check_stop_rule(policy["stop_rule"])
    for name in ("evidence", "extension", "japan"):
        if name in policy or name == "evidence":
            _hashed(path.parent, policy[name], name)
    for group in policy.get("groups", []):
        _check_group(path.parent, group)
    if "core" in policy:
        _check_core(path.parent, policy)
    # Priority follows registration, and look files are named by it, so no two may share a start.
    starts = [_look_prefix(group) for group in groups(policy)]
    if any(later <= earlier for earlier, later in zip(starts, starts[1:])):
        raise ValueError("Target pick groups must have increasing registration times")
    return policy


def required(policy, rule):
    """The rule's threshold, never below the policy's minimum for any single pick."""
    return max(rule["threshold"], policy.get("minimum_probability", 0.))


def suspensions(looks):
    """Suspended rules by (sport, league, market), from the recorded looks."""
    return {(row["sport"], row["league"], row["market"]):
            dict(row, look=look["settled_picks"], effective_at_utc=look["recorded_at_utc"])
            for look in looks for row in look["suspended"]}


def choose_pick(policy, sport, fixture, prediction, recorded=None, suspended=None):
    """The single best rule of one registration group this frozen forecast meets, or None.

    Given a whole policy, only its first group is used.

    suspended maps a rule to its suspension; it blocks forecasts recorded from then on.
    """
    if sport == "basketball" and (not prediction.get("selection_eligible") or unsupported_euro_neutral(fixture)):
        return None
    options = candidates(sport, prediction)
    met = []
    for rule in policy["rules"]:
        if (rule["sport"], rule["league"]) != (sport, fixture["league"]) or rule["market"] not in options:
            continue
        stopped = (suspended or {}).get((sport, fixture["league"], rule["market"]))
        if stopped and timestamp(recorded) >= timestamp(stopped["effective_at_utc"]):
            continue
        if prediction.get("model", "").split("/")[0] not in rule["models"]:
            continue  # The record belongs to another model.
        pick, probability = options[rule["market"]]
        if required(policy, rule) - TOLERANCE <= probability < policy.get("maximum_probability", 2) - TOLERANCE:
            met.append(dict(rule=rule, market=rule["market"], pick=pick, probability=probability))
    # Rules are compared by their record on the unseen season, never by today's probability.
    return max(met, key=lambda row: (row["rule"]["confirm"]["ci95"][0], row["market"]), default=None)


def _group_suspensions(policy, looks):
    """One suspension map per group: a look only ever stops rules of its own registration."""
    return [suspensions(look for look in looks if _of_group(look, group)) for group in groups(policy)]


def _of_group(look, group):
    """Was this look recorded for this group? Looks of the core tier belong to no group."""
    return look["spec"] == LOOK_SPEC and _look_prefix(look) == _look_prefix(group)


def _core_looks(core, looks):
    return [look for look in looks if look["spec"] == CORE_LOOK_SPEC and _look_prefix(look) == _look_prefix(core)]


def _withdrawn(core, looks):
    """The look that withdrew the core heading, or None. Only a new registration brings it back."""
    return next((look for look in _core_looks(core, looks) if look["withdrawn"]), None)


def in_core(core, group, start, probability):
    """Is this pick of the given group number in the core tier? A view: it never chooses a pick."""
    return (group == 0 and start >= timestamp(core["registered_at_utc"])
            and probability >= core["minimum_probability"] - TOLERANCE)


def _marked(core, probability):
    return probability >= core["marked_probability"] - TOLERANCE


def _core_settled(core, rows, looks):
    """Settled core picks among the rows of _listed. As with a suspended rule, forecasts recorded
    before a withdrawal stay counted and later ones do not count."""
    look = _withdrawn(core, looks)
    return [row for row in rows if in_core(core, row["group"], row["order"][0], row["probability"])
            and (look is None or timestamp(row["recorded"]) < timestamp(look["recorded_at_utc"]))]


def _choose(policy, sport, fixture, prediction, start, recorded, suspended):
    """(group number, pick) of the first group in priority order with a usable rule, or (None, None).

    A group only sees games that start at or after its own registration.
    """
    for number, (group, stopped) in enumerate(zip(groups(policy), suspended)):
        if start < timestamp(group["registered_at_utc"]):
            continue
        chosen = choose_pick(group, sport, fixture, prediction, recorded, stopped)
        if chosen is not None:
            return number, chosen
    return None, None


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


def build_list(policy, basketball_records, basketball_report, football_records, football_report, now, looks=()):
    """Qualifying picks among frozen forecasts whose game has not started, earliest first."""
    now, registered = timestamp(now), timestamp(policy["registered_at_utc"])
    picks, withheld, upcoming = [], [], 0
    suspended = _group_suspensions(policy, looks)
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
            number, chosen = _choose(policy, sport, fixture, prediction, start, recorded, suspended)
            if chosen is None:
                continue
            rule, group = chosen["rule"], groups(policy)[number]
            row = dict(sport=sport, league=key[0], event_id=key[1], start_utc=start.isoformat(),
                       start_istanbul=start.tz_convert("Europe/Istanbul").isoformat(),
                       home=fixture.get("home_name") or fixture["home"], away=fixture.get("away_name") or fixture["away"],
                       market=chosen["market"], pick=chosen["pick"], model_probability=chosen["probability"],
                       threshold=required(group, rule), history=rule.get("history", rule["confirm"]),
                       forecast_recorded_at_utc=recorded.isoformat(), forecast_sha256=checksum)
            if number:
                row.update(_group_mark(group))
            (picks if key in confirmed else withheld).append(row)
    for rows in (picks, withheld):
        rows.sort(key=lambda row: (row["start_utc"], row["league"], row["event_id"]))
    later = [dict(_group_mark(group),
                  in_force=now >= timestamp(group["registered_at_utc"]),
                  rules=[dict(sport=rule["sport"], league=rule["league"], market=rule["market"],
                              threshold=required(group, rule), history=rule["history"]) for rule in group["rules"]],
                  stop_rule=group["stop_rule"], suspended=list(stopped.values()))
             for group, stopped in zip(groups(policy)[1:], suspended[1:])]
    core = policy.get("core")
    if core:
        withdrawn = _withdrawn(core, looks)
        shown = [] if withdrawn else [
            dict(row, marked=_marked(core, row["model_probability"])) for row in picks
            if in_core(core, 1 if "registered_at_utc" in row else 0, timestamp(row["start_utc"]),
                       row["model_probability"])]
        core = dict(_core_head(core, withdrawn), in_force=now >= timestamp(core["registered_at_utc"]), picks=shown)
    return dict(spec="target-picks-v1", generated_at_utc=now.isoformat(), registered_at_utc=registered.isoformat(),
                in_force=now >= registered, minimum_probability=policy.get("minimum_probability"),
                record=policy.get("record"), upcoming_forecasts=upcoming, picks=picks, withheld=withheld,
                stop_rule=policy.get("stop_rule"), suspended=list(suspended[0].values()), note=NOTE,
                **(dict(groups=later) if later else {}), **(dict(core=core) if core else {}))


def _core_head(core, withdrawn):
    return dict(registered_at_utc=timestamp(core["registered_at_utc"]).isoformat(),
                minimum_probability=core["minimum_probability"], marked_probability=core["marked_probability"],
                record=core["record"], stop_rule=core["stop_rule"], withdrawn=withdrawn)


def _team(row, name):
    """Display name only: Japanese clubs get their English name, others keep theirs."""
    return english_name(name) if row["league"].startswith("JP_") else name


def _group_mark(group):
    """What marks a pick, a total or a registration of a later group."""
    mark = dict(registered_at_utc=timestamp(group["registered_at_utc"]).isoformat())
    if "maximum_probability" in group:
        mark["maximum_probability"] = group["maximum_probability"]
    return mark


def _day(value):
    return f"{timestamp(value):%d %b %Y}"


def _pick_text(row):
    side = {"home": _team(row, row["home"]), "away": _team(row, row["away"]), "draw": "Draw", "yes": "Yes", "no": "No",
            "over": "Over 2.5", "under": "Under 2.5"}.get(row["pick"], row["pick"])
    since = f" (rule from {_day(row['registered_at_utc'])})" if "registered_at_utc" in row else ""
    return f"{MARKET_NAMES[row['market']]}: {side}{since}"


def _rate(row):
    if not row["n"]:
        return "—"
    return f"{row['hit_rate']:.1%} [{row['ci95'][0]:.1%}, {row['ci95'][1]:.1%}]"


def _stop_lines(stop, suspended):
    if not stop:
        return []
    lines = ["", f"Stop rule: at every {stop['look_every']} settled listed picks, a rule with at least "
             f"{stop['min_picks']} of them and a 95% upper bound below {stop['upper_bound_below']:.0%} is "
             "suspended until a new registration." + ("" if suspended else " No rule is suspended.")]
    return lines + [f"- Suspended: {row['league']} {MARKET_NAMES[row['market']]}, {row['hits']} of {row['n']} "
                    f"hit, {_rate(row)}, at the {row['look']}-pick look; no new picks from "
                    f"{row['effective_at_utc']}." for row in suspended]


def _group_lines(group):
    """What a later registration adds, with its own stop rule."""
    rules = ", ".join(f"{row['league']} {MARKET_NAMES[row['market']]}" for row in group["rules"])
    if "maximum_probability" in group:
        return [f"Second list, for games from {group['registered_at_utc']}: {rules}, with a model probability of at "
                f"least {group['rules'][0]['threshold']:.0%} and below {group['maximum_probability']:.0%}. Used only "
                "where no earlier rule is met, and counted apart with its own stop rule.",
                *_stop_lines(group["stop_rule"], group["suspended"])]
    return [f"Registered later, for games from {group['registered_at_utc']}: {rules}. Used only where no earlier "
            "rule is met, and counted apart with its own stop rule.",
            *_stop_lines(group["stop_rule"], group["suspended"])]


def _core_lines(core):
    """What the core tier is, its past record and its state."""
    stop, look = core["stop_rule"], core["withdrawn"]
    past, marked = core["record"]["core"], core["record"]["marked"]
    lines = [f"The main list's picks with a model probability of at least {core['minimum_probability']:.0%}, for games "
             f"from {core['registered_at_utc']}. They are also in the main list and its count; this tier has its own "
             f"count. ★ marks at least {core['marked_probability']:.0%}.", "",
             f"Retrospective: {_rate(past['confirm'])} of {past['confirm']['n']} such picks hit in the last completed "
             f"season and {_rate(past['select'])} of {past['select']['n']} in earlier seasons; for ★ "
             f"{_rate(marked['confirm'])} of {marked['confirm']['n']} and {_rate(marked['select'])} of "
             f"{marked['select']['n']}. The tier was chosen after these results were seen. Only games from its start "
             "on are clean evidence.", "",
             f"Withdrawal rule: at every {stop['look_every']} settled core picks, a 95% upper bound below "
             f"{stop['upper_bound_below']:.0%} withdraws the tier until a new registration."]
    if look:
        lines += ["", f"**Withdrawn** at the {look['settled_picks']}-pick look: {look['total']['hits']} of "
                  f"{look['total']['n']} hit, {_rate(look['total'])}. No core picks from {look['recorded_at_utc']}."]
    return lines


def list_markdown(report):
    def cell(value):
        return str(value).replace("|", "/").replace("\n", " ").replace("\r", " ")
    generated = timestamp(report["generated_at_utc"]).tz_convert("Europe/Istanbul")
    main = [row for row in report["picks"] if "maximum_probability" not in row]
    second = [row for row in report["picks"] if "maximum_probability" in row]
    counts = Counter(band for row in main if (band := _band(row["model_probability"])) is not None)
    band_line = "By probability band: " + ", ".join(
        f"{label}: {counts[label]}" for label, _, _ in PROBABILITY_BANDS) + "."
    lines = ["# Target picks", "", f"Generated {generated:%d %b %Y %H:%M} (Istanbul). "
             f"{report['upcoming_forecasts']} upcoming frozen forecasts checked, {len(report['picks'])} picks.", "",
             band_line, ""]
    if not report["in_force"]:
        lines += [f"The policy takes effect at {report['registered_at_utc']}. Earlier games are not listed.", ""]
    if report["record"]:
        past = report["record"]
        lines += [f"Only picks with a model probability of at least {report['minimum_probability']:.0%} are listed. "
                  f"With the same rules, {_rate(past['confirm'])} of {past['confirm']['n']} picks hit in the last "
                  f"completed season and {_rate(past['select'])} of {past['select']['n']} in earlier seasons.", ""]
    if report["stop_rule"]:
        lines += _stop_lines(report["stop_rule"], report["suspended"])[1:] + [""]
    for group in report.get("groups", []):
        lines += _group_lines(group) + [""]

    def table(rows):
        lines = ["| Kickoff (Istanbul) | League | Match | Pick | Model probability | Rule's hit rate, "
                  "last completed season (95% CI) | Games |", "|---|---|---|---|---:|---:|---:|"]
        for row in rows:
            start = timestamp(row["start_utc"]).tz_convert("Europe/Istanbul")
            lines.append(f"| {start:%a %d %b %H:%M} | {row['league']} | "
                         f"{cell(_team(row, row['home']))} – {cell(_team(row, row['away']))} | "
                         f"{cell(_pick_text(row))}{' ★' if row.get('marked') else ''} | {row['model_probability']:.1%} | {_rate(row['history'])} | "
                         f"{row['history']['n']} |")
        return lines
    if "core" in report:
        core = report["core"]
        lines += [f"## Core list, {core['minimum_probability']:.0%} and above", "", *_core_lines(core), ""]
        if core["picks"]:
            lines += [*table(core["picks"]), "", "## Main list", ""]
        else:
            lines += [*([] if core["withdrawn"] else ["No core picks now.", ""]), "## Main list", ""]
    if main:
        lines += [*table(main), "", "The hit rate is the average over every pick of that rule. A pick with a lower model "
                  "probability is weaker than that average."]
    else:
        lines.append("No picks. No upcoming forecast meets a published rule.")
    if second:
        lines += ["", "## Second list, 70% to 75%", "", *table(second)]
    if report["withheld"]:
        lines += ["", f"Withheld: {len(report['withheld'])} qualifying forecasts whose fixture the latest "
                  "schedule check does not confirm."]
        lines += [f"- {row['league']}: {cell(_team(row, row['home']))} – {cell(_team(row, row['away']))}"
                  for row in report["withheld"]]
    return "\n".join(lines + ["", report["note"], ""])


def _row(n, good):
    return dict(n=n, hits=good, hit_rate=good / n if n else None, ci95=wilson(good / n, n) if n else None)


def _score_row(n, good, probability_sum):
    row = _row(n, good)
    mean = probability_sum / n if n else None
    return dict(row, mean_probability=mean, gap=mean - row["hit_rate"] if n else None)


def _percent(value):
    return "—" if value is None else f"{value:.1%}"


def _gap_text(value):
    if value is None:
        return "—"
    return f"{round(value * 100, 1) + 0.0:+.1f} pp"


def _listed(policy, games, looks):
    """Settled listed picks of every group in (start, event id) order.

    games yields (sport, start, fixture, prediction, home score, away score, forecast recorded at).
    """
    suspended = _group_suspensions(policy, looks)
    rows = []
    for sport, start, fixture, prediction, home, away, recorded in games:
        number, chosen = _choose(policy, sport, fixture, prediction, start, recorded, suspended)
        if chosen is None:
            continue
        rows.append(dict(order=(start, str(fixture["event_id"]), sport, fixture["league"]),
                         group=number, key=(sport, fixture["league"], chosen["market"]),
                         probability=chosen["probability"], fixture=fixture, market=chosen["market"],
                         pick=chosen["pick"], score=(home, away),
                         hit=hit(chosen["market"], chosen["pick"], home, away),
                         always_12=home != away, recorded=recorded))
    return sorted(rows, key=lambda row: row["order"])


def due_looks(policy, games, looks, now):
    """Looks that are due but not recorded yet, by group, oldest first.

    Each group counts only its own picks, and the core tier its own. Recorded looks are never recomputed.
    """
    games, looks, due = list(games), list(looks), []
    for number, group in enumerate(groups(policy)):
        stop = group.get("stop_rule")
        while stop:
            recorded = sum(_of_group(look, group) for look in looks)
            size = (recorded + 1) * stop["look_every"]
            rows = [row for row in _listed(policy, games, looks) if row["group"] == number]
            if len(rows) < size:
                break
            suspended = _group_suspensions(policy, looks)[number]
            counts = Counter(row["key"] for row in rows[:size])
            hits = Counter(row["key"] for row in rows[:size] if row["hit"])
            rules = [dict(sport=key[0], league=key[1], market=key[2], **_row(counts[key], hits[key]))
                     for key in sorted(counts)]
            look = dict(spec=LOOK_SPEC, registered_at_utc=timestamp(group["registered_at_utc"]).isoformat(),
                        recorded_at_utc=timestamp(now).isoformat(), settled_picks=size, stop_rule=stop, rules=rules,
                        suspended=[row for row in rules
                                   if (row["sport"], row["league"], row["market"]) not in suspended
                                   and row["n"] >= stop["min_picks"]
                                   and row["ci95"][1] < stop["upper_bound_below"]])
            looks.append(look)
            due.append(look)
    core = policy.get("core")
    while core and not _withdrawn(core, looks):
        stop = core["stop_rule"]
        size = (len(_core_looks(core, looks)) + 1) * stop["look_every"]
        rows = _core_settled(core, _listed(policy, games, looks), looks)
        if len(rows) < size:
            break
        total = _row(size, sum(row["hit"] for row in rows[:size]))
        look = dict(spec=CORE_LOOK_SPEC, registered_at_utc=timestamp(core["registered_at_utc"]).isoformat(),
                    recorded_at_utc=timestamp(now).isoformat(), settled_picks=size, stop_rule=stop, total=total,
                    withdrawn=total["ci95"][1] < stop["upper_bound_below"])
        looks.append(look)
        due.append(look)
    return due


def _look_prefix(registration):
    """Look file prefix of a group, or of a look recorded for it."""
    return f"{timestamp(registration['registered_at_utc']):%Y%m%dT%H%M%SZ}"


def _look_name(registration, size, core=False):
    return f"{'core_' if core else ''}{_look_prefix(registration)}_{size:06d}.json"


def read_looks(folder, policy):
    """The recorded looks of every group and of the core tier, each checked to be complete."""
    looks, core = [], policy.get("core")
    owners = [(group, LOOK_SPEC) for group in groups(policy)] + ([(core, CORE_LOOK_SPEC)] if core else [])
    for owner, spec in owners:
        if not owner.get("stop_rule"):
            continue
        prefix = _look_name(owner, 0, spec == CORE_LOOK_SPEC).removesuffix("000000.json")
        for number, path in enumerate(sorted(folder.glob(f"{prefix}*.json")), 1):
            look = json.loads(path.read_text(encoding="utf-8"))
            size = number * owner["stop_rule"]["look_every"]
            if (look.get("spec") != spec or look.get("settled_picks") != size
                    or path.name != _look_name(owner, size, spec == CORE_LOOK_SPEC)
                    or _look_prefix(look) != _look_prefix(owner)):
                raise ValueError(f"Unexpected target pick look {path.name}")
            looks.append(look)
    return looks


def write_looks(folder, looks):
    """Add one new file per look; an existing file is never overwritten."""
    if looks:
        folder.mkdir(parents=True, exist_ok=True)
    for look in looks:
        name = _look_name(look, look["settled_picks"], look["spec"] == CORE_LOOK_SPEC)
        with open(folder / name, "x", encoding="utf-8", newline="\n") as file:
            file.write(json.dumps(look, ensure_ascii=False, indent=2, allow_nan=False) + "\n")


def score_list(policy, games, looks=()):
    """Hit rate of the policy's picks for scored games that started at or after registration.

    games has the same shape as for _listed. Later groups are scored apart, under "groups", and the
    core tier's picks a second time under "core".
    """
    games, looks = list(games), list(looks)
    rows = _listed(policy, games, looks)
    first, *later = [_score_group(group, games, [row for row in rows if row["group"] == number], suspended)
                     for number, (group, suspended)
                     in enumerate(zip(groups(policy), _group_suspensions(policy, looks)))]
    first["double_chance_types"] = _double_chance_types([row for row in rows if row["group"] == 0])
    if later:
        first["groups"] = later
    if "core" in policy:
        first["core"] = _score_core(policy, rows, looks)
    return first


def _tally(rows):
    return _score_row(len(rows), sum(row["hit"] for row in rows), sum(row["probability"] for row in rows))


def _double_chance_types(rows):
    """Descriptive only, used by no rule: "12" (no draw) against 1X and X2."""
    chosen = [row for row in rows if row["market"] == "double_chance"]
    return [dict(type=name, **_tally([row for row in chosen if row["pick"] in picks]))
            for name, picks in (("12", ("12",)), ("1X or X2", ("1X", "X2")))]


def _score_core(policy, rows, looks):
    core = policy["core"]
    settled = _core_settled(core, rows, looks)
    leagues = {(rule["sport"], rule["league"]): None for rule in policy["rules"]}  # Policy order, once each.
    return dict(_core_head(core, _withdrawn(core, looks)), total=_tally(settled),
                marked=_tally([row for row in settled if _marked(core, row["probability"])]),
                leagues=[dict(sport=sport, league=league,
                              **_tally([row for row in settled if row["key"][:2] == (sport, league)]))
                         for sport, league in leagues])


RESULT_DAYS = 7


def _not_counted(football_report):
    """Football games the scorecard leaves out for good or until a review, by (league, event id)."""
    return {(row["fixture"]["league"], row["fixture"]["event_id"]) for row in (football_report or {}).get("forecasts", [])
            if row.get("fixture_review") or row["status"] in ("fixture_review_required", "publisher_final")}


def list_results(policy, games, basketball_records, football_records, football_report, now, looks=()):
    """Totals since registration, and every pick that started today or in the last seven Istanbul days.

    games has the same shape as for _listed and must be the scorecard's own, so the totals are the
    scorecard's by construction. A started pick without a scored game is pending or excluded.
    """
    now, games, looks = timestamp(now), list(games), list(looks)
    today = now.tz_convert("Europe/Istanbul").date()

    def recent(start):
        return start <= now and 0 <= (today - start.tz_convert("Europe/Istanbul").date()).days <= RESULT_DAYS

    def shown(sport, fixture, start, number, market, pick, probability, state, score=None):
        row = dict(sport=sport, league=fixture["league"], event_id=fixture["event_id"], start_utc=start.isoformat(),
                   home=fixture.get("home_name") or fixture["home"], away=fixture.get("away_name") or fixture["away"],
                   market=market, pick=pick, model_probability=probability, state=state,
                   home_score=score[0] if score else None, away_score=score[1] if score else None)
        return dict(row, **_group_mark(groups(policy)[number])) if number else row

    rows = [shown(row["key"][0], row["fixture"], row["order"][0], row["group"], row["market"], row["pick"],
                  row["probability"], "hit" if row["hit"] else "miss", row["score"])
            for row in _listed(policy, games, looks) if recent(row["order"][0])]
    scored = {(sport, fixture["league"], fixture["event_id"]) for sport, _, fixture, *_ in games}
    suspended, left_out = _group_suspensions(policy, looks), _not_counted(football_report)
    for sport, records in (("basketball", basketball_records), ("football", football_records)):
        for key, (recorded, _, fixture, prediction) in _earliest(records, sport).items():
            value = fixture.get("start_utc" if sport == "basketball" else "verified_start_utc")
            if not value or (sport, *key) in scored:
                continue
            start = timestamp(value)
            if not recent(start) or recorded >= start:
                continue
            number, chosen = _choose(policy, sport, fixture, prediction, start, recorded, suspended)
            if chosen is not None:
                state = "excluded" if sport == "football" and key in left_out else "pending"
                rows.append(shown(sport, fixture, start, number, chosen["market"], chosen["pick"],
                                  chosen["probability"], state))
    rows.sort(key=lambda row: (row["start_utc"], row["league"], str(row["event_id"])))
    section = score_list(policy, games, looks)
    return dict(days=RESULT_DAYS, picks=rows, totals=[
        dict(_group_mark(group), n=result["total"]["n"], hits=result["total"]["hits"])
        for group, result in zip(groups(policy), (section, *section.get("groups", [])))],
        **(dict(core={name: section["core"]["total"][name] for name in ("n", "hits")}) if "core" in section else {}))


def _score_group(policy, games, rows, suspended):
    registered = timestamp(policy["registered_at_utc"])
    counts = Counter(row["key"] for row in rows)
    hits = Counter(row["key"] for row in rows if row["hit"])
    always_12 = Counter(row["key"] for row in rows if row["always_12"])
    probability_sums = defaultdict(float)
    for row in rows:
        probability_sums[row["key"]] += row["probability"]
    rules = []
    for rule in policy["rules"]:
        key = rule["sport"], rule["league"], rule["market"]
        item = dict(sport=key[0], league=key[1], market=key[2], threshold=required(policy, rule),
                    history=rule.get("history", rule["confirm"]),
                    **_score_row(counts[key], hits[key], probability_sums[key]))
        if key[2] == "double_chance":
            item["always_12_hit_rate"] = always_12[key] / counts[key] if counts[key] else None
        rules.append(item)
    band_counts = Counter()
    band_hits = Counter()
    band_probability_sums = defaultdict(float)
    second = "maximum_probability" in policy
    for row in rows:
        band = SECOND_BAND if second else _band(row["probability"])
        if band is None:
            continue
        band_key = row["key"][0], band
        band_counts[band_key] += 1
        band_hits[band_key] += int(row["hit"])
        band_probability_sums[band_key] += row["probability"]
    probability_bands = [
        dict(sport=sport, band=label,
             **_score_row(band_counts[sport, label], band_hits[sport, label],
                          band_probability_sums[sport, label]))
        for sport in MARKETS
        for label in ([SECOND_BAND] if second else [label for label, _, _ in PROBABILITY_BANDS])
    ]
    return dict(registered_at_utc=registered.isoformat(),
                scored_games=sum(game[1] >= registered for game in games),
                total=_score_row(len(rows), sum(hits.values()), sum(row["probability"] for row in rows)),
                rules=rules, probability_bands=probability_bands,
                stop_rule=policy.get("stop_rule"), suspended=list(suspended.values()),
                **({"maximum_probability": policy["maximum_probability"]} if second else {}))


def score_markdown(section):
    total = section["total"]
    lines = ["", "## Target picks", "",
             f"Games that started at or after {section['registered_at_utc']}, scored with the rules fixed "
             "before then. Earlier results are never added. " + NOTE]
    lines += _stop_lines(section["stop_rule"], section["suspended"])
    for group in section.get("groups", []):
        lines += ["", *_group_lines(group), "", "Its rows show the start date. The total and the probability "
                  "bands below leave its picks out."]
    lines += ["", "\"Always 12\" is the hit rate of picking no draw on the same games as a double chance rule. "
              "It is descriptive only. Gap is mean probability minus hit rate in percentage points; "
              "it is descriptive only and no rule uses it.", "",
              "| League | Market | Threshold | n | Hit rate (95% CI) | Mean probability | Gap | "
              "Always 12, same games | Rule's hit rate, last completed season |",
              "|---|---|---:|---:|---:|---:|---:|---:|---:|",
              f"| Total | All | | {total['n']} | {_rate(total)} | {_percent(total['mean_probability'])} | "
              f"{_gap_text(total['gap'])} | | |"]
    later = section.get("groups", [])
    for row in section["rules"] + [dict(row, since=group["registered_at_utc"])
                                   for group in later for row in group["rules"]]:
        since = f" (from {_day(row['since'])})" if "since" in row else ""
        base = row.get("always_12_hit_rate")
        base = "" if row["market"] != "double_chance" else "—" if base is None else f"{base:.1%}"
        lines.append(f"| {row['league']} | {MARKET_NAMES[row['market']]}{since} | {row['threshold']:.0%} | {row['n']} | "
                     f"{_rate(row)} | {_percent(row['mean_probability'])} | {_gap_text(row['gap'])} | "
                     f"{base} | {_rate(row['history'])} |")
    if section.get("probability_bands"):
        lines += ["", "### Settled picks by model probability", "",
                  "These bands are descriptive only, fixed before the first settlement, "
                  "and no rule uses them.", "",
                  "| Sport | Band | n | Hits | Hit rate (95% CI) | Mean probability | Gap |",
                  "|---|---|---:|---:|---:|---:|---:|"]
        for row in section["probability_bands"]:
            lines.append(f"| {row['sport'].capitalize()} | {row['band']} | {row['n']} | "
                         f"{row['hits'] if row['n'] else '—'} | {_rate(row)} | "
                         f"{_percent(row['mean_probability'])} | {_gap_text(row['gap'])} |")

    def table(first, rows):
        return [f"| {first} | n | Hits | Hit rate (95% CI) | Mean probability | Gap |",
                "|---|---:|---:|---:|---:|---:|",
                *(f"| {name} | {row['n']} | {row['hits'] if row['n'] else '—'} | {_rate(row)} | "
                  f"{_percent(row['mean_probability'])} | {_gap_text(row['gap'])} |" for name, row in rows)]
    lines += ["", "### Double chance picks by type", "",
              "First registration only. Descriptive only; no rule uses this split.", "",
              *table("Pick", [(row["type"], row) for row in section["double_chance_types"]])]
    if "core" in section:
        core = section["core"]
        lines += ["", "### Core list", "", *_core_lines(core), "",
                  *table("Picks", [("All core picks", core["total"]),
                                   (f"★ at least {core['marked_probability']:.0%}", core["marked"]),
                                   *((row["league"], row) for row in core["leagues"])])]
    return lines
