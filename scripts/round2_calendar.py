"""Observe available rest evidence at a separate pregame cutoff."""

from pathlib import Path

import pandas as pd

from scripts.round2_sources import now, read, write


def observe(repo, out, predictions, source, revision):
    calendar = read(out / "sources" / source, {})["games"]
    euro = pd.read_parquet(repo / "data/recent/E.parquet")
    observed = []
    for event, prediction in predictions.items():
        if prediction["league"] != "E":
            continue
        clock = now()
        folder = out / "calendar-observations" / event
        path = folder / (
            clock.strftime("%Y%m%d") + "-" + revision[:12] + "-" + source + ".json"
        )
        start = pd.Timestamp(prediction["kickoff"])
        if not path.exists() and clock < start:
            sides = []
            for side in ("home", "away"):
                team = prediction[side]
                games = euro[
                    ((euro.ev == team) | (euro.dep == team))
                    & (euro.ev_skor > 0)
                    & (euro.dep_skor > 0)
                    & (euro.captured_at_utc <= clock)
                    & (euro.tarih_utc < clock.normalize())
                ]
                days = [g.normalize() for g in games.tarih_utc]
                external = []
                for key, row in calendar.items():
                    played = pd.Timestamp(row["played"])
                    if team not in row["clubs"] or played >= clock.normalize():
                        continue
                    external.append(key)
                    if row["precision"] == "timestamp":
                        days.append(played.normalize())
                # A verified game yesterday pins the last eligible UTC day even under partial coverage.
                latest = max(days, default=None)
                sides.append(
                    dict(
                        team=team,
                        last_verified_day=str(latest.date()) if latest else None,
                        external_events=external,
                        exact=latest == start.normalize() - pd.Timedelta(days=1),
                    )
                )
            stamp = now()
            if stamp < start:
                write(
                    path,
                    dict(
                        event_id=event,
                        source_revision=revision,
                        snapshot=source,
                        observed_utc=stamp.isoformat(),
                        kickoff=start.isoformat(),
                        sides=sides,
                        both_exact=all(s["exact"] for s in sides),
                    ),
                )
        samples = [read(p, {}) for p in folder.glob("*.json")]
        if samples:
            observed.append(max(samples, key=lambda r: r["observed_utc"]))
    return dict(
        observed=len(observed),
        both_exact=sum(r["both_exact"] for r in observed),
        source_scope=["EuroLeague", "ABA", "TR_BSL"],
        complete_club_cup_inventory=False,
    )
