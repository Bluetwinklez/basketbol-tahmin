"""Recover the scored frozen cohort and its signed total errors."""
import json
from pathlib import Path
from statistics import mean

from bbtahmin.live_scorecard import _basketball_games


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def rows():
    ledger = Path("data/basketball_ledger")
    checks = [read(p) for p in sorted(ledger.glob("check_*.json"))]
    paths = set((ledger / "forecasts").glob("*.json"))
    paths.update(Path(batch["record"].replace(chr(92), "/"))
                 for check in checks for batch in check["settlements"])
    records = [read(path) for path in sorted(paths)]
    games, _, _ = _basketball_games(records, checks)
    forecasts = {(item["fixture"]["league"], item["fixture"]["event_id"], record["recorded_at_utc"]):
                 (record, item) for record in records for item in record["forecasts"]}
    finals = {(batch["forecast_sha256"], result["event_id"]): result
              for check in checks for batch in check["settlements"] for result in batch["games"]
              if result["status"] == "final"}
    for game in games:
        if game.league not in {"E", "KBL", "ARG_LNB"}:
            continue
        record, item = forecasts[game.league, game.event_id, game.frozen_at.isoformat()]
        result = finals[record["payload_sha256"], game.event_id]
        yield dict(league=game.league, event_id=game.event_id, frozen_at=game.frozen_at.isoformat(),
                   known_at=game.known_at.isoformat(), fixture=item["fixture"], prediction=item["prediction"],
                   checksum=record["payload_sha256"], actual_home=result["actual_home"], actual_away=result["actual_away"])


if __name__ == "__main__":
    sample = [r for r in rows() if r["league"] == "ARG_LNB"]
    errors, widths, penalties = [], [], []
    below = above = 0
    for r in sample:
        total = r["actual_home"] + r["actual_away"]
        lo, hi = r["prediction"]["toplam_80"]
        errors.append(total - r["prediction"]["toplam"])
        widths.append(hi - lo)
        penalties.append(hi - lo + 10 * max(lo - total, total - hi, 0))
        below += total < lo
        above += total > hi
    print(dict(n=len(sample), below=below, above=above, mean_error=mean(errors),
               width=mean(widths), winkler=mean(penalties)))
