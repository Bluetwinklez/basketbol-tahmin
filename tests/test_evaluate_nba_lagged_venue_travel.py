import pandas as pd
from scripts.evaluate_nba_lagged_venue_travel import lagged_features, leg, location


def test_timezone_shift_and_same_instant_dst():
    phx=location('Phoenix','AZ')
    ny=location('New York','NY')
    t=pd.Timestamp('2026-06-10T23:00Z')
    assert leg((t-pd.Timedelta(days=1),phx),ny,t)==(1.,3.,0.)
    assert leg((t-pd.Timedelta(days=1),ny),phx,t)==(1.,0.,3.)
    assert leg((t-pd.Timedelta(days=1),ny),ny,t)==(0.,0.,0.)
    assert leg((t-pd.Timedelta(days=8),ny),phx,t)==(0.,0.,0.)
    assert leg((t-pd.Timedelta(days=1),None),phx,t) is None


def test_no_same_day_results_or_unknown_previous_venue():
    games=pd.DataFrame([
        dict(mac_id='a',sezon='2025-26',tarih_utc=pd.Timestamp('2026-01-01T02:00Z'),ev='H',dep='X',ev_skor=100,dep_skor=90),
        dict(mac_id='b',sezon='2025-26',tarih_utc=pd.Timestamp('2026-01-01T03:00Z'),ev='A',dep='Y',ev_skor=100,dep_skor=90),
        dict(mac_id='c',sezon='2025-26',tarih_utc=pd.Timestamp('2026-01-02T01:00Z'),ev='H',dep='A',ev_skor=100,dep_skor=90),
    ])
    ctx=pd.DataFrame([('a','New York','NY'),('b','Phoenix','AZ'),('c','New York','NY')],
                     columns=['mac_id','venue_address_city','venue_address_state'])
    base=lagged_features(games,ctx).set_index('mac_id')
    assert base.travel_known.tolist()==[0.,0.,1.]
    assert base.loc['c','east_shift_diff']==-2.
    changed=games.copy()
    changed.loc[2,['ev_skor','dep_skor']]=[1,999]
    pd.testing.assert_frame_equal(base,lagged_features(changed,ctx).set_index('mac_id'))
    assert lagged_features(games,ctx[ctx.mac_id!='b']).iloc[-1].travel_known==0
