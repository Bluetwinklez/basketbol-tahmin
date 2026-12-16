import hashlib
import json
from copy import deepcopy
from pathlib import Path

import pytest

from scripts.audit_frozen_basketball_ledger import check_cohort


@pytest.fixture(params=['nba', 'bsl'])
def cohort(request):
    root = Path(__file__).resolve().parents[1]
    evid = root / f'docs/kanit/improvement/frozen-basketball-ledger/{request.param}-evidence.json'
    proof = json.loads(evid.read_text(encoding='utf8'))
    records = {}
    for f in proof['finals']:
        league, eid = f['league'], f['event_id']
        name = hashlib.sha256(f'{league}:{eid}'.encode()).hexdigest()
        records[eid] = json.loads((root / f'data/basketball_ledger/forecasts/{name}.json').read_text(encoding='utf8'))
    return records, proof


def calculate(records, proof):
    return check_cohort(records, proof['finals'], proof['published_at'],
                        proof['checked_at'], proof['league'])


def test_fixed_real_cohort_keeps_all_correct_and_incorrect_picks(cohort):
    records, proof = cohort
    score = calculate(records, proof)
    expected = (13, 5, .2949770607) if proof['league'] == 'NBA' else (8, 7, .1729792196)
    assert (score['games_count'], score['correct']) == expected[:2]
    assert score['brier'] == pytest.approx(expected[2])
    assert 0 < score['log_loss'] < 1


@pytest.mark.parametrize('case', ['partial', 'late', 'wrong_team', 'wrong_tip', 'bad_hash'])
def test_fail_closed_without_exact_time_and_identity(cohort, case):
    records, proof = deepcopy(cohort)
    first = proof['finals'][0]
    if case == 'partial':
        proof['finals'].pop()
    elif case == 'late':
        proof['published_at'] = proof['checked_at']
    elif case == 'wrong_team':
        first['away'] = first['home']
    elif case == 'wrong_tip':
        from pandas import Timedelta, Timestamp
        first['start_utc'] = (Timestamp(first['start_utc']) - Timedelta(minutes=1)).isoformat()
    else:
        records[first['event_id']]['payload_sha256'] = '0' * 64
    with pytest.raises(ValueError):
        calculate(records, proof)
