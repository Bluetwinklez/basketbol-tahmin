import pandas as pd
from scripts.evaluate_nba_lagged_overtime import lagged_features, burden


def data():
    games = pd.DataFrame([
        dict(mac_id='1',sezon='2025-26',tarih_utc='2025-11-01T01:00:00Z',ev='A',dep='B',ev_skor=120,dep_skor=115,uzatma=True),
        dict(mac_id='2',sezon='2025-26',tarih_utc='2025-11-01T02:00:00Z',ev='C',dep='D',ev_skor=110,dep_skor=100,uzatma=False),
        dict(mac_id='3',sezon='2025-26',tarih_utc='2025-11-02T01:00:00Z',ev='A',dep='C',ev_skor=115,dep_skor=100,uzatma=True),
        dict(mac_id='4',sezon='2025-26',tarih_utc='2025-11-02T02:00:00Z',ev='B',dep='D',ev_skor=110,dep_skor=100,uzatma=False)
    ])
    games.tarih_utc = pd.to_datetime(games.tarih_utc,utc=True)
    c=games[['mac_id','tarih_utc']].rename(columns={'tarih_utc':'date'})
    c['status_period']=[5,4,7,4]
    return games,c


def test_prior_only_and_exact_unknown():
    games,c=data()
    f=lagged_features(games,c).set_index('mac_id')
    assert f.ot_known.tolist()==[0.,0.,1.,1.]
    assert f.loc['3','ot_workload_diff']==5.
    assert f.loc['4','ot_workload_diff']==5.
    c.loc[c.mac_id=='3','status_period']=4  # impossible target period: does not affect this day
    assert lagged_features(games,c).equals(f.reset_index())
    c.loc[c.mac_id=='2','status_period']=3
    assert lagged_features(games,c).set_index('mac_id').loc['3','ot_known']==0.


def test_decay_and_window():
    t=pd.Timestamp('2025-11-10T01:00:00Z')
    assert burden([(pd.Timestamp('2025-11-09T00:00:00Z'),5.)],t)==5.
    assert burden([(pd.Timestamp('2025-11-07T00:00:00Z'),10.)],t)==5.
    assert burden([(pd.Timestamp('2025-11-02T00:00:00Z'),None)],t)==0.
    assert burden([(pd.Timestamp('2025-11-09T00:00:00Z'),None)],t) is None
