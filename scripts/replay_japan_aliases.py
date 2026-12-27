"""Read-only benchmark identity audit; do not write a scorecard/registered read."""

import argparse
import hashlib
import json
import math
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from bbtahmin import market_join as mj
from bbtahmin.live_scorecard import _basketball_games, _market
from bbtahmin.quality import timestamp
from scripts.live_scorecard import load_inputs
from scripts.run_market_comparison import START, settled_rows

BASE = "162ac1d612d3d52997ca025fe96014ab8ad0cef2"
CARD_HASH = "3f7ab9460a3485f3ade34f356004518e7333bc910f040fabe29f2db0b11f8561"
REGISTERED_HASH = "0b8aa9bb78c0a91abbc26d9506d0315244325f3db189d3dbdd8ef98776fd4c5c"
FIXED_IDS = {f"JP_B1_{i}" for i in range(506697, 506710)} | {
    f"JP_B2_{i}"
    for i in (
        507501,
        507503,
        507505,
        507507,
        507509,
        507511,
        507513,
        507515,
        507517,
        507519,
        507520,
        507521,
    )
}
ALIASES = {
    "JP_B1": {
        "JP_an": ["Akita Northern Happinets"],
        "JP_ac": ["Altiri Chiba"],
        "JP_at": ["Alvark Tokyo"],
        "JP_cj": ["Chiba Jets"],
        "JP_lh": ["Levanga Hokkaido"],
        "JP_sg": ["Saga Ballooners"],
        "JP_sn": ["San-En Neophoenix"],
        "JP_se": ["Sendai 89ers"],
        "JP_ub": ["Utsunomiya Brex"],
        "JP_yb": ["Yokohama B Corsairs"],
        "JP_ns": ["Nishinomiya"],
    },
    "JP_B2": {
        "JP_gs": ["Gifu Swoops"],
        "JP_ib": ["Iwate Big Bulls"],
        "JP_rk": ["Kagoshima Rebnise"],
        "JP_ka": ["Koshigaya Alphas"],
        "JP_sb": ["Saitama Broncos"],
        "JP_td": ["Tachikawa Dice"],
        "JP_gb": ["Tokushima Gambarous"],
        "JP_to": ["Tryhoop Okayama"],
        "JP_vs": ["Veltex Shizuoka"],
        "JP_ex": ["Tokyo Excellence"],
    },
}
SOURCES = {
    "current": "https://www.bleague.jp/en/club/",
    "JP_ns": "https://www.storks.jp/news/detail/id%3D17675",
    "JP_ex": [
        "https://www.bleague.jp/news_detail/id%3D86263",
        "https://yokohama-ex.jp/news/detail/id%3D19856",
    ],
}


