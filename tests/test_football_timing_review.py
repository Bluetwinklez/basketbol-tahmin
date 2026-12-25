import pandas as pd
import pytest

from bbtahmin.football import daily
from bbtahmin.football.data import write_json
from bbtahmin.football.fixture_confirmation import SETTLEMENT_SPEC
from bbtahmin.live_scorecard import _football_games

START = '2026-10-27T19:00:00+00:00'
URL = 'https://www.espn.com/soccer/game/_/gameId/1'
FIXTURE = dict(event_id='e', league='EN1', home='a', away='b', date='2026-10-28')
FACT = dict(event_id='e', league='EN1', home='a', away='b', provider_event_id='1', start_utc=START,
            captured_at='2026-10-28T10:00:00+00:00', status='final', home_score=2, away_score=0, source_url=URL)
GAME = dict(FIXTURE, date='2026-10-27', status='final', home_goals=2, away_goals=0,
            source_url='https://en.wikipedia.org/wiki/x')
REVIEW = dict(status='quarantined_date_conflict', observed_start_utc=START)
RECORD = dict(fixture=FIXTURE, recorded_at_utc='2026-10-25T12:00:00+00:00')


@pytest.mark.parametrize('change,reason', [
    ({}, None),
    (dict(review=dict(REVIEW, status='postponed_pending_review')), 'postponed_or_interrupted_hold'),
    (dict(fact=None), 'no_single_undisputed_publisher_final'),
    (dict(fact=dict(FACT, home='c')), 'identity_mismatch'),
    (dict(review=dict(REVIEW, provider_event_id='2')), 'identity_mismatch'),
    (dict(review=dict(REVIEW, observed_start_utc='2026-10-27T20:00:00+00:00')), 'kickoff_disagreement'),
    (dict(record=dict(RECORD, recorded_at_utc=START)), 'not_recorded_before_kickoff'),
    (dict(game=dict(GAME, status='unverified')), 'no_second_source_final'),
    (dict(game=dict(GAME, date='2026-10-28')), 'no_second_source_final'),
    (dict(game=dict(GAME, source_url=URL)), 'no_second_source_final'),
    (dict(game=dict(GAME, away_goals=1)), 'score_disagreement'),
])
def test_timing_review_names_the_first_failed_condition(change, reason):
    values = dict(dict(record=RECORD, review=REVIEW, fact=FACT, game=GAME), **change)
    assert daily.timing_review(**values) == reason


@pytest.mark.parametrize('pick', ['home', 'away'])
def test_held_forecast_settles_whether_it_hit_or_missed_and_scorecard_uses_real_kickoff(tmp_path, monkeypatch, pick):
    root = tmp_path / 'football'
    output = tmp_path / 'ledger'
    probabilities = dict(home=.2, draw=.2, away=.2)
    probabilities[pick] = .6
    fixture = dict(FIXTURE, date='2026-10-28', verified_start_utc='2026-10-28T19:00:00+00:00',
                   independent_fixture=dict(provider_event_id='1'))
    payload = dict(spec='football-prospective-v1', recorded_at_utc=RECORD['recorded_at_utc'], fixture=fixture,
                   prediction=dict(probabilities=probabilities, expected_home_goals=1.0, expected_away_goals=1.0,
                                   over={'1.5': .5, '2.5': .5, '3.5': .5}, both_teams_score=.5,
                                   predicted_outcome=pick, total_goals_80=[0, 5]))
    record = dict(payload, payload_sha256=daily.digest(payload))
    write_json(output / 'forecasts/e.json', record)
    monkeypatch.setattr(daily, 'load', lambda root: pd.DataFrame([GAME]))
    write_json(root / 'collection.json', dict(checked_at_utc=START, errors=[]))
    write_json(root / 'fixture_reviews.json', dict(spec='football-fixture-reviews-v1', reviews=dict(e=REVIEW)))

    held = daily.run(root=root, output=output, now='2026-10-29T12:00Z')['forecasts'][0]
    assert held['status'] == 'fixture_review_required'
    assert held['review_exclusion'] == 'no_single_undisputed_publisher_final'

    write_json(tmp_path / 'football_fixture_checks/settlement_finals.json',
               dict(spec=SETTLEMENT_SPEC, fixtures={'EN1:1': [FACT]}))
    report = daily.run(root=root, output=output, now='2026-10-29T12:00Z')
    row = report['forecasts'][0]
    assert row['status'] == 'publisher_final' and row['fixture_review'] is None
    assert row['review_settlement']['actual_start_utc'] == START
    assert report['publisher_performance']['games'] == 1

    games, _, availability, conflicts = _football_games([record], report, None)
    assert not conflicts and availability['EN1']['scored'] == 1
    assert games[0].start == pd.Timestamp(START)
