"""Replay the real 2026 NBA Cup final once the participants were known."""
import json
from pathlib import Path

from bbtahmin import daily, tahmin
from bbtahmin.veri import nba_schedule


def test_actual_cup_final_is_not_frozen_as_home_game(tmp_path, monkeypatch):
    # ESPN's Dec 11 ET board, captured Dec 9; only parser fields retained.
    # NBA game 0062600001 lists the same designated teams, not a real host.
    source = f'{nba_schedule.ESPN}?dates=20261211'
    now = '2026-12-09T14:00:00Z'
    start = '2026-12-12T01:00Z'
    status = dict(state='pre', name='STATUS_SCHEDULED', completed=False)
    payload = dict(leagues=[dict(abbreviation='NBA')], events=[
        dict(id='401909456', date=start, competitions=[
            dict(neutralSite=True, timeValid=True,
                 notes=[dict(type='event', headline='NBA Cup Championship')],
                 status=dict(type=status), competitors=[
                     dict(homeAway='home', team=dict(
                         id='2', abbreviation='BOS', displayName='Boston Celtics')),
                     dict(homeAway='away', team=dict(
                         id='24', abbreviation='SA', displayName='San Antonio Spurs')),
                 ]),
        ]),
    ])
    fixtures, results = nba_schedule.parse_espn(payload, now, source)
    assert [(f['event_id'], f['home'], f['away']) for f in fixtures] == [
        ('401909456', 'BOS', 'SAS')]
    assert results == []
    monkeypatch.chdir(tmp_path)
    snapshot = Path('data/schedules/NBA.json')
    snapshot.parent.mkdir(parents=True)
    snapshot.write_text(json.dumps(dict(fixtures=fixtures, results=results)), encoding='utf8')
    calls = []

    def ordinary_model(league, teams, tip):
        calls.append((league, teams, tip))
        return [dict(lig=league, ev='BOS', dep='SAS', tarih_utc=tip, model='test',
                     ev_kazanir=.7, ev_skor=110., dep_skor=100., fark=10., toplam=210.,
                     fark_80=[-5., 25.], toplam_80=[180., 240.], selection_eligible=True)]

    monkeypatch.setattr(tahmin, 'tahmin_et', ordinary_model)
    report = daily.run(['NBA'], now=now, hours=96)
    assert calls == []
    assert fixtures[0]['neutral_site'] is True
    assert report['upcoming'] == []
    assert report['skipped'] == [dict(
        league='NBA', event_id='401909456',
        reason='Neutral NBA venue; ordinary home-court forecast not recorded')]
    assert not list(Path('rapor/daily/forecasts').glob('*.json'))
