from copy import deepcopy
import json

import pandas as pd
import pytest

from scripts.evaluate_bsl_freshness import CAPTURE, run, study_inputs


def final(gid='1', minutes='18:00', date='2026-12-06'):
    return dict(provider_id=gid, home='TR_BSL_1', away='TR_BSL_2',
                status='final', start_utc=f'{date}T{minutes}:00Z',
                fixture_score=[90, 81], standings_score=[90, 81])


def future(gid='2'):
    return dict(provider_id=gid, home='TR_BSL_2', away='TR_BSL_1',
                status='scheduled', start_utc='2026-12-07T16:00:00Z')


@pytest.fixture
def example():
    return dict(observed_at='2026-12-07T13:45:00Z', games=[final(), future()])


@pytest.fixture
def archive():
    return pd.DataFrame([dict(tarih_utc=pd.Timestamp('2026-12-05', tz='UTC'),
                              ev='TR_BSL_1', dep='TR_BSL_2', ev_skor=85, dep_skor=78)])


def prepare(a, c):
    return study_inputs(a, c, {'TR_BSL_1', 'TR_BSL_2'})


def test_missing_recent_final_added_without_modifying_archive(example, archive):
    original = archive.copy(deep=True)
    baseline, added, query, matched, skipped = prepare(archive, example)
    pd.testing.assert_frame_equal(archive, original)
    assert len(baseline) == 1 and matched == skipped == 0
    assert [r['provider_id'] for r in added] == ['1']
    assert added[0]['ev_skor'] == 90
    assert pd.isna(query[0]['ev_skor']) and pd.isna(query[0]['dep_skor'])


def test_matching_day_precision_final_is_not_double_counted(example, archive):
    archive['tarih_utc'] = pd.Timestamp('2026-12-06T00:00:00Z')
    archive.loc[0, ['ev_skor', 'dep_skor']] = [90, 81]
    _, added, _, matched, skipped = prepare(archive, example)
    assert not added and matched == 1 and skipped == 0


def test_current_archive_conflict_rejected(example, archive):
    archive['tarih_utc'] = pd.Timestamp('2026-12-06T00:00:00Z')
    with pytest.raises(ValueError, match='tracked archive'):
        prepare(archive, example)


@pytest.mark.parametrize('value', [[89, 81], [0, 0], [90, 90], ['90', 81]])
def test_source_disagreement_or_bad_scores_rejected(value, example, archive):
    example['games'][0]['standings_score'] = value
    with pytest.raises(ValueError):
        prepare(archive, example)


def test_final_without_matching_standings_skipped(example, archive):
    del example['games'][0]['standings_score']
    _, added, _, matched, skipped = prepare(archive, example)
    assert not added and matched == 0 and skipped == 1


@pytest.mark.parametrize('update', [
    {'start_utc': '2026-12-07T09:00:00Z'},
    {'start_utc': '2026-12-08T09:00:00Z'},
    {'start_utc': '2026-12-06T09:00:00'},
    {'start_utc': '2025-12-06T09:00:00Z'},
    {'home': 'TR_BSL_UNKNOWN'},
])
def test_unsafe_finals_rejected(update, example, archive):
    example['games'][0].update(update)
    with pytest.raises(ValueError):
        prepare(archive, example)


@pytest.mark.parametrize('copy', [final(), final(gid='3'), dict(future('4'), fixture_score=[91, 89]),
                                  dict(future('4'), start_utc='2026-12-07T13:45:00Z')])
def test_duplicate_or_ineligible_fixture_rejected(copy, example, archive):
    example['games'].append(copy)
    with pytest.raises(ValueError):
        prepare(archive, example)


def test_archive_study_refuses_to_rebase_inputs_silently():
    source = json.loads(CAPTURE.read_text(encoding='utf8'))
    altered = deepcopy(source)
    altered['archive_sha256'] = '0' * 64
    with pytest.raises(ValueError, match='exact archive revision'):
        run(altered)


def test_same_day_or_future_archive_outcomes_cannot_enter_baseline(example, archive):
    future_row = archive.copy()
    future_row['tarih_utc'] = pd.Timestamp('2026-12-31T00:00:00Z')
    day_row = archive.copy()
    day_row['tarih_utc'] = pd.Timestamp('2026-12-07T01:00:00Z')
    joined = pd.concat([archive, day_row, future_row])
    baseline, added, queries, *_ = prepare(joined, example)
    assert len(baseline) == 1
    assert len(added) == len(queries) == 1
