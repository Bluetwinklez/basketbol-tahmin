import hashlib
import json
from io import BytesIO
from pathlib import Path
from urllib.error import URLError

import pandas as pd
import pytest

from bbtahmin.veri import cba


TEAMS = ['287', '372', '742', '93', *map(str, range(100, 114))]


def row(opponent, event=None, away=False):
    result = ('Scheduled' if event is None else
              f'<a href="/international/boxscore/date/game/{event}">'
              f'{"L" if away else "W"}, 95 - 85</a>')
    sign = '@' if away else ''
    return (f'<tr><td data-th="Date">Oct 13, 2026</td><td data-th="Opponent">'
            f'{sign} <a href="/team/{opponent}/Club">Club</a></td>'
            f'<td data-th="Result">{result}</td></tr>')


def page(team, final=False):
    return f'<table>{row("372" if team == "287" else "287", "1000" if final else None, team == "372")}</table>'


def write_cache(path, html):
    dest = cba.ROOT / (hashlib.sha256(path.encode()).hexdigest() + '.html')
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(html, encoding='utf8')
    return dest


@pytest.fixture
def source(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "data").mkdir()
    monkeypatch.setattr(cba, 'ROOT', tmp_path / 'cache')
    seed = cba.PREFIX + '/team/287/Beijing-Shougang/schedule/2026'
    write_cache(seed, '<select>' + ''.join(
        f'<option value="{cba.PREFIX}/team/{team}/{team}/schedule/2026">Team {team}</option>'
        for team in TEAMS) + '</select>')
    return seed


def test_collect_refetches_warm_active_boards(source, monkeypatch):
    monkeypatch.setattr(cba, "active_end_year", lambda: 2027, raising=False)
    for team in TEAMS:
        write_cache(cba.PREFIX + f'/team/{team}/{team}/schedule/2027', page(team))
    # One already-verified row guards against the old collector silently
    # succeeding on historical data while using the old active cache.
    historic = page('287', True).replace('Oct 13, 2026', 'Oct 13, 2025').replace('/1000', '/900')
    write_cache(cba.PREFIX + '/team/287/287/schedule/2026', historic)
    for team in TEAMS[1:]:
        write_cache(cba.PREFIX + f'/team/{team}/{team}/schedule/2026',
                    page(team).replace('Oct 13, 2026', 'Oct 13, 2025'))
    calls = []

    def serve(request, **kwargs):
        path = request.full_url
        team = path.split('/team/')[1].split('/')[0]
        calls.append(path)
        return BytesIO(page(team, team in ('287', '372')).encode())

    monkeypatch.setattr(cba.urllib.request, 'urlopen', serve)
    result = cba.collect(first=2026, last=2027)
    assert set(result.mac_id) == {'CBA_R900', 'CBA_R1000'}
    assert len(calls) == len(TEAMS) and all(path.endswith('/2027') for path in calls)

    def offline(*args, **kwargs):
        raise URLError('temporary source failure')

    monkeypatch.setattr(cba.urllib.request, 'urlopen', offline)
    preserved = cba.collect(first=2026, last=2027)
    assert set(preserved.mac_id) == {'CBA_R900', 'CBA_R1000'}
    report = json.loads(Path('docs/kanit/cba/collection.json').read_text(encoding='utf8'))
    assert len(report['errors']) == len(TEAMS)
    assert all(err['year'] == 2027 for err in report['errors'])


@pytest.mark.parametrize('bad', ['truncated', 'non_schedule', 'row_removed', 'score_changed'])
def test_active_invalid_response_keeps_existing_bytes(source, monkeypatch, bad):
    path = cba.PREFIX + '/team/287/287/schedule/2027'
    original = page('287', True)
    cached = write_cache(path, original)
    if bad == 'truncated':
        response = BytesIO(original.encode())
        response.length = 20
    elif bad == 'non_schedule':
        response = BytesIO(b'<html>maintenance</html>')
    elif bad == 'row_removed':
        response = BytesIO(page('287').encode())
    else:
        response = BytesIO(original.replace('95 - 85', '96 - 85').encode())
    monkeypatch.setattr(cba.urllib.request, 'urlopen', lambda *a, **kw: response)
    with pytest.raises(ValueError):
        cba.fetch_schedule('287', '287', 2027, refresh=True)
    assert cached.read_bytes() == original.encode()
    assert not list(cached.parent.glob('*.part'))


@pytest.mark.parametrize(('day', 'year'), [('2027-06-30', 2027), ('2027-07-01', 2028)])
def test_calendar_season_boundary(day, year):
    assert cba.active_end_year(pd.Timestamp(day, tz='Asia/Shanghai')) == year
