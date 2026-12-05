"""Independently reconcile the PR 113 delivery with scores and the PR 112 frozen ledger."""
import argparse
import csv
import gzip
import json
import math
from pathlib import Path

import pandas as pd


def indexed(records, *fields):
    result = {}
    for row in records:
        key = tuple(row[field] for field in fields)
        if key in result:
            raise ValueError(f"Duplicate key: {key}")
        result[key] = row
    return result


def audit(repo, ledger, output):
    evidence = repo / "docs/kanit/improvement/euroleague-calendar"

    def records(name):
        with gzip.open(evidence / f"{name}.jsonl.gz", "rt", encoding="utf8") as stream:
            return [json.loads(line) for line in stream]

    sources = {}
    for path in ("data/maclar.parquet", "data/recent/E.parquet", "data/asia/KBL.parquet"):
        for row in pd.read_parquet(repo / path).itertuples():
            if row.lig in ("E", "KBL"):
                score = (row.ev, row.dep, row.ev_skor, row.dep_skor)
                assert sources.setdefault((row.lig, row.mac_id), score) == score

    rest = indexed(records("rest-per-game"), "event_id")
    finals = indexed(records("finals"), "event_id")
    predictions = indexed(records("predictions"), "event_id", "variant")
    assert rest.keys() == finals.keys()
    assert predictions.keys() == {(k, v) for k, in rest for v in ("reference", "candidate")}
    audited = []
    brier, loss = [], []
    for (event,), row in rest.items():
        final = finals[event,]
        h, a = final["score"]
        assert h != a and sources["E", event] == (row["home"], row["away"], h, a)
        assert row["score"] == [h, a]
        ref, cand = (predictions[event, role] for role in ("reference", "candidate"))
        assert ref["class_labels"] == cand["class_labels"] == ["home", "away"]
        assert ref["cutoff_utc"] == cand["cutoff_utc"] == row["cutoff_utc"]
        assert ref["probabilities"] == cand["probabilities"]
        prob = ref["probabilities"][0]
        assert prob == row["candidate_p"] == row["p"]
        home, away = row["home_state"], row["away_state"]
        assert not (home["complete"] and away["complete"])
        sides = sum(bool(s.get("latest_external")) for s in (home, away))
        changed = reversal = False
        if sides == 2 and home["prior_el"] and away["prior_el"]:
            gap = home["el_rest"] - away["el_rest"]
            low = home["observed_rest_min"] - away["observed_rest_max"]
            high = home["observed_rest_max"] - away["observed_rest_min"]
            changed = not low <= gap <= high
            reversal = gap < 0 < low or gap > 0 > high
            if reversal:
                assert all(pd.Timestamp(s["latest_external_capture"]) > pd.Timestamp(row["cutoff_utc"]) for s in (home, away))
        assert (changed, reversal) == (row["changed"], row["reversed"])
        win = h > a
        brier.append((prob - win) ** 2)
        loss.append(-math.log(prob if win else 1 - prob))
        audited.append(("archive", "E", event, h, a, prob, prob, int((prob >= .5) == win),
                        int((prob >= .5) == win), sides, changed, reversal))

    frozen = indexed(records("frozen-diagnostics"), "league", "event_id")
    with ledger.open(encoding="utf-8-sig") as stream:
        original = indexed((r for r in csv.DictReader(stream) if r["lig"] in ("E", "KBL")), "lig", "mac")
    assert frozen.keys() == original.keys()
    for (league, event), row in frozen.items():
        old = original[league, event]
        h, a = map(int, old["skor"].split("-"))
        assert h != a and sources[league, event] == (row["home"], row["away"], h, a)
        assert (h, a) == (row["actual_home"], row["actual_away"])
        assert old["kayit_sha256"] == row["checksum"]
        assert pd.Timestamp(old["tahmin_utc"]) == pd.Timestamp(row["freeze"])
        earlier = [r for r in frozen.values() if r["league"] == league and
                   pd.Timestamp(r["known_at"]) < pd.Timestamp(row["freeze"])]
        rate = (1 + sum(r["actual_home"] > r["actual_away"] for r in earlier)) / (2 + len(earlier))
        prob = float(old["guven"]) if old["tercih"] == "ev" else 1 - float(old["guven"])
        assert math.isclose(prob, row["p"]) and rate == row["prior_rate"]
        win = h > a
        model_hit, rate_hit = (prob >= .5) == win, (rate >= .5) == win
        assert (model_hit, rate_hit) == (row["model_right"], row["rate_right"])
        audited.append(("frozen", league, event, h, a, prob, rate, int(model_hit), int(rate_hit), "", "", ""))

    with output.open("w", newline="", encoding="utf8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow("sample league event_id home_score away_score model_p comparison_p model_hit comparison_hit external_sides changed reversed".split())
        writer.writerows(audited)
    print(f"Archive Brier {sum(brier)/len(brier):.5f}, log loss {sum(loss)/len(loss):.5f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("repo", "ledger", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    audit(args.repo, args.ledger, args.output)
