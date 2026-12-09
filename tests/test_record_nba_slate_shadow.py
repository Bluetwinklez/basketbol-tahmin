import json

import pandas as pd
import pytest

from scripts import record_nba_slate_shadow as slate


@pytest.fixture
def boards(monkeypatch):
    monkeypatch.setattr(slate, 'COUNT', 1)
    sc = dict(state='pre', name='STATUS_SCHEDULED', completed=False)
    date = '2026-12-11T01:00Z'
    event = dict(id='401938765', date=date, season=dict(year=2027, type=2),
                 competitions=[dict(neutralSite=False, status=dict(type=sc), competitors=[
                     dict(homeAway='home', team=dict(abbreviation='DAL')),
                     dict(homeAway='away', team=dict(abbreviation='POR')),
                 ])])
    game = dict(gameId='0022601228', gameStatus=1, seasonType='Regular Season', seasonYear='2026-27',
                gameTimeUtc=date, isNeutral=False, homeTeam=dict(teamTricode='DAL'),
                awayTeam=dict(teamTricode='POR'))
    page = dict(hasError=False, selectedDate='2026-12-10',
                allGamesInCurrentYear={'2026': {'2026-12-10': 1}},
                gameCardFeed=dict(modules=[dict(cards=[dict(cardData=game)])]))
    payload = dict(leagues=[dict(abbreviation='NBA')], events=[event])
    return payload, page, game


def call(payload, page, captured='2026-12-09T19:30Z'):
    raw = dict(props=dict(pageProps=page))
    html = f'<script id="__NEXT_DATA__" type="application/json">{json.dumps(raw)}</script>'
    return slate.confirm(payload, html, captured, captured, pd.Timestamp('2026-12-09T20:00Z'))


def test_real_ordered_identity_crosswalk(boards):
    p, page, _ = boards
    assert call(p, page) == [dict(event_id='401938765', nba_id='0022601228',
                                 home='DAL', away='POR', tip='2026-12-11T01:00:00+00:00')]


@pytest.mark.parametrize(('key', 'value'), [
    ('gameTimeUtc', '2026-12-11T01:01Z'),
    ('isNeutral', True),
    ('gameStatus', 3),
    ('homeTeam', dict(teamTricode='HOU')),
])
def test_rejects_official_disagreement(boards, key, value):
    p, page, g = boards
    g[key] = value
    with pytest.raises(ValueError, match='Unconfirmed NBA game|Source identity'):
        call(p, page)


def test_rejects_stale_or_truncated_slate(boards):
    p, page, _ = boards
    with pytest.raises(ValueError, match='capture time'):
        call(p, page, '2026-12-08T19:30Z')
    p['events'].clear()
    with pytest.raises(ValueError, match='Incomplete'):
        call(p, page)
