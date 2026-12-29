import pytest

from scripts.score_nba_venue_pairs import match_pair


ROW = dict(event_id='401910130', league='NBA', home='IND', away='POR',
           reference_frozen_at='2026-12-10T01:00:00Z', scheduled_tip_utc='2026-12-18T00:00:00Z')
FACT = dict(ROW, status='final', nba_id='0022600381', actual_tip_utc='2026-12-18T00:10:19Z',
            actual_end_utc='2026-12-18T02:32:54Z', captured_utc='2026-12-18T04:49:00Z', score=[100,108])


def test_final_and_nonterminal():
    assert match_pair(ROW, FACT)
    assert not match_pair(ROW, dict(FACT, status='held', actual_end_utc=None))


@pytest.mark.parametrize('change', [
    dict(home='POR', away='IND'), dict(scheduled_tip_utc='2026-12-19T00:00:00Z'),
    dict(actual_tip_utc='2026-12-17T04:00:00Z'), dict(captured_utc='2026-12-18T02:00:00Z'),
    dict(score=[110,110]), dict(actual_tip_utc='2026-12-18T00:10:19'),
])
def test_refuses_conflicting_final(change):
    with pytest.raises(ValueError):
        match_pair(ROW, dict(FACT, **change))
