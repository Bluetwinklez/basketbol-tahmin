import pandas as pd
import pytest

from scripts.evaluate_bsl_surprise_form import feature_frame, split


def synthetic():
    return pd.DataFrame(dict(
        lig=['TR_BSL'] * 4, sezon=['2024-25'] * 3 + ['2025-26'],
        mac_id=['a', 'b', 'c', 'd'], ev=['A'] * 4, dep=['B'] * 4,
        tarih_utc=pd.to_datetime(['2025-01-01T12:00Z', '2025-01-01T16:00Z',
                                  '2025-01-02T12:00Z', '2025-10-01T12:00Z'], utc=True),
        ev_skor=[90, 90, 80, 70], dep_skor=[80, 80, 70, 60], tarafsiz_saha=[True] * 4,
    ))


def test_surprise_uses_only_prior_days_and_resets_at_season_boundary():
    games = synthetic()
    full = feature_frame(games).set_index('mac_id')
    assert full.surprise_diff.tolist() == pytest.approx([0, 0, 0.4, 0])
    flipped = games.copy()
    flipped.loc[0, 'ev_skor'] = 60
    changed = feature_frame(flipped).set_index('mac_id')
    assert changed.loc['b', 'surprise_diff'] == 0
    assert changed.loc['c', 'surprise_diff'] == pytest.approx(0)
    pd.testing.assert_series_equal(feature_frame(games.iloc[:3]).set_index('mac_id').surprise_diff,
                                   full.surprise_diff.iloc[:3])


def test_split_rejects_prior_season_on_same_day_as_test():
    frame = pd.DataFrame(dict(
        sezon=['2022-23', '2023-24', '2024-25'], y=[0, 1, 0],
        day=pd.to_datetime(['2023-05-01', '2024-06-01', '2024-06-01'], utc=True),
    ))
    with pytest.raises(ValueError, match='nonoverlapping'):
        split(frame, '2024-25')
    frame.loc[1, 'day'] -= pd.Timedelta(days=1)
    train, test = split(frame, '2024-25')
    assert len(train) == 2 and len(test) == 1
