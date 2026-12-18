"""Score human-reviewed English results on the same frozen records, without writes."""
import argparse
import json
from math import log
from pathlib import Path
from urllib.parse import urlsplit

from scripts.audit_football_pending_finals import run

KEYS = ('league', 'event_id', 'home', 'away', 'start_utc', 'score')
OFFICIAL_HOSTS = {'www.premierleague.com', 'www.cpfc.co.uk'}


def reviewed_rows(audit, receipts):
    pending = {row['event_id']: row for row in audit['rows']}
    verified = {}
    for receipt in receipts:
        event_id = receipt['event_id']
        if receipt['league'] != 'EN1' or event_id in verified:
            raise ValueError('Duplicate or non-EN1 reviewed fixture')
        official = [urlsplit(receipt[key]) for key in ('official_result_url', 'official_fixture_url')]
        if any(link.scheme != 'https' or link.netloc not in OFFICIAL_HOSTS
               or not link.path or link.path == '/' for link in official):
            raise ValueError('Missing reviewed official URLs')
        original = pending.get(event_id)
        if not original or any(original[k] != receipt[k] for k in KEYS):
            raise ValueError('Reviewed result disagrees with exact pending audit')
        verified[event_id] = dict(original, official_result_url=receipt['official_result_url'],
                                  official_fixture_url=receipt['official_fixture_url'])
    return verified


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def preview(root, receipts):
    audit = run(root)
    card = read(root / 'docs/kanit/live_scorecard/scorecard.json')['sports']['football']
    if card['cutoff_utc'] != audit['cutoff']:
        raise ValueError('Published scorecard and pending audit have different cutoffs')
    verified = reviewed_rows(audit, receipts)
    for key, row in verified.items():
        p = read(root / 'data/football_ledger/forecasts' / f'{key}.json')
        if p['payload_sha256'] != row['forecast_sha256']:
            raise ValueError('Forecast changed after audit')
        prob = p['prediction']['probabilities']
        pick = max(('home', 'draw', 'away'), key=prob.__getitem__)
        home, away = row['score']
        actual = 'home' if home > away else 'away' if away > home else 'draw'
        row.update(pick=pick, correct=pick == actual,
                   brier=sum((v - (k == actual)) ** 2 for k, v in prob.items()),
                   log_loss=-log(max(1e-15, prob[actual])))
    rows = list(verified.values())

    def compare(model):
        n = model['n']
        correct = round(n * model['accuracy'])
        count = n + len(rows)
        return dict(published=dict(n=n, correct=correct, accuracy=model['accuracy'],
                                   brier=model['brier'], log_loss=model['log_loss']),
                    hypothetical=dict(n=count, correct=correct + sum(r['correct'] for r in rows),
                                      accuracy=(correct + sum(r['correct'] for r in rows)) / count,
                                      brier=(n * model['brier'] + sum(r['brier'] for r in rows)) / count,
                                      log_loss=(n * model['log_loss'] + sum(r['log_loss'] for r in rows)) / count))

    return dict(spec='en1-reviewed-pending-preview-v1', checked_at_utc=audit['cutoff'],
                status='coverage_preview_not_live_not_model_change', added=rows,
                football=compare(card['total']['model']), en1=compare(card['leagues']['EN1']['model']))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('receipts', type=Path)
    parser.add_argument('--root', type=Path, default=Path.cwd())
    args = parser.parse_args()
    print(json.dumps(preview(args.root, read(args.receipts)), indent=2, allow_nan=False))
