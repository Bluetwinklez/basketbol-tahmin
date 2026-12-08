import pandas as pd
import pytest

from scripts.audit_nba_cup_history import paired, verified_finals


def game(key, tip, hs, aps, neutral=False):
    return dict(mac_id=key, lig='NBA', sezon='2023-24', tarih_utc=pd.Timestamp(tip),
                ev='LAL', dep='IND', ev_skor=hs, dep_skor=aps, tarafsiz_saha=neutral)


def test_paired_elo_withholds_same_day_and_future_results():
    before = game('before', '2023-12-09T01:00Z', 100, 90)
    cup = game('cup', '2023-12-10T01:00Z', 99, 110, True)
    same_day = game('same', '2023-12-10T23:00Z', 100, 90)
    after = game('after', '2023-12-11T01:00Z', 100, 90)
    future = game('future', '2023-12-12T01:00Z', 100, 90)
    games = pd.DataFrame([future, cup, before, after, same_day])
    ids = ['before', 'same', 'after']
    result = paired(games, ids, {'cup'})
    assert result.index.tolist() == ids
    assert result.loc['before', 'full'] == result.loc['before', 'without']
    assert result.loc['same', 'full'] == result.loc['same', 'without']
    assert result.loc['after', 'full'] < result.loc['after', 'without']
    games.loc[games.mac_id.eq('future'), 'ev_skor'] = 60
    pd.testing.assert_frame_equal(result, paired(games, ids, {'cup'}))
    with pytest.raises(ValueError, match='cannot enter'):
        paired(games, ['cup'], {'cup'})


def test_cup_identity_requires_matching_context_and_result():
    tip = '2023-12-10T01:00Z'
    games = pd.DataFrame([game('cup', tip, 99, 110, True)])
    meta = pd.DataFrame([dict(game_id=123, mac_id='cup', date=tip, season_type=2,
                              neutral_site=True)])
    manifest = ((123, 'cup', '2023-24', tip, 'LAL', 'IND', 99, 110),)
    assert verified_finals(games, meta, manifest) == {'cup'}
    with pytest.raises(ValueError, match='ambiguous'):
        verified_finals(games, pd.concat([meta, meta]), manifest)
    with pytest.raises(ValueError, match='Conflicting'):
        verified_finals(games.assign(ev_skor=100), meta, manifest)
    with pytest.raises(ValueError, match='Conflicting'):
        verified_finals(games, meta.assign(neutral_site=False), manifest)
