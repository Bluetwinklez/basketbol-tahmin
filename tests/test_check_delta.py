import json

import pytest

from bbtahmin import daily
from bbtahmin.check_delta import SPEC, CheckReader, compact, difference
from scripts.run_shadow_ci import run_and_compact


def report(minute, *, settled=0, games=60):
    stamp = f"2026-12-22T10:{minute:02}:00+00:00"
    return dict(
        spec="daily-research-v1", checked_at_utc=stamp, sources={"NBA": {"status": "refreshed"}},
        upcoming=[dict(fixture=dict(league="NBA", event_id=str(i), captured_at=stamp), prediction=dict(p=i / 7, text="x" * 2000))
                  for i in range(settled, games)],
        settlements=[dict(record=f"f/{i}.json", forecast_sha256=str(i), checked_at_utc=stamp, note="n" * 300, games=[
            dict(event_id=str(i), status="final" if i < settled else "pending", captured_at=stamp)])
            for i in range(games)])


def saved(folder):
    return [json.loads(p.read_text(encoding="utf8")) for p in sorted(folder.glob("check_*.json"))]


def test_repeat_run_is_small_and_reads_back_exactly(tmp_path):
    reports = [report(0), report(1), report(2, settled=3)]
    for i, item in enumerate(reports):
        daily.write_check(tmp_path, f"2026010{i}", item)
    paths = sorted(tmp_path.glob("check_*.json"))
    full, second, third = saved(tmp_path)
    assert full == reports[0]
    # Both point at the full check, never at each other.
    assert [second["spec"], third["spec"], second["base"], third["base"]] == [SPEC, SPEC, paths[0].name, paths[0].name]
    assert paths[1].stat().st_size < paths[0].stat().st_size / 4
    reader = CheckReader()
    assert [json.dumps(reader.read(p)) for p in paths] == [json.dumps(r) for r in reports]
    # Readers that only need freshness can use the small file directly.
    assert second["checked_at_utc"] == reports[1]["checked_at_utc"] and second["sources"] == reports[1]["sources"]
    assert set(daily.recorded_finals(tmp_path)) == {(str(i), str(i)) for i in range(3)}


def test_large_change_or_damaged_base_writes_a_full_check(tmp_path):
    daily.write_check(tmp_path, "1", report(0))
    daily.write_check(tmp_path, "2", report(1, settled=59, games=120))
    assert saved(tmp_path)[1]["spec"] == "daily-research-v1"
    (tmp_path / "check_3.json").write_text("{", encoding="utf8")
    assert difference(tmp_path / "check_3.json", report(2)) is None


@pytest.mark.parametrize("old,new", [
    (dict(a=1, b=[1, 2]), dict(a=1.0, b=[2, 1, 1])), (dict(a=True), dict(a=1)), (dict(a=[1]), dict(a=[])),
    (dict(a=None, b=1), dict(b=None)), (dict(a=[dict(event_id=1), dict(event_id=1)]), dict(a=[dict(event_id=1, x=[])])),
    (dict(a={"=": 1}), dict(a={"=": 2, "set": {}})), (dict(a=[]), dict(a={})),
])
def test_small_changes_round_trip(tmp_path, monkeypatch, old, new):
    monkeypatch.setattr("bbtahmin.check_delta.MAX_SHARE", 100)
    (tmp_path / "a.json").write_text(json.dumps(old), encoding="utf8")
    text = difference(tmp_path / "a.json", new)
    (tmp_path / "b.json").write_text(text, encoding="utf8")
    assert json.dumps(CheckReader().read(tmp_path / "b.json")) == json.dumps(new)


def test_changed_or_outside_base_is_refused(tmp_path):
    daily.write_check(tmp_path, "1", report(0))
    daily.write_check(tmp_path, "2", report(1))
    (tmp_path / "check_1.json").write_text(json.dumps(report(5)), encoding="utf8")
    with pytest.raises(ValueError, match="not the full check"):
        CheckReader().read(tmp_path / "check_2.json")
    (tmp_path / "check_3.json").write_text(json.dumps(dict(spec=SPEC, base="../x.json")), encoding="utf8")
    with pytest.raises(ValueError, match="same folder"):
        CheckReader().read(tmp_path / "check_3.json")


def test_shadow_wrapper_compacts_only_the_new_check(tmp_path, monkeypatch, capsys):
    checks = tmp_path / "checks"
    checks.mkdir()
    first = json.dumps(report(0), indent=2)
    (checks / "1.json").write_text(first, encoding="utf8")

    def cycle(name, item):
        def run(root):
            (root / "checks" / name).write_text(json.dumps(item, indent=2), encoding="utf8")
            return item
        return run

    assert run_and_compact(cycle("2.json", report(1)), tmp_path) == report(1)
    assert (checks / "1.json").read_text(encoding="utf8") == first
    assert json.loads((checks / "2.json").read_text(encoding="utf8"))["base"] == "1.json"
    assert CheckReader().read(checks / "2.json") == report(1)

    def broken(*args):
        raise OSError("disk")

    monkeypatch.setattr("bbtahmin.check_delta.compact", broken)
    run_and_compact(cycle("3.json", report(2)), tmp_path)
    assert json.loads((checks / "3.json").read_text(encoding="utf8")) == report(2)
    assert "kept in full" in capsys.readouterr().out
    assert compact is not broken
