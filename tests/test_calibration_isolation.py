import hashlib
import json

import pytest

from scripts.compare_regional_calibration import RAW, SIGMOID, compare, evaluate_pinned


def rows():
    result=[]
    for i, (season, day, y) in enumerate([
        ('24','2024-10-01',1),('24','2024-10-02',0),
        ('25','2025-10-01',1),('25','2025-10-02',0),
    ]):
        for name, p in [('reference',.52),(RAW,.55),(SIGMOID,.58)]:
            result.append(dict(variant=name,event_id=f'game{i}',season=season,day=day,
                               league='TR_BSL',y=y,p=[1-p,p]))
    return result


def test_reports_calibration_separately_by_season_and_coverage():
    result=compare(rows())
    p=result['pooled']['isolated_calibration']
    assert p['games']==4 and p['day_blocks']==4
    assert set(result['by_season'])=={'24','25'}
    assert p['equal_coverage'][0]['variant']==RAW
    assert p['equal_coverage'][4]['variant']==SIGMOID
    assert all(s['isolated_calibration']['games']==2 for s in result['by_season'].values())


@pytest.mark.parametrize('change', ['outcome','omit','duplicate','season'])
def test_rejects_cohort_mismatch(change):
    data=rows()
    if change=='outcome':
        data[-1]['y']=1
    elif change=='omit':
        data.pop()
    elif change=='season':
        data[-1]['season']='other'
    else:
        data.append(data[-1])
    with pytest.raises(ValueError,match='fixtures and outcomes|Duplicate'):
        compare(data)


def test_requires_sha_before_scoring(tmp_path):
    original=rows()
    src=tmp_path/'pairs.jsonl'
    src.write_text(''.join(json.dumps(r)+'\n' for r in original))
    fixture=compare(original)
    baseline=tmp_path/'known.json'
    baseline.write_text(json.dumps(dict(brier_convention='two-class sum',leagues=[
        dict(league='TR_BSL', paired_rows_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),
             archive_sha256='archive',summary=fixture['pooled']['scores'],
             by_season={s:r['scores'] for s,r in fixture['by_season'].items()})])))
    assert evaluate_pinned(src,baseline,'TR_BSL')['pooled']['isolated_calibration']['games']==4
    src.write_text(src.read_text()+'\n')
    with pytest.raises(ValueError,match='SHA-256'):
        evaluate_pinned(src, baseline, 'TR_BSL')
