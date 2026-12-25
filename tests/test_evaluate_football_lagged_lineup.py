import pandas as pd
from scripts.evaluate_football_lagged_lineup import features, prior_lineup, team_key


def test_lineup_is_strictly_lagged_and_missing_context_unknown():
    players=frozenset(range(11))
    other=frozenset(range(1,12))
    games=pd.DataFrame([dict(event_id=str(i),league='EN1',date=f'2017-09-{i+1:02}',home='a',away='b',
                            home_goals=1,away_goals=0) for i in range(5)])
    source={str(i):{'home':(players,1),'away':(other,1)} for i in range(5)}
    baseline=features(games,source).set_index('event_id')
    assert baseline.known.tolist()==[False,False,False,True,True]
    changed=dict(source, **{'3':{'home':(other,2),'away':None},'4':{}})
    after=features(games,changed).set_index('event_id')
    pd.testing.assert_series_equal(baseline.loc['3'],after.loc['3'])
    assert not after.loc['4','known']
    assert prior_lineup([(players,1),(other,2),(players,2)])==(20/22,1.)
    assert prior_lineup([(players,1),None,(players,1)]) is None


def test_explicit_team_aliases():
    assert team_key(r'Bayern M\u00fcnchen','DE1')=='bayern munchen'
    assert team_key('Internazionale','IT1')=='inter'
