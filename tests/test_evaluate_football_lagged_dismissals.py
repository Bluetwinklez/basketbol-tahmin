from scripts.evaluate_football_lagged_dismissals import dismissal_exposure, features
import pandas as pd


def test_dismissal_exposure_only_entered_players():
    f=dict(lineup=[dict(playerId=i,redCards='30' if i==1 else '0') for i in range(1,12)],
           bench=[dict(playerId=12,redCards='70'),dict(playerId=13,redCards='20')],
           substitutions=[dict(playerIn=12,playerOut=2,minute=60)])
    assert dismissal_exposure(f)==80/90
    f['substitutions'][0]['minute']=80
    assert dismissal_exposure(f) is None
    f['substitutions']=[dict(playerIn=12,playerOut=1,minute=20)]
    assert dismissal_exposure(f)==20/90


def test_no_target_or_same_day_dismissals():
    games=pd.DataFrame([dict(date=f'2017-09-{i:02}',event_id=str(i),league='EN1',home='a',away='b',home_goals=1,away_goals=0) for i in range(1,5)])
    source={str(i):dict(home=1.,away=-1.) for i in range(1,5)}
    source['4']=dict(home=99.,away=-99.)
    f=features(games,source)
    assert f.known.tolist()==[False,False,False,True]
    assert f.iloc[-1].dismissal_net_home==1.
    assert f.iloc[-1].dismissal_net_away==-1.
    source['2']['home']=None
    assert not features(games,source).iloc[-1].known
