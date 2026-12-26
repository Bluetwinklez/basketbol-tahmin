from io import BytesIO

import pytest
from openpyxl import Workbook

from bbtahmin.veri.ukraine import parse_export


TEAMS = {'Home': 'UKR_111', 'Away': 'UKR_222'}
CAPTURED = '2026-12-15T10:45:00Z'
URL = 'https://example.test/ukraine.xlsx'


def book(*rows):
    wb = Workbook()
    sheet = wb.active
    sheet.append(['SuperLeague', '2026-2027'])
    sheet.append(['id', 'weekday', 'date', 'time', 'home team', 'away team', 'arena', 'score'])
    for row in rows:
        sheet.append(row)
    output = BytesIO()
    wb.save(output)
    wb.close()
    return output.getvalue()


def row(number, day=None, clock=None, points='0-0'):
    return (number, 'Thursday', day, clock, 'Home', 'Away', 'Arena', points)


def test_undated_scoreless_placeholder_does_not_block_dated_fixture():
    raw = book(row(72), row(73, '17/12/2026', '17:30:00'))
    diagnostics = {}
    finals, fixtures = parse_export(raw, 2026, TEAMS, CAPTURED, URL, scheduled=True,
                                    diagnostics=diagnostics)
    assert diagnostics == {'undated_placeholders': 1}
    assert not finals
    assert [f['mac_id'] for f in fixtures] == ['UKR_2026_N73_UKR_111_UKR_222']
    assert fixtures[0]['tarih_utc'].isoformat() == '2026-12-17T15:30:00+00:00'
    assert fixtures[0]['status'] == 'scheduled'


@pytest.mark.parametrize(('broken', 'scheduled'), [
    (row(72, points='88-67'), True),
    (row(72), False),
    (row(72, '17/12/2026'), True),
    (row(72, clock='17:30:00'), True),
    (row(72, 'not a date', '17:30:00'), True),
    (row(72, points=None), True),
])
def test_other_invalid_dates_remain_source_errors(broken, scheduled):
    with pytest.raises(ValueError):
        parse_export(book(broken), 2026, TEAMS, CAPTURED, URL, scheduled=scheduled)


def test_undated_row_still_participates_in_identity_checks():
    raw = book(row(72), row(72, '17/12/2026', '17:30:00'))
    with pytest.raises(ValueError, match='Duplicate FBU fixture identity'):
        parse_export(raw, 2026, TEAMS, CAPTURED, URL, scheduled=True)
