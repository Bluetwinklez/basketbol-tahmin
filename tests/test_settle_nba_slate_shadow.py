from hashlib import sha256
from pathlib import Path

import pandas as pd
import pytest

from scripts import settle_nba_slate_shadow as s

RECORDED = pd.Timestamp('2026-12-09T19:51Z')
TIP = pd.Timestamp('2026-12-11T00:00Z')
END = pd.Timestamp('2026-12-11T02:00Z')
CAPTURE = pd.Timestamp('2026-12-11T07:47Z')


def paired_row(n, home='BOS', away='SAS'):
    def prediction(p):
        return dict(ev_kazanir=p, ev_skor=110, dep_skor=100, fark=10, toplam=210)

    game = dict(event_id=str(n), nba_id=f'002{n}', home=home, away=away, tip=TIP.isoformat(),
                baseline=prediction(.8), candidate=prediction(.4))
    espn = dict(source_event_id=str(n), ev=home, dep=away, tarih_utc=TIP,
                ev_skor=112, dep_skor=100, tarafsiz_saha=False)
    nba = (game['nba_id'], home, away, 112, 100, TIP, END, False)
    return game, espn, nba


def test_pins_the_exact_pretip_receipt():
    assert sha256(s.RECEIPT.read_text(encoding='utf8').encode()).hexdigest() == s.FROZEN_SHA


def test_settlement_never_reads_results_before_all_tips():
    with pytest.raises(ValueError, match='scheduled tip'):
        s.settle(s.RECEIPT, Path('not-yet-available.json'), Path('not-yet-available.html'),
                 '2026-12-09T22:50Z', '2026-12-09T22:50Z', pd.Timestamp('2026-12-09T22:51Z'))


def test_tampered_receipt_rejected_before_any_final(tmp_path):
    tampered = tmp_path / 'receipt.json'
    tampered.write_text('{}', encoding='utf8')
    with pytest.raises(ValueError, match='SHA-256'):
        s.settle(tampered, Path('missing.json'), Path('missing.html'), CAPTURE, CAPTURE, CAPTURE)


def test_same_verified_cohort_scores_both_arms():
    g1, e1, n1 = paired_row(1)
    g2, e2, n2 = paired_row(2, 'GSW', 'MIN')
    results, totals = s.score_cohort([g1, g2], {1: e1, 2: e2}, [n2, n1], RECORDED, CAPTURE)
    assert [row['event_id'] for row in results] == ['1', '2']
    assert totals['baseline']['correct'] == 2 and totals['candidate']['correct'] == 0
    assert totals['baseline']['accuracy'] == 1 and totals['candidate']['accuracy'] == 0
    assert totals['baseline']['brier'] == pytest.approx(.04)
    assert totals['candidate']['brier'] == pytest.approx(.36)
    assert totals['baseline']['log_loss'] < totals['candidate']['log_loss']


@pytest.mark.parametrize('missing', ['nba', 'espn', 'duplicate'])
def test_rejects_partial_or_duplicate_finals(missing):
    g, e, n = paired_row(1)
    nba = [] if missing == 'nba' else [n, n] if missing == 'duplicate' else [n]
    with pytest.raises(ValueError, match='complete NBA and ESPN'):
        s.score_cohort([g], {} if missing == 'espn' else {1: e}, nba, RECORDED, CAPTURE)


@pytest.mark.parametrize(('index', 'value', 'error'), [
    (1, 'MIN', 'venue mismatch'),
    (3, 113, 'contradictory final score'),
    (5, TIP + pd.Timedelta(minutes=1), 'venue mismatch'),
    (6, TIP, 'end time'),
    (6, CAPTURE + pd.Timedelta(seconds=1), 'end time'),
    (7, True, 'venue mismatch'),
])
def test_rejects_conflicting_sources(index, value, error):
    g, e, row = paired_row(1)
    mutated = list(row)
    mutated[index] = value
    with pytest.raises(ValueError, match=error):
        s.score_cohort([g], {1: e}, [mutated], RECORDED, CAPTURE)
