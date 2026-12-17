import numpy as np
import pandas as pd
import pytest
from threadpoolctl import threadpool_limits

from bbtahmin.asia_model import fit_fold
from bbtahmin.ozellik import build_features
from bbtahmin.regional_model import load
from scripts.evaluate_regional_calibration import evaluate


@pytest.fixture(scope='module')
def games():
    return load('TR_BSL').query("'2021-22' <= sezon <= '2024-25'").reset_index(drop=True)


def test_challenger_cannot_change_default_probability_outputs(games):
    season='2024-25'
    x=build_features(games)
    with threadpool_limits(limits=1):
        old,_,_,old_info=fit_fold(games,x,season)
        new,_,_,new_info=fit_fold(games,x,season,calibration_challenger=True)
    assert set(new)-set(old)=={'calibrated_ensemble'}
    assert new_info['selected']==old_info['selected']
    assert new_info['challenger']['calibration_end_utc_exclusive']==new_info['selection_window_start_utc']
    for variant in old:
        np.testing.assert_array_equal(old[variant],new[variant])
    p=new['calibrated_ensemble']
    assert np.isfinite(p).all() and ((p>0)&(p<1)).all()


def test_current_day_scores_do_not_change_that_days_predictions(games):
    season='2024-25'
    copied=games.copy()
    in_target=games.sezon==season
    first=games.loc[in_target,'tarih_utc'].min().floor('D')
    day=games.tarih_utc.dt.floor('D')==first
    copied.loc[day,'ev_skor']=220
    copied.loc[day,'dep_skor']=27
    with threadpool_limits(limits=1):
        original,_,_,_=fit_fold(games,build_features(games),season,calibration_challenger=True)
        changed,_,_,_=fit_fold(copied,build_features(copied),season,calibration_challenger=True)
    mask=day.loc[in_target].to_numpy()
    np.testing.assert_array_equal(original['calibrated_ensemble'][mask],changed['calibrated_ensemble'][mask])


def test_backtest_refuses_overlapping_training_and_test_dates(games):
    copied=games.copy()
    test_first=games.loc[games.sezon=='2024-25','tarih_utc'].min()
    copied.loc[copied.index[0],'tarih_utc']=test_first
    with pytest.raises(ValueError,match='overlap'):
        evaluate('TR_BSL',copied,['2024-25'])
