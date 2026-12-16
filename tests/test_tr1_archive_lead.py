from types import SimpleNamespace

import pandas as pd
import pytest

from scripts import evaluate_tr1_archive_lead as replay


ROW = dict(event_id='old', league='TR1', season='2025-26', date='2026-03-22',
           home='a', away='b', home_goals=None, away_goals=None, status='unverified')
ENTRY = dict(event_id='old', date='2026-04-09', home='a', away='b', home_goals=0, away_goals=2)


def test_applies_rescheduled_final_without_mutating_source():
    source = pd.DataFrame([ROW.copy()])
    repaired = replay.apply_verified(source, [ENTRY])
    assert source.loc[0, 'status'] == 'unverified'
    assert repaired.loc[0, ['date', 'home_goals', 'away_goals', 'status']].tolist() == [
        '2026-04-09', 0, 2, 'final'
    ]


@pytest.mark.parametrize('changes', [
    {'event_id': 'other'}, {'away': 'c'}, {'home_goals': None},
    {'date': '2026-08-01'},
])
def test_refuses_bad_overlay(changes):
    with pytest.raises(ValueError):
        replay.apply_verified(pd.DataFrame([ROW]), [dict(ENTRY, **changes)])


def test_refuses_duplicates_and_existing_finals():
    with pytest.raises(ValueError, match='Duplicate'):
        replay.apply_verified(pd.DataFrame([ROW]), [ENTRY, ENTRY])
    with pytest.raises(ValueError, match='conflicts'):
        replay.apply_verified(pd.DataFrame([dict(ROW, status='final')]), [ENTRY])


def test_identical_targets_and_cutoff_for_both_arms(monkeypatch):
    target = dict(ROW, event_id='target', status='final', season='2026-27',
                  date='2026-08-15', home_goals=1, away_goals=0)
    source = pd.DataFrame([ROW, target])
    repaired = replay.apply_verified(source, [ENTRY])
    calls = []

    def fit(history, league, cutoff, variant):
        calls.append((history.loc[0, 'status'], league, cutoff, variant))
        return SimpleNamespace(predict=lambda home, away: (home, away))

    monkeypatch.setattr(replay, 'fit', fit)
    monkeypatch.setattr(replay, 'score', lambda p, h, a: dict(
        winner_correct=(p, h, a) == (('a', 'b'), 1, 0), brier=0.2, log_loss=0.4))
    assert replay.comparison(source, repaired, 7)['n'] == 1
    assert calls == [(state, 'TR1', '2026-08-08T00:00:00', replay.DEFAULT_VARIANT)
                     for state in ('unverified', 'final')]
