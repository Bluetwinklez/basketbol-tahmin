"""Recompute TR1 2025-26 double chance with the completed scores (docs/tr1-archive.md).

The added scores stay in their own evidence file; the football archive is only read.
"""
import argparse
import gzip
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "src"), str(ROOT / "scripts")]

from bbtahmin.football import data  # noqa: E402

OUTPUT = ROOT / "docs/kanit/tr1_archive"
ARCHIVE = ROOT / "data/football/TR1_2025-26.json.gz"
PAGE = "https://en.wikipedia.org/w/index.php?title=2025%E2%80%9326_S%C3%BCper_Lig&oldid=1391302603"
MINIMUM = .75


def match(rows, scores, aliases):
    """Scores for stored games without one; the shared games must agree."""
    links = {data.key(k): data.key(v) for k, v in aliases.items()}
    table = {}
    for row in scores:
        pair = tuple(links.get(data.key(row[k]), data.key(row[k])) for k in ("home_name", "away_name"))
        if pair in table:
            raise ValueError("Ambiguous score pair")
        table[pair] = [row["home_goals"], row["away_goals"]]
    added = []
    for row in rows:
        score = table.get((row["home"], row["away"]))
        if row["status"] == "final":
            if score is not None and score != [row["home_goals"], row["away_goals"]]:
                raise ValueError(f"Score conflict: {row['event_id']}")
        elif score is not None:
            added.append(dict({k: row[k] for k in ("event_id", "date", "home", "away")},
                              home_goals=score[0], away_goals=score[1]))
    return added


def build(page):
    from collect_licensed_football import WIKI_ALIASES
    from inspect_wikipedia_football import parse
    raw = page.read_bytes()
    added = match(json.loads(gzip.decompress(ARCHIVE.read_bytes()))["rows"], parse(raw), WIKI_ALIASES["TR1"])
    save("scores.json", dict(
        spec="tr1-archive-scores-v1", league="TR1", season="2025-26", source_url=PAGE,
        source_sha256=hashlib.sha256(raw).hexdigest(), license="CC-BY-SA-4.0",
        license_url="https://creativecommons.org/licenses/by-sa/4.0/",
        attribution="Wikipedia contributors; extracted and matched by bbtahmin",
        archive_sha256=hashlib.sha256(ARCHIVE.read_bytes()).hexdigest(), rows=added))
    print("added scores", len(added))


def completed(frame, added):
    frame = frame.copy()
    for row in added:
        found = frame.event_id == row["event_id"]
        if found.sum() != 1 or (frame.loc[found, "status"] == "final").any():
            raise ValueError(f"Not one unscored game: {row['event_id']}")
        frame.loc[found, ["status", "home_goals", "away_goals"]] = ["final", row["home_goals"], row["away_goals"]]
    return frame


def picks(frame, cache):
    """2025-26 double chance picks of at least the published minimum, and the games evaluated."""
    import evaluate_target_picks as study
    original = data.load
    data.load = lambda *args, **kwargs: frame
    try:
        study.collect("TR1", cache)
    finally:
        data.load = original
    rows = study.read_league(cache, "TR1")
    rows = rows[(rows.season == "2025-26") & (rows.market == "double_chance")]
    return study.selected(rows, MINIMUM), len(rows)


def row(part, no_draw):
    from bbtahmin.target_picks import wilson
    n = len(part)
    out = {}
    for name, hits in (("model", int(part.hit.sum())), ("always_12", int(part.event_id.map(no_draw).sum()))):
        out[name] = dict(hits=hits, hit_rate=hits / n if n else None, ci95=wilson(hits / n, n) if n else None)
    return dict(picks=n, **out)


def evaluate(cache):
    from threadpoolctl import threadpool_limits
    cache.mkdir(parents=True, exist_ok=True)
    stored = data.load()
    added = json.loads((OUTPUT / "scores.json").read_text(encoding="utf-8"))["rows"]
    with threadpool_limits(limits=1):
        before, games_before = picks(stored, cache)
        if (len(before), int(before.hit.sum())) != (53, 37):
            raise ValueError(f"Stored record not reproduced: {int(before.hit.sum())}/{len(before)}")
        frame = completed(stored, added)
        after, games = picks(frame, cache)
    final = frame[(frame.league == "TR1") & (frame.status == "final")]
    no_draw = dict(zip(final.event_id, final.home_goals != final.away_goals))
    new = after.event_id.isin({item["event_id"] for item in added})
    result = dict(spec="tr1-archive-result-v1", protocol="docs/tr1-archive.md", minimum_probability=MINIMUM,
                  games_evaluated=dict(stored=games_before, completed=games),
                  stored=row(before, no_draw), completed=row(after, no_draw),
                  previously_scored=row(after[~new], no_draw), added=row(after[new], no_draw),
                  pick_counts=after.pick.value_counts().to_dict())
    save("result.json", result)
    print(json.dumps(result, indent=2))


def save(name, value):
    OUTPUT.mkdir(parents=True, exist_ok=True)
    (OUTPUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("build", "evaluate"))
    parser.add_argument("--page", type=Path, help="Saved HTML of the pinned page, for build")
    parser.add_argument("--cache", type=Path, help="Folder outside the repository, for evaluate")
    options = parser.parse_args()
    if options.step == "build":
        build(options.page)
    else:
        evaluate(options.cache)
