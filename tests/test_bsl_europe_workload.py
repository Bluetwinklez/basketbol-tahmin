import json

import numpy as np
import pandas as pd
import pytest

from scripts import evaluate_bsl_europe_workload as study


def european_game(id='E2024_1'):
    return dict(identifier=id, played=True, utcDate='2024-10-10T19:00Z',
                local=dict(score=84, club=dict(code='ULK')),
                road=dict(score=73, club=dict(code='IST')))


def test_parse_official_game_both_known_clubs_and_check_completeness(tmp_path):
    path = tmp_path/'season.json'
    row = european_game()
    path.write_text(json.dumps(dict(total=1, data=[row])))
    parsed = study.normalize_source(path, 'E', 2024)
    assert parsed['events'] == [['E2024_1', '2024-10-10T19:00:00+00:00', ['TR_BSL_1', 'TR_BSL_4']]]
    assert parsed['raw_sha256'] == study.sha(path)
    for total, data in [(2,[row]), (2,[row,row]), (1,[european_game('E2025_1')]),
                        (1,[dict(row, played=False)]), (1,[dict(row, utcDate='2024-10-10T19:00')])]:
        path.write_text(json.dumps(dict(total=total, data=data)))
        with pytest.raises(ValueError):
            study.normalize_source(path, 'E', 2024)


def test_workload_excludes_cutoff_recent_same_day_and_future_events():
    frame = pd.DataFrame(dict(tarih_utc=[pd.Timestamp('2024-10-10T18:00Z')], ev=['H'], dep=['A']))
    events = [
        ('too-old','2024-10-02T23:59Z',['H']),
        ('earliest','2024-10-03T00:00Z',['H']),
        ('valid','2024-10-09T17:59Z',['H','A']),
        ('at-guard','2024-10-09T18:00Z',['A']),
        ('later','2024-10-10T00:00Z',['A']),
        ('future','2024-10-11T00:00Z',['A']),
    ]
    np.testing.assert_array_equal(study.workload(frame, events), [[2,1]])
    np.testing.assert_array_equal(study.workload(frame, events[:3]), study.workload(frame, events))
    with pytest.raises(ValueError, match='Invalid workload event'):
        study.workload(frame, events + [events[0]])


def test_brier_binary_convention_and_paired_delta():
    frame = pd.DataFrame(dict(day=['2026-01-01']*2, home_win=[1,0], domestic=[.6,.4], with_europe=[.8,.2]))
    report = study.paired_metrics(frame)
    assert report['matches']==2 and report['days']==1
    assert report['metrics']['brier']['domestic'] == pytest.approx(.16)
    assert report['metrics']['brier']['delta'] == pytest.approx(-.12)
    assert report['metrics']['accuracy']['delta'] == 0
