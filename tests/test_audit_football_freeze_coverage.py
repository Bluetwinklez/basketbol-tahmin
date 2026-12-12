import hashlib
import json
from pathlib import Path

import pytest

from bbtahmin.quality import timestamp
from scripts.audit_football_freeze_coverage import compatible, publication, use_provider, verify_frozen


ROOT = Path(__file__).resolve().parents[1]
BJK = 'TR1_9502691714972a5e45face4d'


def read(name):
    return json.loads((ROOT / name).read_text(encoding='utf8'))


@pytest.fixture
def sample():
    path = f'data/football_ledger/forecasts/{BJK}.json'
    raw = (ROOT / path).read_bytes()
    expected = read('docs/kanit/improvement/baseline.json')['portable_forecast_files'][path]
    report = read('data/football_ledger/latest.json')
    row = next(x for x in report['forecasts'] if x['fixture']['event_id'] == BJK)
    facts = read('data/football_fixture_checks/settlement_finals.json')['fixtures']['TR1:401888262']
    return raw, expected, row, facts[0], timestamp(report['checked_at_utc'])


def test_proven_wrong_pick_is_not_removed(sample):
    raw, expected, row, final, cutoff = sample
    frozen = verify_frozen(raw, expected, row)
    time, result = compatible(row, final, cutoff)
    assert publication(frozen['recorded_at_utc'], time, ['2026-10-27T21:51:49Z'])[1]
    assert result == 'draw'
    p = frozen['prediction']['probabilities']
    assert max(p, key=p.get) == 'away'


@pytest.mark.parametrize('field,new', [
    ('start_utc', '2026-11-02T16:00:00Z'),
    ('captured_at', '2026-12-12T00:00:00Z'),
    ('source_url', 'https://www.espn.com/soccer/game/_/gameId/1'),
    ('provider_away_id', '6870'),
    ('home_score', 9),
])
def test_fail_closed_on_bad_final(sample, field, new):
    _, _, row, final, cutoff = sample
    with pytest.raises(ValueError):
        compatible(row, {**final, field: new}, cutoff)


def test_latest_observation_does_not_prove_pretip_publication():
    stamp, timely = publication('2026-10-23T00:00:00Z', timestamp('2026-10-25T13:00:00Z'),
                                ['2026-10-27T21:51:48Z'])
    assert stamp > timestamp('2026-10-25T13:00:00Z')
    assert not timely


def test_duplicate_or_held_provider_id_is_rejected():
    spent = set()
    assert use_provider({'TR1:1'}, spent, {'TR1:2'}) == 'TR1:1'
    for aliases in ({'TR1:1'}, {'TR1:2'}, {'TR1:3', 'TR1:4'}, set()):
        with pytest.raises(ValueError):
            use_provider(aliases, spent, {'TR1:2'})


def test_file_checksum_and_canonical_payload_checksum_are_both_required(sample):
    raw, expected, row, _, _ = sample
    changed = raw.replace(b'football-poisson-v1', b'football-unknown-v1')
    assert changed != raw
    for file_hash in (expected, hashlib.sha256(changed).hexdigest()):
        with pytest.raises(ValueError):
            verify_frozen(changed, file_hash, row)
