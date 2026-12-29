import pandas as pd
import pytest

from scripts.evaluate_football_domestic_cup_load import club, features, parse_cup


def test_cup_dates_and_cancelled(tmp_path):
    p=tmp_path/"cup.txt"
    p.write_text("# Matches  2\n  Fri Dec 31 2021\n    19:45  Arsenal FC    v Everton FC    0-0\n  Sat Jan 1 2022\n  A FC    v B AFC    [cancelled]\n",encoding="utf8")
    rows,cancelled=parse_cup(p,"2021-22",2)
    assert rows==[("2021-12-31","arsenal","everton")]
    assert cancelled==[("2022-01-01","a","b")]
    assert club("AFC Bournemouth")=="afc bournemouth"
    p.write_text(p.read_text(encoding="utf8").replace("Fri Dec 31","Thu Dec 31"),encoding="utf8")
    with pytest.raises(ValueError,match="weekday"):
        parse_cup(p,"2021-22",2)


def test_same_day_future_cups_do_not_affect_features():
    g=pd.DataFrame([dict(event_id="a",date="2024-01-01",home="team a fc",away="team b"),
        dict(event_id="b",date="2024-01-04",home="team a fc",away="team c")])
    source={"team a":[pd.Timestamp("2024-01-03"),pd.Timestamp("2024-01-04"),pd.Timestamp("2024-01-05")]}
    f=features(g,source).set_index("event_id")
    assert f.loc["a","cup_week_home"]==0
    assert f.loc["b","cup_three_home"]==f.loc["b","cup_week_home"]==1
    assert f.loc["b","league_rest_home"]==3


def test_full_report_serializes_without_numpy_scalars():
    import json
    from scripts.evaluate_football_domestic_cup_load import BASE_COLUMNS, CUP_COLUMNS, SEASONS, evaluate
    rows=[]
    for s in SEASONS:
        for i in range(12):
            row=dict(event_id=f"{s}-{i}",day=f"{s[:4]}-09-{i+1:02d}",league="EN1" if i<6 else "EN2",
                     season=s,y=i%3,base=[.42,.28,.30])
            row.update({k:float(i%4) for k in BASE_COLUMNS+CUP_COLUMNS})
            rows.append(row)
    report=evaluate(pd.DataFrame(rows))
    assert report["pooled"]["base"]["games"]==24
    assert isinstance(report["pooled"]["cup"]["correct"],int)
    json.dumps(report,allow_nan=False)
