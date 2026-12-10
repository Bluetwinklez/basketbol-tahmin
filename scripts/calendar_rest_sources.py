"""Recover first archived sightings of scored domestic games at a pinned Git revision."""

from concurrent.futures import ThreadPoolExecutor
from collections import defaultdict
import hashlib
import base64
import io
import json
from pathlib import Path
import subprocess
import sys

import pandas as pd

BASE = "6473e84bb265ed6c008d9d0d31f34b9a8c8fffb7"
REPO = "Bluetwinklez/basketbol-tahmin"
ALIAS = {
    "ABA_CZV": "RED",
    "ABA_DUB": "DUB",
    "ABA_PAR": "PAR",
    "TR_BSL_1": "IST",
    "TR_BSL_4": "ULK",
    "TR_BSL_9": "BES",
}


def build(out):
    out.mkdir(parents=True, exist_ok=True)
    cache = out / "parquet-cache"
    cache.mkdir(exist_ok=True)
    jobs = []
    for league in ("ABA", "TR_BSL"):
        rel = f"data/competitions/{league}.parquet"
        history = json.loads(
            subprocess.check_output(
                [
                    "gh",
                    "api",
                    "--paginate",
                    "--slurp",
                    f"repos/{REPO}/commits?sha={BASE}&path={rel}&per_page=100",
                ]
            )
        )
        for page in history:
            jobs.extend(
                (league, rel, r["sha"], r["commit"]["committer"]["date"]) for r in page
            )

    def collect(job):
        league, rel, sha, published = job
        path = cache / f"{league}-{sha}.parquet"
        if not path.exists():
            envelope = json.loads(
                subprocess.check_output(
                    ["gh", "api", f"repos/{REPO}/contents/{rel}?ref={sha}"]
                )
            )
            raw = base64.b64decode(envelope["content"])
            if len(raw) != envelope["size"]:
                raise ValueError(f"Incomplete GitHub blob: {sha} {rel}")
            pd.read_parquet(io.BytesIO(raw))
            path.write_bytes(raw)
        raw = path.read_bytes()
        df = pd.read_parquet(io.BytesIO(raw))
        keep = df.ev.isin(ALIAS) | df.dep.isin(ALIAS)
        df = df.loc[
            keep & (df.sezon >= "2022-23") & (df.ev_skor > 0) & (df.dep_skor > 0)
        ]
        if "status" in df:
            df = df.loc[df.status == "final"]
        result = []
        for g in df.itertuples():
            captured = pd.Timestamp(g.captured_at_utc).tz_convert("UTC")
            played = pd.Timestamp(g.tarih_utc).tz_convert("UTC")
            if captured < played or g.ev_skor == g.dep_skor:
                continue
            result.append(
                dict(
                    id=g.mac_id,
                    league=league,
                    season=g.sezon,
                    at=played.isoformat(),
                    precision=g.date_precision,
                    home=g.ev,
                    away=g.dep,
                    home_name=g.home_name,
                    away_name=g.away_name,
                    score=[int(g.ev_skor), int(g.dep_skor)],
                    url=g.source_url,
                    capture=captured.isoformat(),
                    commit=sha,
                    committed=published,
                )
            )
        return dict(
            league=league, commit=sha, path=rel, sha256=hashlib.sha256(raw).hexdigest()
        ), result

    obs = defaultdict(list)
    files = []
    with ThreadPoolExecutor(max_workers=5) as pool:
        for entry, rows in pool.map(collect, jobs):
            files.append(entry)
            for r in rows:
                obs[r["id"]].append(r)
    calendar = []
    conflicts = []
    for key, versions in sorted(obs.items()):
        facts = {(r["at"], r["home"], r["away"], tuple(r["score"])) for r in versions}
        if len(facts) != 1:
            conflicts.append(dict(event_id=key, versions=versions))
            continue
        # Earliest actual collector capture for the same final, and first Git publication separately.
        r = min(versions, key=lambda v: (v["capture"], v["committed"])).copy()
        r["first_git_publication"] = min(v["committed"] for v in versions)
        calendar.append(r)
    for name, data in (
        ("calendar.json", calendar),
        ("history-files.json", files),
        ("calendar-conflicts.json", conflicts),
    ):
        (out / name).write_text(
            json.dumps(data, ensure_ascii=False, indent=1), encoding="utf8"
        )
    print(
        len(files),
        "snapshots",
        len(calendar),
        "scored games",
        len(conflicts),
        "conflicts",
    )


if __name__ == "__main__":
    build(Path(sys.argv[1]))
