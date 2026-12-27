"""Validate an entire source snapshot before merging or replacing any archive."""
import gzip
import json
import tempfile
from pathlib import Path

# Upstream corrections of stored finals, each checked against independent match reports
# (docs/football.md). Any other change of a stored final score still stops the import.
# event_id: (league, date, home, away, stored score, corrected score)
VERIFIED_SCORES = {
    'NL1_7f06658b0a53b9fb9080cb11': ('NL1', '2023-10-01', 'nec', 'sbv vitesse', (1, 2), (1, 3)),
    'PT1_c56a3fbb750c7b96072eb4de': ('PT1', '2026-05-16', 'moreirense fc', 'avs', (0, 1), (0, 0)),
    'PT1_7ed971e43b2fd118f8b08b25': ('PT1', '2026-05-16', 'casa pia ac', 'rio ave fc', (2, 1), (1, 1)),
}


def score(item):
    return item['home_goals'], item['away_goals']


def verified_correction(previous, fresh):
    """True only for a listed fixture that moves from its listed old score to its listed new one."""
    return VERIFIED_SCORES.get(previous['event_id']) == (
        previous['league'], previous['date'], previous['home'], previous['away'], score(previous), score(fresh))


def validate(rows, code, season):
    ids, fixtures = set(), set()
    for item in rows:
        if item['league'] != code or item['season'] != season:
            raise ValueError('Source competition/season mismatch')
        natural = (item['date'], item['home'], item['away'])
        if item['event_id'] in ids or natural in fixtures:
            raise ValueError('Duplicate source identity')
        ids.add(item['event_id']); fixtures.add(natural)


def save(rows, code, season, root, metadata=None):
    rows = list(rows)
    if not rows:
        raise ValueError("Empty football source snapshot; prior archive retained")
    validate(rows, code, season)
    target = Path(root) / f'{code}_{season}.json.gz'
    if target.exists():
        old = json.loads(gzip.decompress(target.read_bytes()))['rows']
        validate(old, code, season)
        from .data import correct_dates
        old = correct_dates(old)  # A stored misdated row must not return beside its corrected one.
        merged = {r['event_id']: r for r in rows}
        for previous in old:
            fresh = merged.get(previous['event_id'])
            if fresh and any(fresh[k] != previous[k] for k in ('date', 'home', 'away')):
                raise ValueError('Source fixture identity changed')
            if previous['status'] == 'final':
                if (fresh and fresh['status'] == 'final' and score(fresh) != score(previous)
                        and not verified_correction(previous, fresh)):
                    raise ValueError('Conflicting final score; retained previous snapshot')
                if not fresh or fresh['status'] != 'final':
                    merged[previous['event_id']] = previous
        rows = list(merged.values())
    validate(rows, code, season)
    licensed_path=Path(root)/'licensed_overlays'/f'{code}_{season}.json.gz'
    if licensed_path.exists():
        # A new community snapshot must not invalidate an independently checked
        # retained final. Check before the atomic replacement, not after it.
        from .licensed import merge as verify_licensed
        licensed_rows=json.loads(gzip.decompress(licensed_path.read_bytes()))['rows']
        verify_licensed(rows,licensed_rows)
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = dict(metadata or {}, rows=rows)
    encoded = gzip.compress(json.dumps(payload, ensure_ascii=False, allow_nan=False).encode(), mtime=0)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=target.parent, prefix=target.name+'.',
                                         suffix='.part', delete=False) as handle:
            temporary = Path(handle.name)
            handle.write(encoded)
        temporary.replace(target)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return rows
