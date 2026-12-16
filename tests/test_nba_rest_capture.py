from datetime import UTC, date, datetime
import math

import pandas as pd
import pytest

from scripts import record_nba_rest_shadow as capture

CUTOFF = datetime(2026, 12, 14, 22, 47, tzinfo=UTC)


def event(i, tip='2026-12-15T00:00:00Z', home='CHO', away='TOR'):
    return dict(nba_id=str(i), espn_id=str(i+100), tip=tip, home=home, away=away)


def frames():
    row = capture.game_row(event(1, '2025-10-20T00:00:00Z'), 111, 105)
    archive = pd.DataFrame([dict(row, sezon='2025-26')])
    current = pd.DataFrame([capture.game_row(event(2, '2026-12-13T20:00:00Z'), 110, 105)])
    candidates = [dict(event=event(3), short_rest_side='away', verified_priors={}),
                  dict(event=event(4, '2026-12-15T01:00:00Z', home='TOR', away='CHO'),
                       short_rest_side='home', verified_priors={})]
    return archive, current, candidates


def test_same_elo_baseline_signed_frozen_coefficient():
    predictions = capture.forecast(*frames(), CUTOFF)
    assert len(predictions) == 2
    for x, sign in zip(predictions, [1, -1], strict=True):
        ratio = lambda p: p / (1 - p)  # noqa: E731
        p, q = x['home_p_baseline'], x['home_p_rest']
        assert math.log(ratio(q) / ratio(p)) == pytest.approx(sign * capture.OFFSET)
        assert (q > p) == (sign == 1)


def test_prospective_comparison_does_not_read_archived_current_season_target_result():
    old, current, targets = frames()
    a = capture.forecast(old, current, targets, CUTOFF)
    forbidden = pd.DataFrame([capture.game_row(targets[0]['event'], 12, 222)])
    b = capture.forecast(pd.concat([old, forbidden]), current, targets, CUTOFF)
    assert a == b


@pytest.mark.parametrize('when', ['2026-12-14T22:47:00Z', '2026-12-15T00:00:00Z'])
def test_reject_runtime_history_at_or_after_cutoff(when):
    old, current, targets = frames()
    current.loc[0, 'tarih_utc'] = pd.Timestamp(when)
    with pytest.raises(ValueError, match='overlaps cutoff'):
        capture.forecast(old, current, targets, CUTOFF)


def test_target_start_cannot_pass_during_capture():
    old, current, targets = frames()
    with pytest.raises(ValueError, match='strictly after'):
        capture.forecast(old, current, targets, capture.instant(targets[0]['event']['tip']))


def test_no_partial_or_conflicting_results(monkeypatch):
    n = dict(gameStatus=3, homeTeam={'score': 99}, awayTeam={'score': 95})
    e = dict(status={'type': {'name': 'STATUS_FINAL', 'completed': True}},
             competitors=[{'homeAway': 'home', 'score': '99'}, {'homeAway': 'away', 'score': '95'}])
    game = dict(event(1, '2026-12-13T20:00:00Z'), regular=True, neutral=False)
    board = dict(joined=[game], sources=[], nba={'1': n}, espn={'101': e}, captures=[CUTOFF, CUTOFF])
    monkeypatch.setattr(capture, 'get_board', lambda *_: board)
    day = date(2026, 12, 13)
    finals, _ = capture.season_results(None, day, CUTOFF, opening=day)
    assert finals.ev_skor.tolist() == [99]
    e['competitors'][1]['score'] = '94'
    with pytest.raises(ValueError, match='scores disagree'):
        capture.season_results(None, day, CUTOFF, opening=day)
    n['gameStatus'] = 2
    with pytest.raises(ValueError, match='Incomplete earlier'):
        capture.season_results(None, day, CUTOFF, opening=day)