def hashfile(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def evidence(book, game):
    quote, status = book._find(game.fixture, game.start)
    d = {"status": status}
    if quote:
        exact = [
            row
            for row in book.events[game.league]
            if row["event_id"] == quote.bulletin_event_id
            and row["captured"] == quote.captured_at
            and row["prices"] == quote.prices
            and row["teams"] == (game.fixture["home"], game.fixture["away"])
            and abs(row["start"] - game.start) <= mj.START_TOLERANCE
            and row["captured"] < min(row["start"], game.start)
        ]
        if not exact or len({(row["names"], row["start"]) for row in exact}) != 1:
            raise ValueError("quote not uniquely traceable")
        r = exact[0]
        d.update(
            capture_utc=r["captured"].isoformat(),
            bulletin_start_utc=r["start"].isoformat(),
            bulletin_event_id=r["event_id"],
            bulletin_names=list(r["names"]),
            ordered_teams=list(r["teams"]),
            start_delta_minutes=(r["start"] - game.start).total_seconds() / 60,
            probabilities=list(quote.probabilities()),
        )
    return d


def summarize(rows, arm):
    matched = [r for r in rows if r[arm]["status"] == "matched"]
    if not matched:
        return dict(n=0)
    y = [r["outcome"] for r in matched]

    def metric(p):
        return dict(
            correct=sum(
                max(range(2), key=lambda j: v[j]) == a
                for v, a in zip(p, y, strict=True)
            ),
            brier=sum((v[0] - (a == 0)) ** 2 for v, a in zip(p, y, strict=True))
            / len(y),
            log_loss=-sum(math.log(max(v[a], 1e-15)) for v, a in zip(p, y, strict=True))
            / len(y),
        )

    return dict(
        n=len(y),
        model=metric([r["model"] for r in matched]),
        benchmark=metric([r[arm]["probabilities"] for r in matched]),
    )


def run(root):
    if hashfile(root / "docs/kanit/live_scorecard/scorecard.json") != CARD_HASH:
        raise ValueError("published card differs from pinned cohort")
    if hashfile(root / "data/market_comparison/latest.json") != REGISTERED_HASH:
        raise ValueError("registered report differs from pinned cohort")
    inputs = load_inputs(root)
    allgames, cutoff, _ = _basketball_games(*inputs[:2])
    fixtures = [item["fixture"] for record in inputs[0] for item in record["forecasts"]]
    snapshots = list(inputs[5]["basketball"])
    if not snapshots:
        raise ValueError("empty snapshot inventory")
    baseline = mj.MarketBook("basketball", snapshots, fixtures)
    for league, codes in ALIASES.items():
        catalog = json.loads((root / "data/asia" / f"{league}_teams.json").read_bytes())
        if not set(codes) <= set(catalog):
            raise ValueError("wrong league alias")
    with patch.dict(mj.BASKETBALL_ALIASES, ALIASES):
        after = mj.MarketBook("basketball", snapshots, fixtures)
    if (
        baseline.first_capture != after.first_capture
        or baseline.skipped_snapshots != after.skipped_snapshots
    ):
        raise ValueError("snapshot coverage changed")
    games = sorted(
        (g for g in allgames if g.league in ALIASES),
        key=lambda g: (g.league, g.event_id),
    )
    if len(games) != 25 or {g.event_id for g in games} != FIXED_IDS:
        raise ValueError("fixed cohort changed")
    rows = []
    for g in games:
        if _market(g.prediction, ("home", "away")) is not None:
            raise ValueError("stored odds bypass the archive comparison")
        rows.append(
            dict(
                league=g.league,
                event_id=g.event_id,
                home=g.fixture["home"],
                away=g.fixture["away"],
                start_utc=g.start.isoformat(),
                frozen_at=g.frozen_at.isoformat(),
                outcome=g.outcome,
                model=list(g.probabilities),
                before=evidence(baseline, g),
                after=evidence(after, g),
            )
        )
    old, due, oldcover = settled_rows(allgames, baseline, timestamp(START))
    new, due2, newcover = settled_rows(allgames, after, timestamp(START))
    if due != due2:
        raise ValueError("registered preview denominator changed")
    oldmap = {(r["league"], r["event_id"]): r for r in old}
    newmap = {(r["league"], r["event_id"]): r for r in new}
    changed = [
        dict(key=list(k), before=v, after=newmap.get(k))
        for k, v in oldmap.items()
        if newmap.get(k) != v
    ]
    if changed:
        raise ValueError("candidate changed an already registered quote")
    matched_ids = [
        r["after"]["bulletin_event_id"]
        for r in rows
        if r["after"]["status"] == "matched"
    ]
    if len(set(matched_ids)) != len(matched_ids):
        raise ValueError("reused bulletin event")
    coverage = {}
    for league in ALIASES:
        rr = [r for r in rows if r["league"] == league]
        coverage[league] = {
            arm: dict(Counter(r[arm]["status"] for r in rr))
            for arm in ("before", "after")
        }
    return dict(
        base=BASE,
        cutoff=str(cutoff),
        sources=SOURCES,
        aliases=ALIASES,
        card_sha256=hashfile(root / "docs/kanit/live_scorecard/scorecard.json"),
        registered_report_sha256=hashfile(root / "data/market_comparison/latest.json"),
        coverage=coverage,
        rows=rows,
        priced_pair_preview={arm: summarize(rows, arm) for arm in ("before", "after")},
        registered_preview=dict(
            settled=due,
            before=len(old),
            after=len(new),
            added=[list(k) for k in sorted(newmap.keys() - oldmap.keys())],
            changed_existing=changed,
            old_coverage=oldcover,
            new_coverage=newcover,
        ),
        writes_to_production=False,
        model_changed=False,
    )


def safe_output(root, output):
    output = output.resolve()
    for path in ("data", "docs/kanit/live_scorecard", "docs/kanit/target_picks"):
        if output.is_relative_to((root / path).resolve()):
            raise ValueError("production or registered output path")
    return output


if __name__ == "__main__":
    p = argparse.ArgumentParser(__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    safe_output(args.root, args.output).write_text(
        json.dumps(run(args.root), indent=2, sort_keys=True) + "\n", encoding="utf8"
    )
