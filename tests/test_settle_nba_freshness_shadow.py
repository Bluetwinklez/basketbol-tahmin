from datetime import timedelta
import json
from pathlib import Path

import pytest

from bbtahmin.quality import timestamp
from scripts.settle_nba_freshness_shadow import FROZEN, OFFICIAL_IDS, SEMIS, settle


CAPTURED = '2026-12-09T07:00Z'
CLOCK = timestamp(CAPTURED)


@pytest.fixture
def sources(tmp_path):
    events, cards = [], []
    for event_id, (home, away, tip) in SEMIS.items():
        sides = [dict(homeAway=side, team=dict(abbreviation=team), score=str(score))
                 for side, team, score in (('home', home, 100), ('away', away, 110))]
        events.append(dict(id=event_id, date=tip, competitions=[dict(competitors=sides,
            neutralSite=False, status=dict(type=dict(state='post', name='STATUS_FINAL', completed=True)))]))
        game = dict(gameId=OFFICIAL_IDS[event_id], gameStatus=3, seasonType='Regular Season',
                    seasonYear='2026-27', gameTimeUtc=tip, isNeutral=False,
                    actualEndTimeUTC=(timestamp(tip) + timedelta(hours=2)).isoformat(),
                    homeTeam=dict(teamTricode=home, score=100),
                    awayTeam=dict(teamTricode=away, score=110))
        cards.append(dict(cardData=game))
    official = dict(props=dict(pageProps=dict(hasError=False, selectedDate='2026-12-08',
                    gameCardFeed=dict(modules=[dict(cards=cards)]), allGamesInCurrentYear={'2026': {}})))
    return tmp_path, dict(leagues=[dict(abbreviation='NBA')], events=events), official


def run(sources, frozen=Path(FROZEN), captured=CAPTURED):
    path, espn, official = sources
    e, n = path / 'espn.json', path / 'nba.html'
    e.write_text(json.dumps(espn), encoding='utf8')
    n.write_text(f'<script id="__NEXT_DATA__">{json.dumps(official)}</script>', encoding='utf8')
    return settle(frozen, e, n, captured, CAPTURED, CLOCK)


def test_exact_finals_measure_two_pre_tip_pairs_without_overwriting(sources):
    path = Path(FROZEN)
    before = path.read_bytes()
    result = run(sources)
    assert len(result['games']) == 2
    b = result['games'][0]['baseline']
    assert b['accuracy'] == 1
    assert b['brier'] == pytest.approx(.48632282922**2)
    assert b['total_abs_error'] == pytest.approx(12.98433511)
    assert result['summary']['candidate']['accuracy'] == 1
    assert path.read_bytes() == before


@pytest.mark.parametrize('bad,match', [
    ('missing', 'Both exact ESPN finals'),
    ('live', 'Both exact ESPN finals'),
    ('future_end', 'Timestamps'),
    ('score_disagreement', 'Final score disagreement'),
    ('wrong_tip', 'scheduled time disagreement'),
    ('wrong_nba_id', 'exact official NBA finals'),
    ('wrong_team', 'Team, venue'),
    ('neutral', 'Team, venue'),
    ('tie', 'Final score disagreement'),
])
def test_no_partial_or_disputed_settlement(sources, bad, match):
    _, espn, official = sources
    card = official['props']['pageProps']['gameCardFeed']['modules'][0]['cards'][0]['cardData']
    if bad == 'missing':
        espn['events'].pop()
    if bad == 'live':
        espn['events'][0]['competitions'][0]['status']['type'].update(state='in', completed=False)
    if bad == 'future_end':
        card['actualEndTimeUTC'] = '2026-12-09T08:00Z'
    if bad == 'score_disagreement':
        card['homeTeam']['score'] = 111
    if bad == 'wrong_tip':
        card['gameTimeUtc'] = '2026-12-09T00:01Z'
    if bad == 'wrong_nba_id':
        card['gameId'] = '0000000000'
    if bad == 'wrong_team':
        card['homeTeam']['teamTricode'] = 'CHI'
    if bad == 'neutral':
        card['isNeutral'] = True
    if bad == 'tie':
        card['homeTeam']['score'] = card['awayTeam']['score']
        espn['events'][0]['competitions'][0]['competitors'][0]['score'] = '110'
    with pytest.raises(ValueError, match=match):
        run(sources)


def test_edited_frozen_record_or_unordered_clocks_are_rejected(sources):
    path = sources[0] / 'edited.json'
    text = Path(FROZEN).read_text(encoding='utf8')
    path.write_bytes(text.replace('\n', '\r\n').encode('utf8'))
    assert len(run(sources, path)['games']) == 2
    path.write_text(text + ' ', encoding='utf8')
    with pytest.raises(ValueError, match='pretip record'):
        run(sources, path)
    with pytest.raises(ValueError, match='capture times'):
        run(sources, captured='2026-12-09T08:00Z')
