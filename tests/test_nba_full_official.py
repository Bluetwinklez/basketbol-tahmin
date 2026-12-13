from datetime import date

import pandas as pd
import pytest

from scripts.audit_nba_full_official import compare


def sources():
    day = date(2026, 12, 5)
    tip = pd.Timestamp('2026-12-06T00:00Z')
    end = pd.Timestamp('2026-12-06T02:45Z')
    clock = pd.Timestamp('2026-12-06T05:00Z')
    results = {(day,'BOS','DET'):dict(ev_skor=117, dep_skor=103, tarafsiz_saha=False,
                                    tarih_utc=tip+pd.Timedelta(minutes=20), source_event_id='2001')}
    official = [('0022600123','BOS','DET',117,103,tip,end,False)]
    return day, results, official, clock


def test_reconciles_exact_side_and_score_but_records_small_tip_delta():
    day, media, rows, clock = sources()
    assert compare(day, rows, media, clock) == [
        {'nba_id':'0022600123','espn_id':'2001','tip_delta_minutes':20.}]


@pytest.mark.parametrize(('field','bad'), [('ev_skor', 119), ('tarafsiz_saha', True),
                                          ('tarih_utc', pd.Timestamp('2026-12-06T01:01Z'))])
def test_mismatch_is_not_counted(field, bad):
    day, media, rows, clock = sources()
    next(iter(media.values()))[field] = bad
    with pytest.raises(ValueError):
        compare(day, rows, media, clock)


def test_partial_duplicate_and_unobserved_finals_are_rejected():
    day, media, [row], clock = sources()
    for rows in ([], [row,row], [(*row[:6], clock+pd.Timedelta(seconds=1), row[7])]):
        with pytest.raises(ValueError):
            compare(day, rows, media, clock)


def test_missing_historical_end_requires_independent_official_detail(tmp_path):
    import json

    day, media, [row], clock = sources()
    clock += pd.Timedelta(days=3)
    historical = (*row[:6], pd.Timestamp('0001-01-01T00:00:00Z'), row[7])
    detail = tmp_path/'0022600123.html'
    def save(score):
        game = dict(gameId=row[0], gameStatus=3, isNeutral=False, gameTimeUTC=row[5].isoformat(),
                    homeTeam={'teamTricode':'BOS','score':score}, awayTeam={'teamTricode':'DET','score':103})
        doc = {'props':{'pageProps':{'game':game}}}
        detail.write_text('<script id="__NEXT_DATA__">'+json.dumps(doc)+'</script>', encoding='utf-8')
    save(117)
    [out] = compare(day, [historical], media, clock, tmp_path)
    assert out['detail_status'] == 'final' and 'end_utc' not in out
    save(119)
    with pytest.raises(ValueError, match='does not validate'):
        compare(day, [historical], media, clock, tmp_path)
    with pytest.raises(ValueError, match='Invalid historical NBA end'):
        compare(day, [historical], media, clock-pd.Timedelta(days=3), tmp_path)
