"""Recount #109 paired double-chance outcomes and write audit metadata."""
import json
from collections import Counter
from pathlib import Path
import numpy as np
from scripts.agent3_shots import BASE, OUT, digest, lines, read

def run():
    outcomes={(r["league"],r["event_id"]):int(np.sign(r["score"][1]-r["score"][0]))+1 for r in lines(BASE/"finals.jsonl.gz")}
    pairs={}
    for row in lines(BASE/"predictions.jsonl.gz"):
        key=(row["league"],row["event_id"])
        top=sorted(np.argsort(-np.array(row["probabilities"]),kind="stable")[:2])
        pick="".join("1X2"[i] for i in top)
        pairs.setdefault(key,{})[row["variant"]]=(pick,outcomes[key] in top)
    variants={}
    for name in next(iter(pairs.values())):
        dist=Counter(v[name][0] for v in pairs.values())
        correct=Counter(v[name][0] for v in pairs.values() if v[name][1])
        variants[name]=dict(selected=dist,correct=correct,total=sum(correct.values()))
    key=next(k for k in variants if k!="reference")
    result=dict(n=len(pairs),variants=variants,always_1X=sum(y!=2 for y in outcomes.values()),
        fixed=sum(not v["reference"][1] and v[key][1] for v in pairs.values()),
        broken=sum(v["reference"][1] and not v[key][1] for v in pairs.values()),
        forward=read(OUT/"summary.json")["forward_dc"])
    (OUT/"double-chance.json").write_text(json.dumps(result,indent=2))
    files=[*BASE.glob("*.gz"),*Path("data/football").glob("EN[12]*gz"),*Path("data/football/licensed_overlays").glob("EN[12]*gz"),
        Path("data/football_ledger/latest.json"),Path("data/football_fixture_checks/settlement_finals.json"),
        *Path("data/football_ledger/forecasts").glob("*.json"),*Path(".runtime/fd").glob("*.csv")]
    (OUT/"inputs.json").write_text(json.dumps({p.as_posix():digest(p) for p in sorted(files)},indent=2))
    print(result)

if __name__=="__main__":
    run()
