import numpy as np
import pandas as pd

from scripts.evaluate_asia_fixed_ensemble import compare


def records(selected, ensemble):
    rows = []
    for i, (ps, pe) in enumerate(zip(selected, ensemble)):
        base = dict(mac_id=f'KBL_{i}', sezon='2025-26', y=i % 2,
                    tarih_utc=pd.Timestamp('2025-11-01', tz='UTC') + pd.Timedelta(days=i // 2))
        rows += [dict(base, variant='selected_policy', p=ps), dict(base, variant='ensemble', p=pe),
                 dict(base, variant='elo', p=.5)]
    return pd.DataFrame(rows)


def test_compare_pairs_the_same_fixtures_and_reports_candidate_minus_reference():
    y = np.arange(8) % 2
    better = np.where(y == 1, .7, .3)
    worse = np.where(y == 1, .55, .45)
    result = compare(records(worse, better))
    assert result['paired']['n'] == 8
    assert result['paired']['day_blocks'] == 4
    assert result['candidate']['log_loss'] < result['reference']['log_loss']
    assert result['paired']['changes']['log_loss']['delta'] < 0
    assert result['seasons'] == ['2025-26']
