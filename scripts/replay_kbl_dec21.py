"""Reconcile the registered Dec 21 KBL slate against the pinned live ledger."""
import argparse
import hashlib
import json
from pathlib import Path

EVENT = "KBL_S49G01N110"
LEDGER = "data/basketball_ledger/check_20261221T160253693310Z.json"
BASE = "7f0151da952cdf27a327ee2f05e3a3d1cbfca246"
ARMS = ("reference", "candidate")


def summarize(previous, scored):
    if set(previous) != set(ARMS) or any(previous[a]["n"] != 30 for a in ARMS):
        raise ValueError("Wrong prior research checkpoint")
    return {
        arm: {
            "n": 31,
            "correct": previous[arm]["correct"] + scored[arm]["correct"],
            **{k: (30 * previous[arm][k] + scored[arm][k]) / 31 for k in ("brier", "log_loss")},
        }
        for arm in ARMS
    }


def exact_settlement(ledger, row):
    matches = [
        item | {"reference_sha256": batch["forecast_sha256"]}
        for batch in ledger["settlements"]
        if batch["forecast_sha256"] == row["reference_sha256"]
        for item in batch["games"]
        if item["event_id"] == row["event_id"]
    ]
    if len(matches) != 1 or matches[0]["status"] != "final":
        raise ValueError("Missing, nonfinal, or duplicate exact ledger join")
    return matches[0]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def replay(root, capture, score_pair):
    def read(path):
        return json.loads(path.read_bytes())

    manifest = read(capture / "pairs.json")
    row, = (r for r in manifest["rows"] if r["event_id"] == EVENT)
    ledger = root / LEDGER
    settlement = exact_settlement(read(ledger), row)
    prior_path = capture / "prior.json"
    prior = read(prior_path)
    if (
        digest(prior_path) != "bf5096e0ecb1f235a2688e3d43c21d761f009bfdb1a1eaef12be4dab51307c5f"
        or prior["manifest_sha256"] != manifest["payload_sha256"]
    ):
        raise ValueError("Prior evidence mismatch")
    board_path, detail_path = (capture / name for name in ("list.json", "official.json"))
    board, detail = read(board_path), read(detail_path)
    slate = [item for item in board if item["seasonGrade"] == 1 and item["gameCode"] == "01"]
    if [g["gmkey"] for g in slate] != [EVENT.removeprefix("KBL_")] or any(
        g["playingQuarter"] != "X" for g in [*slate, detail["game"]]
    ):
        raise ValueError("Unexpected scheduled slate or nonterminal period")
    stamps = [(capture / name).read_text(encoding="utf-8").strip() for name in ("official.utc", "list.utc")]
    result = score_pair(manifest, EVENT, board, detail, settlement, min(stamps))
    if int(settlement["winner_correct"]) != result["reference"]["correct"] or any(
        abs(settlement[k] - result["reference"][k]) > 1e-12 for k in ("brier", "log_loss")
    ):
        raise ValueError("Baseline does not match the existing published-model settlement")
    card_path = root / "docs/kanit/live_scorecard/scorecard.json"
    sports = read(card_path)["sports"]
    return {
        "main": BASE, "research_only": True, "manifest_sha256": manifest["payload_sha256"],
        "n_registered": len(manifest["rows"]), "prior_sha256": digest(prior_path),
        "ledger_sha256": digest(ledger), "scorecard_sha256": digest(card_path),
        "board_sha256": digest(board_path), "detail_sha256": digest(detail_path),
        "detail_captured_at": stamps[0], "board_captured_at": stamps[1],
        "board_url": "https://api.kbl.or.kr/match/list?fromDate=20261221&toDate=20261221&seasonGrade=1",
        "detail_url": row["fixture_source"], "ledger_capture": settlement["captured_at"],
        "league": "KBL", "match": result, "epoch": summarize(prior["epoch"], result),
        "published": {k: v["total"]["model"] for k, v in sports.items()},
    }


def main():
    import runpy

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path, help="Checkout pinned to the documented main commit")
    parser.add_argument("capture", type=Path, help="Saved KBL captures, manifest, prior and verifier")
    args = parser.parse_args()
    verifier = args.capture / "verifier.py"
    if digest(verifier) != "2917a9050e0a281e0b8e6e79ff112f355666c3a09a45807a67f60e788f0d5eda":
        raise ValueError("Unexpected pinned verifier bytes")
    score_pair = runpy.run_path(str(verifier))["score_pair"]
    print(json.dumps(replay(args.repo, args.capture, score_pair), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
