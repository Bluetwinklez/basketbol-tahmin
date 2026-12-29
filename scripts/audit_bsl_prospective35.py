"""Inventory the fixed 35 BSL fixtures; never infer a tip from a placeholder."""

import argparse
import hashlib
import json
import math
from pathlib import Path

import pandas as pd
from bbtahmin.prospective import verify
from bbtahmin.veri import turkey

PROTOCOL = "497022a207d6ca957744b835f889fad3696cd2ac20726ae47abc5edb232c7303"
BASE = "162ac1d612d3d52997ca025fe96014ab8ad0cef2"
TEAMS = {"TR_BSL_" + str(x) for x in turkey.BEIN_IDS.values()}
MODELS = {"elo", "ensemble", "logistic", "score"}


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def read(p):
    return json.loads(p.read_bytes())


def timestamp(s):
    t = pd.Timestamp(s)
    if t.tzinfo is None:
        raise ValueError("timezone required")
    return t.tz_convert("UTC")


def reconcile(official, raw, captured, registry):
    number = official["round"]
    if not 13 <= number <= 17 or len(raw) != 8:
        raise ValueError("invalid round")
    if any(
        x["round"] != number
        or x["stage"]["name"] != "Regular Season"
        or x["stage"]["id"] != 59192
        for x in raw
    ):
        raise ValueError("wrong publisher round or stage")
    fixtures = turkey.fixtures({"data": raw}, 2026, captured, registry)
    teams = [f[k] for f in fixtures for k in ("ev", "dep")]
    if len(teams) != len(TEAMS) or set(teams) != TEAMS:
        raise ValueError("incomplete round teams")
    by_pair = {(f["ev"], f["dep"]): (f, x) for f, x in zip(fixtures, raw, strict=True)}
    rows = []
    for fact in official["matches"]:
        f, source = by_pair[(fact["home"], fact["away"])]
        if source["liteMatchStatus"] != "preMatch":
            raise ValueError("not pregame")
        when = (
            pd.Timestamp(fact["local_time"])
            .tz_localize("Europe/Istanbul")
            .tz_convert("UTC")
            if fact["local_time"]
            else None
        )
        # Publisher placeholder is NOT a confirmed tip if TBF has not announced it.
        if when is not None and (
            when != f["tarih_utc"]
            or when <= max(timestamp(captured), timestamp(official["observed_at"]))
        ):
            raise ValueError("official tip mismatch or already started")
        rows.append(
            dict(
                round=number,
                tbf_id=fact["tbf_id"],
                match_code=fact["match_code"],
                event_id=f["mac_id"],
                home=f["ev"],
                away=f["dep"],
                start_utc=when.isoformat() if when is not None else None,
                publisher_start_utc=f["tarih_utc"].isoformat(),
            )
        )
    if len({x["tbf_id"] for x in rows}) != len(rows) or len(
        {x["event_id"] for x in rows}
    ) != len(rows):
        raise ValueError("duplicate fixture")
    return rows


def earliest(row, records):
    candidates = []
    for record in records:
        for item in record["forecasts"]:
            f = item["fixture"]
            if f["league"] != "TR_BSL" or f["event_id"] != row["event_id"]:
                continue
            verify(record)
            if (f["home"], f["away"]) != (row["home"], row["away"]):
                raise ValueError("ordered team mismatch")
            if row["start_utc"] is None:
                continue
            if timestamp(f["start_utc"]) != timestamp(row["start_utc"]):
                continue
            if timestamp(record["recorded_at_utc"]) >= timestamp(row["start_utc"]):
                continue
            p = item["prediction"]
            values = p["tum_modeller"]
            if set(values) != MODELS or any(
                not math.isfinite(v) or not 0 < v < 1
                for v in [p["ev_kazanir"], *values.values()]
            ):
                raise ValueError("missing component")
            candidates.append((record, item))
    if not candidates:
        return None
    r, item = min(candidates, key=lambda pair: timestamp(pair[0]["recorded_at_utc"]))
    return dict(
        frozen_at=r["recorded_at_utc"],
        forecast_sha256=r["payload_sha256"],
        reference=item["prediction"]["ev_kazanir"],
        components=item["prediction"]["tum_modeller"],
    )


def run(root, evidence):
    pp = evidence / "protocol.json"
    if digest(pp) != PROTOCOL:
        raise ValueError("fixed protocol changed")
    protocol = read(pp)
    official = read(evidence / "official-r14-r17.json")
    if (
        official["season"] != "2026-2027"
        or official["source"] != "https://www.tbf.org.tr/ligler/bsl-2026-2027"
        or [x["round"] for x in official["rounds"]] != [14, 15, 16, 17]
    ):
        raise ValueError("invalid official evidence")
    registry = read(root / "data/competitions/TR_BSL_fixture_ids.json")
    saved13 = read(evidence / "official-r13.json")
    rounds = [saved13, *official["rounds"]]
    rows = []
    for o in rounds:
        if len(o["matches"]) != (3 if o["round"] == 13 else 8):
            raise ValueError("wrong official coverage")
        k = f"bein-r{o['round']}"
        rows.extend(
            reconcile(
                o,
                read(evidence / (k + ".json"))["Data"],
                (evidence / (k + ".utc")).read_text(encoding="utf8").strip(),
                registry,
            )
        )
    if (
        len(rows) != 35
        or len({x["tbf_id"] for x in rows}) != 35
        or len({x["event_id"] for x in rows}) != 35
    ):
        raise ValueError("fixed cohort identity mismatch")
    records = [
        read(p)
        for p in sorted((root / "data/basketball_ledger/forecasts").glob("*.json"))
    ]
    known = {p["event_id"]: p for p in protocol["round13"]}
    for r in rows:
        r["freeze"] = earliest(r, records)
        if r["round"] == 13:
            p = known[r["event_id"]]
            if r["freeze"] != {
                k: p[k]
                for k in ("frozen_at", "forecast_sha256", "reference", "components")
            }:
                raise ValueError("round 13 frozen receipt mismatch")
    return dict(
        spec="bsl-component-prospective-35-v1",
        base_commit=BASE,
        fixed_count=35,
        official_exact_tips=sum(r["start_utc"] is not None for r in rows),
        official_tip_unannounced=sum(r["start_utc"] is None for r in rows),
        frozen_count=sum(r["freeze"] is not None for r in rows),
        metrics=None,
        production_changed=False,
        rows=rows,
        source_hashes={
            p.name: digest(p)
            for p in sorted(evidence.glob("*.json"))
            if p.name.startswith(("official-", "bein-r")) or p.name == "protocol.json"
        },
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("evidence", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    args.output.write_text(
        json.dumps(run(args.root, args.evidence), indent=2, sort_keys=True) + "\n",
        encoding="utf8",
    )
