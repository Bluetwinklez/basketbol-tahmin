from types import SimpleNamespace

from scripts.audit_football_draw_headroom import summarize, upper_envelope


def test_envelope_never_splits_tied_probability():
    rows = [((.45, .30, .25), 1, 0), ((.45, .30, .25), 0, 0)]
    assert upper_envelope(rows, lambda p: p[1]) == {'best_gain': 0, 'switched_at_best': 0}


def test_envelope_keeps_all_games_and_charges_lost_correct_calls():
    rows = [
        SimpleNamespace(probabilities=(.39, .36, .25), outcome=1),
        SimpleNamespace(probabilities=(.43, .33, .24), outcome=0),
        SimpleNamespace(probabilities=(.44, .32, .24), outcome=1),
        SimpleNamespace(probabilities=(.56, .18, .26), outcome=1),
    ]
    out = summarize(rows)
    assert out['n'] == 4 and out['reference_correct'] == 1
    assert out['target_correct'] == 3
    assert out['actual_draw_by_rank'] == {'1': 0, '2': 2, '3': 1}
    assert out['draw_probability'] == {'best_gain': 2, 'switched_at_best': 4}
