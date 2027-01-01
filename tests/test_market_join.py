import json
import math

import pandas as pd
import pytest

from bbtahmin.market_join import BASKETBALL_ALIASES, MarketBook, fixed_blend
from bbtahmin.odds import market_blend
from scripts.live_scorecard import run
from test_live_scorecard import basketball_checks, basketball_game, football_game, football_report, save, utc

START = pd.Timestamp('2026-12-01T19:00Z')
FIXTURE = dict(league='E', event_id='g', home='RED', away='BAS', home_name='Crvena Zvezda', away_name='Baskonia')


def snapshot(captured, *events):
    return dict(captured_at_utc=captured, events=list(events))


def event(home='Kızıl Yıldız', away='Baskonia', start='2026-12-01T19:00:00+00:00', odds=(1.5, 2.5), number='1',
          league='Euroleague'):
    quote = dict(zip(('home_odds', 'away_odds'), odds)) if odds else None
    return dict(event_id=number, home=home, away=away, start_utc=start, league_name=league, moneyline=quote)


def status(*snapshots, fixtures=(FIXTURE,), start=START):
    book = MarketBook('basketball', snapshots, fixtures)
    quote = book.quote(fixtures[0], start)
    return quote, next(iter(book.summary()['total'])), book


@pytest.mark.parametrize('home,away,matched', [
    ('Altiri Chiba', 'Yokohama B Corsairs', True),
    ('Yokohama B Corsairs', 'Altiri Chiba', False),
    ('Chiba Jets', 'Yokohama B Corsairs', False),
    ('Altiri Chiba', 'Yokohama Excellence', False),
])
def test_japanese_bulletin_sides(home, away, matched):
    fixture = dict(FIXTURE, league='JP_B1', home='JP_ac', away='JP_yb',
                   home_name='Altiri', away_name='Corsairs')
    other = dict(fixture, home='JP_cj', home_name='Jets')
    row = event(home, away, league='Japonya B.Ligi')
    quote, _, _ = status(snapshot('2026-12-01T10:00Z', row), fixtures=(fixture, other))
    if matched:
        assert quote.prices == (1.5, 2.5)
    else:
        assert quote is None


def test_basketball_aliases_unique_within_league():
    for league, aliases in BASKETBALL_ALIASES.items():
        names = [name for values in aliases.values() for name in values]
        assert len(names) == len(set(names)), league


def test_latest_quote_strictly_before_tipoff_is_used():
    quote, reason, book = status(
        snapshot('2026-12-01T10:00Z', event(odds=(1.6, 2.4))),
        snapshot('2026-12-01T18:00Z', event(odds=(1.5, 2.5))),
        snapshot('2026-12-01T18:30Z', event(odds=None)),
        snapshot('2026-12-01T19:00Z', event(odds=(1.1, 9))),
        snapshot('2026-12-01T20:00Z', event(odds=(1.01, 20))))
    assert reason == 'matched' and quote.prices == (1.5, 2.5) and quote.age_minutes == 60
    assert quote.probabilities() == pytest.approx((.625, .375))
    assert book.summary()['quote_age_minutes'] == dict(median=60, maximum=60)


def test_capture_at_or_after_either_start_is_never_used():
    quote, reason, _ = status(snapshot('2026-12-01T19:00Z', event()))
    assert quote is None and reason == 'no_pre_tipoff_capture'
    early = event(start='2026-12-01T18:50:00+00:00')
    assert status(snapshot('2026-12-01T18:55Z', early))[1] == 'no_pre_tipoff_capture'


@pytest.mark.parametrize('start,expected', [('19:15', 'matched'), ('18:45', 'matched'), ('19:16', 'start_time_differs')])
def test_start_tolerance(start, expected):
    row = event(start=f'2026-12-01T{start}:00+00:00')
    assert status(snapshot('2026-12-01T10:00Z', row))[1] == expected


def test_league_and_home_away_order_must_match():
    assert status(snapshot('2026-12-01T10:00Z', event(league='Eurocup')))[1] == 'league_not_in_bulletin'
    assert status(snapshot('2026-12-01T10:00Z', event('Baskonia', 'Kızıl Yıldız')))[1] == 'no_bulletin_event'


def test_ambiguous_and_unknown_teams_get_no_market():
    twin = dict(FIXTURE, event_id='h', home='PAR', home_name='Kızıl Yıldız')
    assert status(snapshot('2026-12-01T10:00Z', event()), fixtures=(FIXTURE, twin))[1] == 'unresolved_team'
    quote, reason, book = status(snapshot('2026-12-01T10:00Z', event(home='Red Star B')))
    assert quote is None and reason == 'unresolved_team'
    assert book.summary()['unresolved_names'] == {'E': ['Red Star B']}


