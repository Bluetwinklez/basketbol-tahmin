"""Read-only NBL phase audit against fixed September–December 2026 captures."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from bbtahmin.ozellik import build_features
from bbtahmin.veri.nbl import _espn_month, kod

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("capture_directory", type=Path)
parser.add_argument("--archive", type=Path, default=Path("data/maclar.parquet"))


def audit(root, base):
    archive = pd.read_parquet(base)
    year = archive.loc[archive.lig.eq("NBL") & archive.sezon.eq("2026-27")]
    previous = archive.loc[archive.lig.eq("NBL") & (archive.sezon < "2026-27")]
    official = json.loads((root / "schedule.json").read_text(encoding="utf8"))
    assert official["total"] == len(official["matches"]) and official["year"] in (
        2026,
        "2026",
    )
    official_rows = {}
    for r in official["matches"]:
        try:
            home, away = (kod(r[s]["name"]) for s in ("home", "away"))
        except ValueError:
            assert r["season_type"] == "preseason"
            continue
        key = (pd.Timestamp(r["starts_at_ms"], unit="ms", tz="UTC"), home, away)
        assert key not in official_rows
        official_rows[key] = r

    archived_regular = []
    excluded = []
    for r in year.itertuples():
        k = r.tarih_utc, r.ev, r.dep
        o = official_rows[k]
        assert (r.ev_skor, r.dep_skor) == (o["home_score"], o["away_score"])
        if o["season_type"] == "regular":
            archived_regular.append(r.mac_id)
        else:
            assert (o["season_type"], o["round_label"]) == ("in_season", "Blitz") or o[
                "season_type"
            ] == "preseason"
            excluded.append(
                dict(
                    mac_id=r.mac_id,
                    official_id=o["id"],
                    phase=o["round_label"],
                    tip=r.tarih_utc.isoformat(),
                    home=r.ev,
                    away=r.dep,
                    home_score=int(r.ev_skor),
                    away_score=int(r.dep_skor),
                )
            )
    assert len(archived_regular) == 37 and len(excluded) == 13

    espn_rows = {}
    files = (
        "schedule.json",
        "202609.json",
        "202610.json",
        "202611.json",
        "202612.json",
        "20260902.json",
        "20261206.json",
        "20261209.json",
    )
    for f in files[1:5]:
        for e in json.loads((root / f).read_text(encoding="utf8"))["events"]:
            game = e["competitions"][0]
            if (
                e["season"]["type"] != 2
                or game["status"]["type"]["name"] != "STATUS_FINAL"
            ):
                continue
            assert (
                e["season"]["year"] == 2027
                and game["status"]["type"]["completed"] is True
            )
            sides = {s["homeAway"]: s for s in game["competitors"]}
            key = (
                pd.Timestamp(e["date"]),
                *(kod(sides[s]["team"]["displayName"]) for s in ("home", "away")),
            )
            assert key not in espn_rows
            espn_rows[key] = (
                e["id"],
                *(int(sides[s]["score"]) for s in ("home", "away")),
                game.get("neutralSite"),
            )
    regular = []
    for key, o in official_rows.items():
        if o["season_type"] != "regular" or o["phase"] != "complete":
            continue
        assert o["status_raw"] == "CONFIRMED"
        eid, h, a, neutral = espn_rows[key]
        assert (h, a) == (o["home_score"], o["away_score"]) and min(h, a) > 0 and h != a
        tip, home, away = key
        regular.append(
            dict(
                mac_id="NBL_E" + eid,
                lig="NBL",
                sezon="2026-27",
                tarih_utc=tip,
                ev=home,
                dep=away,
                ev_skor=h,
                dep_skor=a,
                tarafsiz_saha=bool(neutral),
                official_id=o["id"],
                round=o["round_label"],
            )
        )
    assert len(regular) == len(espn_rows) == 83
    verify = pd.DataFrame(regular)
    clock = pd.Timestamp("2026-12-08T13:47:00Z")
    accepted, seen = [], set()
    for f in files[1:5]:
        accepted.extend(
            _espn_month(
                json.loads((root / f).read_text(encoding="utf8")),
                2026,
                f[:6],
                clock,
                seen,
            )
        )
    assert {r["mac_id"] for r in accepted} == set(verify.mac_id)
    assert all(r["asama"] == "normal" for r in accepted)
    assert set(archived_regular).issubset(set(verify.mac_id))
    targets = verify.loc[~verify.mac_id.isin(archived_regular)].sort_values("tarih_utc")
    assert len(targets) == 46 and targets.tarih_utc.min() > year.tarih_utc.max()
    predictions = {}
    for group, history in {
        "existing_50": year,
        "phase_only_37": year.loc[year.mac_id.isin(archived_regular)],
        "rolling_83_regular": verify,
    }.items():
        values = []
        cols = [
            "mac_id",
            "lig",
            "sezon",
            "tarih_utc",
            "ev",
            "dep",
            "ev_skor",
            "dep_skor",
            "tarafsiz_saha",
        ]
        for day, fixtures in targets.groupby(targets.tarih_utc.dt.floor("D")):
            # Full UTC-day embargo; all fixtures in the scored day have masked outcomes.
            past = history.loc[history.tarih_utc < day - pd.Timedelta(days=1)]
            b = pd.concat(
                [
                    previous[cols].astype(
                        {"ev_skor": "float64", "dep_skor": "float64"}
                    ),
                    past[cols].astype({"ev_skor": "float64", "dep_skor": "float64"}),
                    fixtures[cols].assign(ev_skor=np.nan, dep_skor=np.nan),
                ],
                ignore_index=True,
            )
            p = (
                build_features(b.astype({"ev_skor": "float64", "dep_skor": "float64"}))
                .set_index("mac_id")
                .loc[fixtures.mac_id, "elo_p"]
            )
            values.extend(zip(p, fixtures.ev_skor > fixtures.dep_skor))
        p, y = np.asarray(values).T
        predictions[group] = dict(
            count=len(y),
            correct=int(((p >= 0.5) == y).sum()),
            accuracy=float(((p >= 0.5) == y).mean()),
            brier=float(((p - y) ** 2).mean()),
            log_loss=float((-y * np.log(p) - (1 - y) * np.log1p(-p)).mean()),
        )
    report = dict(
        archive_sha256=hashlib.sha256(base.read_bytes()).hexdigest(),
        counts=dict(
            archive=len(year),
            regular_present=len(archived_regular),
            official_espn_regular_finals=len(regular),
            regular_missing=len(targets),
        ),
        ineligible=sorted(excluded, key=lambda r: r["tip"]),
        missing=targets.assign(
            tarih_utc=targets.tarih_utc.map(lambda d: d.isoformat())
        ).to_dict("records"),
        source_hashes={
            f: hashlib.sha256((root / f).read_bytes()).hexdigest() for f in files
        },
        simulation=predictions,
    )
    return report


if __name__ == "__main__":
    args = parser.parse_args()
    print(
        json.dumps(
            audit(args.capture_directory, args.archive), indent=2, sort_keys=True
        )
    )
