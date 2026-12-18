import pytest

from scripts.preview_en1_pending_finals import reviewed_rows


SCORED = dict(league='EN1', event_id='test-event', home='home', away='away',
              start_utc='2026-12-13T14:00:00+00:00', score=[2, 2])
RECEIPT = dict(SCORED, official_result_url='https://www.premierleague.com/en/news/result',
               official_fixture_url='https://www.premierleague.com/en/news/fixtures')


def test_matches_exact_pending_fixture_and_keeps_provenance():
    pending = dict(SCORED, forecast_sha256='locked')
    row = reviewed_rows({'rows': [pending]}, [RECEIPT])['test-event']
    assert row['forecast_sha256'] == 'locked'
    assert row['official_fixture_url'] == RECEIPT['official_fixture_url']


@pytest.mark.parametrize('change', [
    dict(score=[3, 2]), dict(home='away', away='home'), dict(start_utc='2026-12-14T14:00:00+00:00'),
    dict(official_result_url='https://www.premierleague.com.evil.example/full-time'),
])
def test_conflicting_receipts_are_not_scored(change):
    with pytest.raises(ValueError):
        reviewed_rows({'rows': [SCORED]}, [dict(RECEIPT, **change)])


def test_duplicate_or_no_longer_pending_is_rejected():
    with pytest.raises(ValueError, match='Duplicate'):
        reviewed_rows({'rows': [SCORED]}, [RECEIPT, RECEIPT])
    with pytest.raises(ValueError, match='exact pending'):
        reviewed_rows({'rows': []}, [RECEIPT])