def test_two_bulletin_events_for_one_fixture_are_ambiguous():
    rows = event(), event(number='2', odds=(1.4, 2.8))
    assert status(snapshot('2026-12-01T10:00Z', *rows))[1] == 'ambiguous_event'


def test_missing_and_incomplete_prices_are_counted_apart():
    assert status(snapshot('2026-12-01T10:00Z', event(odds=None)))[1] == 'no_price'
    row = dict(event(odds=None), incomplete_price=dict(listed_odds={'1': 1.0, '2': 14}))
    assert status(snapshot('2026-12-01T10:00Z', row))[1] == 'incomplete_price'


def test_unreadable_snapshots_are_skipped_and_counted():
    _, reason, book = status(None, dict(events=[]), snapshot('2026-12-01T10:00Z', event()))
    assert reason == 'matched' and book.summary()['skipped_snapshots'] == 2


def test_football_names_and_reserve_teams():
    fixture = dict(league='PT1', event_id='f', home='sporting clube de portugal', away='gd estoril praia',
                   home_name='Sporting Clube de Portugal', away_name='GD Estoril Praia')
    row = dict(event('Sporting Lizbon', 'Estoril Praia', league='Portekiz Premier Lig'),
               three_way=dict(home_odds=1.25, draw_odds=5, away_odds=20))
    book = MarketBook('football', [snapshot('2026-12-01T10:00Z', row)], [fixture])
    assert book.quote(fixture, START).probabilities() == pytest.approx((.8 / 1.05, .2 / 1.05, .05 / 1.05))
    book = MarketBook('football', [snapshot('2026-12-01T10:00Z', dict(row, home='Sporting Lizbon B'))], [fixture])
    assert book.quote(fixture, START) is None


def test_fixed_blend_generalizes_the_binary_rule():
    model, market = (.7, .3), (.55, .45)
    assert fixed_blend(model, market) == pytest.approx((market_blend(.7, .55), 1 - market_blend(.7, .55)))
    weights = [p ** .1 * q ** .9 for p, q in zip((.5, .3, .2), (.4, .25, .35))]
    assert fixed_blend((.5, .3, .2), (.4, .25, .35)) == pytest.approx([w / sum(weights) for w in weights])


def test_scorecard_joins_archived_odds_but_frozen_odds_win(tmp_path):
    batches = [basketball_game(tmp_path, 'a', 1, .75, (80, 75), odds=(2, 4)),
               basketball_game(tmp_path, 'b', 2, .60, (76, 81))]
    basketball_checks(tmp_path, batches)
    save(tmp_path / 'data/observations/odds/iddaa_1.json', snapshot(
        '2026-10-01T09:00:00+00:00', event('H', 'A', utc(1), (1.1, 9)), event('H', 'A', utc(2), (4, 4 / 3), '2')))
    (tmp_path / 'data/observations/odds/iddaa_2.json').write_text('{', encoding='utf-8')
    football_report(tmp_path, [football_game(tmp_path, 'f', 2, (.5, .3, .2), (1, 1))])
    save(tmp_path / 'data/observations/football_odds/iddaa_1.json', snapshot(
        '2026-10-02T09:00:00+00:00', dict(event('H', 'A', utc(2), league='İngiltere Premier Lig'),
                                        three_way=dict(home_odds=2, draw_odds=4, away_odds=4))))
    frozen = {path: path.read_bytes() for path in tmp_path.rglob('forecasts/*.json')}
    report = run(tmp_path, tmp_path / 'out')
    basketball = report['sports']['basketball']
    market = basketball['total']['market']
    assert market['metrics']['n'] == market['fixed_blend_same_games']['n'] == 2
    assert market['metrics']['log_loss'] == pytest.approx(-(math.log(2 / 3) + math.log(.75)) / 2)
    assert basketball['market_join']['total'] == dict(matched=1)
    assert basketball['market_join']['skipped_snapshots'] == 1
    assert report['sports']['football']['total']['market']['metrics']['log_loss'] == pytest.approx(math.log(4))
    assert 'set in advance' in (tmp_path / 'out/scorecard.md').read_text(encoding='utf-8')
    assert json.loads((tmp_path / 'out/scorecard.json').read_text(encoding='utf-8')) == report
    assert frozen == {path: path.read_bytes() for path in tmp_path.rglob('forecasts/*.json')}


