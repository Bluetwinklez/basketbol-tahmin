import pandas as pd
import pytest

from scripts.audit_nba_staleness_replay import paired, replay


def archive():
    return pd.DataFrame(
        [
            ('opening', '2024-10-22 23:00Z', 'ATL', 'BOS', 110, 100),
            ('same_opening_day', '2024-10-23 02:30Z', 'MEM', 'SAS', 110, 100),
            ('recovered', '2024-11-29 23:59Z', 'ATL', 'BOS', 100, 110),
            ('embargo', '2024-11-30 00:00Z', 'ATL', 'BOS', 10, 195),
            ('test_first', '2024-12-01 00:00Z', 'ATL', 'BOS', 100, 110),
            ('test_last', '2024-12-07 23:59Z', 'ATL', 'BOS', 100, 110),
            ('future', '2024-12-08 00:00Z', 'ATL', 'BOS', 10, 195),
        ], columns=['mac_id', 'tarih_utc', 'ev', 'dep', 'ev_skor', 'dep_skor'],
    ).assign(tarih_utc=lambda a: pd.to_datetime(a.tarih_utc, utc=True), lig='NBA',
             sezon='2024-25', asama='normal', tarafsiz_saha=False)


def test_replay_uses_only_prior_results_on_matched_december_games():
    frame = archive()
    results, counts = replay(frame, 2024)
    assert results.index.tolist() == ['test_first', 'test_last']
    assert counts == dict(old_current_season=2, fresh_current_season=3)
    assert results.baseline.nunique() == results.fresh.nunique() == 1
    assert (results.fresh < results.baseline).all()
    changed = frame.copy()
    changed.loc[changed.mac_id.isin(['embargo', 'test_first', 'test_last', 'future']), 'ev_skor'] = 199
    modified, _ = replay(changed.sample(frac=1, random_state=0), 2024)
    pd.testing.assert_frame_equal(results.drop(columns='home_win'), modified.drop(columns='home_win'))
    assert not modified.home_win.equals(results.home_win)


def test_paired_metrics_keep_sample_denominator_and_probability_direction():
    frame = pd.DataFrame(dict(
        baseline=[.7, .65], fresh=[.4, .8], home_win=[0, 1],
        day=pd.to_datetime(['2024-12-01', '2024-12-03'], utc=True),
    ))
    stats = paired(frame)
    assert stats['games'] == 2
    assert stats['correct_flips'] == 1
    assert stats['wrong_flips'] == 0
    assert stats['baseline']['accuracy'] == .5
    assert stats['fresh']['accuracy'] == 1
    assert stats['baseline']['brier'] == pytest.approx((.7**2 + .35**2) / 2)
    assert stats['fresh_minus_baseline']['log_loss'] < 0


def test_replay_rejects_nonunique_inputs():
    frame = archive()
    with pytest.raises(ValueError, match='duplicate'):
        replay(pd.concat([frame, frame.iloc[[1]]]), 2024)
