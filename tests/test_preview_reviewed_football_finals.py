from copy import deepcopy

import pytest

from scripts.preview_reviewed_football_finals import metrics, review

ROW = dict(event_id='DE1_match', league='DE1', home='mainz', away='freiburg',
           start_utc='2026-12-13T14:30:00+00:00', score=[1, 4], forecast_sha256='sha')
OFFICIAL = dict(ROW, official_url='https://datencenter.dfb.de/example')
FORECAST = dict(payload_sha256='sha',
                prediction=dict(probabilities={'home': .35, 'draw': .25, 'away': .4}))


def test_exact_receipt_is_scored_against_frozen_probabilities():
    (found,) = review([ROW], [OFFICIAL], lambda _: FORECAST)
    assert found['correct'] and found['brier'] == pytest.approx(.545)
    assert found['log_loss'] == pytest.approx(.91629073)
    assert metrics([found])['correct'] == 1


@pytest.mark.parametrize('change', [
    {'score': [4, 1]}, {'start_utc': '2026-12-13T15:30:00+00:00'},
    {'home': 'freiburg'}, {'league': 'FR1'}, {'event_id': 'different'},
    {'official_url': 'https://datencenter.dfb.de.invalid/example'},
])
def test_conflicting_receipt_is_not_scored(change):
    with pytest.raises(ValueError, match='official receipt'):
        review([ROW], [dict(OFFICIAL, **change)], lambda _: FORECAST)


def test_duplicates_and_changed_frozen_hash_are_rejected():
    with pytest.raises(ValueError, match='duplicate'):
        review([ROW], [OFFICIAL, OFFICIAL], lambda _: FORECAST)
    with pytest.raises(ValueError, match='Frozen forecast'):
        review([ROW], [OFFICIAL], lambda _: dict(FORECAST, payload_sha256='changed'))


def test_invalid_probability_distribution_is_not_scored():
    frozen = deepcopy(FORECAST)
    frozen['prediction']['probabilities']['draw'] = float('nan')
    with pytest.raises(ValueError, match='Invalid 1X2'):
        review([ROW], [OFFICIAL], lambda _: frozen)