def test_absent_games_are_told_apart_from_listed_ones():
    later = event(start='2026-12-01T21:00:00+00:00')
    quote, reason, _ = status(snapshot('2026-12-01T10:00Z', later))
    assert quote is None and reason == 'start_time_differs'
    other = event('Baskonia', 'Kızıl Yıldız')
    assert status(snapshot('2026-12-01T20:00Z', other))[1] == 'no_capture_before_start'
    assert status()[1] == 'no_capture_before_start'


def test_coverage_counts_listed_games_and_recent_starts_per_league():
    book = MarketBook('basketball', [snapshot('2026-11-01T10:00Z', event(start='2026-11-01T19:00:00+00:00')),
                                     snapshot('2026-12-01T10:00Z', event(odds=None))], (FIXTURE,))
    book.quote(FIXTURE, pd.Timestamp('2026-11-01T19:00Z'))
    book.quote(FIXTURE, START)
    assert book.coverage() == {'E': dict(games=2, in_bulletin=2, matched=1,
                                         recent=dict(games=1, in_bulletin=1, matched=0),
                                         reasons=dict(no_price=1))}


def lined(line, **options):
    return dict(event(**options), handicaps=[dict(market_id='2_113', home_line=line, home_odds=1.9, away_odds=1.9)])


def test_handicap_line_is_the_latest_pre_tipoff_line_and_counted_apart():
    book = MarketBook('basketball', [
        snapshot('2026-12-01T10:00Z', lined(-3.5)),
        snapshot('2026-12-01T18:00Z', lined(-6.5, odds=None)),
        snapshot('2026-12-01T19:00Z', lined(-9.5)),
        snapshot('2026-12-01T20:00Z', lined(14.5))], (FIXTURE,))
    # The winner price has no quote at 18:00, yet its handicap line is the latest one before tipoff.
    assert book.line(FIXTURE, START) == -6.5
    assert book.quote(FIXTURE, START).prices == (1.5, 2.5)
    assert book.line_counts == {'matched': 1} and book.summary()['total'] == dict(matched=1)


def test_handicap_line_after_tipoff_only_is_ignored():
    book = MarketBook('basketball', [snapshot('2026-12-01T19:00Z', lined(-9.5)),
                                     snapshot('2026-12-01T10:00Z', event())], (FIXTURE,))
    assert book.line(FIXTURE, START) is None and book.line_counts == {'no_line': 1}
    book = MarketBook('basketball', [snapshot('2026-12-01T19:30Z', lined(-9.5))], (FIXTURE,))
    assert book.line(FIXTURE, START) is None and book.line_counts == {'no_pre_tipoff_capture': 1}


def test_malformed_handicap_never_hides_the_winner_price():
    for handicaps in (None, [], [dict(home_line='x')], [dict(home_line=float('nan'))], 'bad'):
        book = MarketBook('basketball', [snapshot('2026-12-01T10:00Z', dict(event(), handicaps=handicaps))],
                          (FIXTURE,))
        assert book.line(FIXTURE, START) is None
        assert book.quote(FIXTURE, START).prices == (1.5, 2.5) and book.skipped_snapshots == 0


def test_handicap_lines_leave_the_winner_price_block_unchanged(tmp_path):
    batches = [basketball_game(tmp_path, 'a', 1, .75, (80, 75), extra_prediction=dict(fark=3, fark_80=[-9, 15])),
               basketball_game(tmp_path, 'b', 2, .60, (76, 81), extra_prediction=dict(fark=2, fark_80=[-10, 14]))]
    basketball_checks(tmp_path, batches)
    rows = [event('H', 'A', utc(1), (1.1, 9)), event('H', 'A', utc(2), None, '2')]
    path = tmp_path / 'data/observations/odds/iddaa_1.json'
    save(path, snapshot('2026-10-01T09:00:00+00:00', *rows))
    plain = run(tmp_path, tmp_path / 'plain')['sports']['basketball']
    save(path, snapshot('2026-10-01T09:00:00+00:00', *(dict(row, handicaps=[dict(home_line=line)])
                                                       for row, line in zip(rows, (-12.5, 4.5)))))
    report = run(tmp_path, tmp_path / 'lined')
    basketball = report['sports']['basketball']
    handicap = basketball.pop('handicap_probability')
    assert plain.pop('handicap_probability')['line_join'] == dict(no_line=2)
    assert basketball == plain
    assert (handicap['games'], handicap['without_winner_price'], handicap['line_join']) == (2, 1, dict(matched=2))
    assert handicap['status'] == 'waiting for 200 games' and 'handicap' not in handicap
    assert 'Games 2: waiting for 200 games.' in (tmp_path / 'lined/scorecard.md').read_text(encoding='utf-8')
