from collections import Counter
import gzip
import json
import numpy as np
from scripts.agent3_shots import OUT, BASE, lines, read, digest

def loadrows(name):
    return list(map(json.loads,(OUT/name).read_text(encoding="utf8").splitlines()))

def test_direction_invariants():
    from scripts.agent3_shots import candidate,signal
    p=[.47,.26,.27]
    assert candidate(p,0,2)==candidate(p,1,None)==p
    q=candidate(p,.3,1)
    assert q[1]==p[1] and q[0]>p[0] and abs(sum(q)-1)<1e-12
    prior=[("2024-01-01",2)]*4+[("2024-01-02",100)]
    assert signal(prior,"2024-01-02")== (8/12,4)

def test_paired_evidence():
    ids=lambda rows:[(r["league"],r["event_id"]) for r in rows]
    forecasts=loadrows("predictions.jsonl")
    selected=[r for r in loadrows("fixtures.jsonl") if not r.get("reason")]
    assert ids(selected)==ids(forecasts)==ids(loadrows("finals.jsonl"))
    assert len(set(ids(selected)))==len(selected)
    for r in forecasts:
        assert abs(sum(r["q"])-1)<1e-12 and r["p"][1]==r["q"][1]
        assert r["training_day"]<=r["cutoff_utc"][:10]<r["day"]
        assert r["majority_pick"]==(r["majority"]>=.5)
        if r["x"] is None: assert r["p"]==r["q"]
