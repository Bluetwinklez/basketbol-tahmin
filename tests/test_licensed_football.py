import copy
import importlib.util
from pathlib import Path

import pandas as pd
import pytest

from bbtahmin.football.licensed import merge


def base():
    return dict(event_id='x',league='EN1',season='2026-27',date='2026-10-24',home='a',away='b',status='scheduled',home_goals=None,away_goals=None)


def overlay():
    return dict(base(),status='final',home_goals=2,away_goals=1,license='CC-BY-SA-4.0',
                source_kind='wikipedia_CC_BY_SA_independently_checked',source_url='https://en.wikipedia.org/wiki/Season',
                fixture_verification_url='https://www.espn.com/soccer/game/_/gameId/1',attribution='Wikipedia contributors',
                source_sha256='a'*64,actual_start_utc='2026-10-24T19:00Z',captured_at_utc='2026-10-25T12:00Z')


def test_overlay_preserves_original_and_rejects_identity_or_final_conflicts():
    original=base();new=merge([original],[overlay()])
    assert original['status']=='scheduled' and new[0]['status']=='final'
    for changed in (dict(overlay(),date='2026-10-23'),dict(overlay(),license='CC0'),dict(overlay(),actual_start_utc='2026-10-25T00:00Z')):
        with pytest.raises(ValueError):merge([original],[changed])
    with pytest.raises(ValueError):merge([dict(original,status='final',home_goals=0,away_goals=0)],[overlay()])
    corrected=dict(overlay(),date='2026-10-23',original_date='2026-10-24',date_correction_verified=True,actual_start_utc='2026-10-23T19:00Z')
    assert merge([original],[corrected])[0]['date']=='2026-10-23'


def test_licensed_scores_need_independent_exact_score_and_date():
    spec=importlib.util.spec_from_file_location('licensed_collect',Path(__file__).parents[1]/'scripts/collect_licensed_football.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    source=dict(license='CC-BY-SA-4.0',league='EN1',season='2026-27',captured_at_utc='2026-10-25T12:00Z',
                source_url='https://en.wikipedia.org/wiki/Season',license_url='https://creativecommons.org/licenses/by-sa/4.0/',sha256='a'*64,
                rows=[dict(home_name='A',away_name='B',home_goals=2,away_goals=1)])
    obs=dict(overlay(),home_name='A',away_name='B',start_utc='2026-10-24T19:00Z',captured_at='2026-10-25T12:00Z',
             source_url='https://www.espn.com/soccer/game/_/gameId/1',home_score=2,away_score=1)
    review=dict(status='confirmed',event_id='x',observation=obs)
    rows,_=module.build(pd.DataFrame([base()]),source,[review],'2026-10-25T13:00Z')
    assert rows[0]['home_goals']==2
    review['observation']=dict(obs,home_score=3)
    with pytest.raises(ValueError,match='score conflict'):module.build(pd.DataFrame([base()]),source,[review],'2026-10-25T13:00Z')


def test_validated_final_survives_source_omission_and_reissued_date_id():
    assert merge([],[overlay()])[0]['event_id']=='x'
    reissued=dict(base(),event_id='new-date-hash')
    retained=merge([reissued],[overlay()])
    assert len(retained)==1 and retained[0]['event_id']=='x'
    assert retained[0]['event_aliases']==['new-date-hash']
    with pytest.raises(ValueError):merge([dict(reissued,status='final',home_goals=0,away_goals=0)],[overlay()])


def test_reviewed_score_conflict_skips_only_the_exact_source_row():
    from scripts.collect_licensed_football import build

    publisher_url = overlay()['fixture_verification_url']
    source_url = overlay()['source_url']
    official_url = 'https://example.org/official-result'
    source = dict(license='CC-BY-SA-4.0', league='EN1', season='2026-27',
                  captured_at_utc='2026-10-25T12:00Z', source_url=source_url,
                  license_url='https://creativecommons.org/licenses/by-sa/4.0/', sha256='a'*64,
                  rows=[dict(home_name='A', away_name='B', home_goals=4, away_goals=0),
                        dict(home_name='C', away_name='D', home_goals=2, away_goals=1)])
    first = dict(overlay(), home_name='A', away_name='B', start_utc='2026-10-24T19:00Z',
                 captured_at='2026-10-25T12:00Z', source_url=publisher_url, home_score=2, away_score=0)
    second = dict(first, event_id='y', home_name='C', away_name='D', away_score=1)
    reviews = [dict(status='confirmed', event_id=item['event_id'], observation=item)
               for item in (first, second)]
    frame = pd.DataFrame([base(), dict(base(), event_id='y', home='c', away='d')])
    conflict = dict(date='2026-10-24', licensed_source_url=source_url, publisher_url=publisher_url,
                    licensed_score=[4, 0], publisher_score=[2, 0])
    score_reviews = {'x': dict(observed_conflict=conflict, official_source_url=official_url)}

    rows, skipped = build(frame, source, reviews, '2026-10-25T13:00Z', score_reviews=score_reviews)
    assert [row['event_id'] for row in rows] == ['y']
    assert skipped == [dict(event_id='x', reason='Reviewed licensed score conflict',
                            official_source_url=official_url, **conflict)]

    source['rows'][0]['home_goals'] = 3
    with pytest.raises(ValueError, match='score conflict: x'):
        build(frame, source, reviews, '2026-10-25T13:00Z', score_reviews=score_reviews)

    source['rows'][0]['home_goals'] = 2
    rows, skipped = build(frame, source, reviews, '2026-10-25T13:00Z', score_reviews=score_reviews)
    assert [row['event_id'] for row in rows] == ['x', 'y']
    assert not skipped


def test_conflicting_new_base_snapshot_retains_previous_bytes(tmp_path):
    from bbtahmin.football.storage import save
    save([base()],'EN1','2026-27',tmp_path)
    save([overlay()],'EN1','2026-27',tmp_path/'licensed_overlays')
    path=tmp_path/'EN1_2026-27.json.gz';original=path.read_bytes()
    with pytest.raises(ValueError):save([dict(base(),status='final',home_goals=0,away_goals=0)],'EN1','2026-27',tmp_path)
    assert path.read_bytes()==original


def test_italian_calendar_uses_ordered_first_leg_scores_and_received_date():
    from scripts.inspect_wikipedia_football import parse_italian_super_lig

    raw='''<a href="https://creativecommons.org/licenses/by-sa/4.0/deed.it">CC</a>
    <table><tr><td>andata (12ª)</td><td>12ª giornata</td><td>ritorno (29ª)</td></tr>
    <tr><td rowspan="2">22 nov.</td><td>2-4</td><td>Konyaspor-Beşiktaş</td><td>1-0</td><td rowspan="2">-</td></tr>
    <tr><td>0-1</td><td>Erzurumspor-Göztepe</td><td>3-2</td></tr></table>'''.encode()
    scores=parse_italian_super_lig(raw,2026,(12,))
    assert scores==[
        dict(home_name='Konyaspor',away_name='Beşiktaş',home_goals=2,away_goals=4,date='2026-11-22'),
        dict(home_name='Erzurumspor',away_name='Göztepe',home_goals=0,away_goals=1,date='2026-11-22'),
    ]


def test_spanish_calendar_keeps_shared_fixture_date_and_scopes_provenance():
    from bbtahmin.football.licensed import licensed_page
    from scripts.inspect_wikipedia_football import parse_spanish_primeira_liga

    raw = """<a href="https://creativecommons.org/licenses/by-sa/4.0/deed.es">CC</a>
    <table><tr><th colspan="6">Jornada 10</th></tr>
    <tr><th>Local</th><th>Resultado</th><th>Visitante</th><th>Estadio</th><th>Fecha</th><th>Hora</th></tr>
    <tr><td>Moreirense</td><td>2 – 1</td><td>Estrela</td><td>G</td><td rowspan="2">31 de octubre</td><td>15:30</td></tr>
    <tr><td>Porto</td><td>4 – 0</td><td>Estoril</td><td>D</td><td>20:30</td></tr>
    <tr><td>A</td><td>–</td><td>B</td><td>G</td><td>1 de noviembre</td><td>15:30</td></tr>
    </table>""".encode()
    assert parse_spanish_primeira_liga(raw, 2026, 10) == [
        dict(home_name="Moreirense", away_name="Estrela", home_goals=2, away_goals=1, date="2026-10-31"),
        dict(home_name="Porto", away_name="Estoril", home_goals=4, away_goals=0, date="2026-10-31"),
    ]
    source = dict(league="PT1", season="2026-27", source_url="https://es.wikipedia.org/wiki/Primeira_Liga_2026-27")
    assert licensed_page(source)
    assert not licensed_page(dict(source, season="2025-26"))
    assert not licensed_page(dict(source, league="ES1"))


def test_retained_final_is_added_only_for_fixtures_still_without_a_score():
    import sys
    sys.path.insert(0, 'scripts')
    from collect_licensed_football import with_retained_finals

    def fact(event, captured='2026-12-22T22:00:00+00:00', home=3):
        return dict(provider_event_id=event, league='PT1', event_id=event, start_utc='2026-12-22T20:15:00+00:00',
                    captured_at=captured, home_name='A', away_name='B', status='final', home_score=home, away_score=1)
    evidence = dict(spec='football-settlement-evidence-v1', fixtures={
        'PT1:late': [fact('late')], 'PT1:covered': [fact('covered')], 'PT1:done': [fact('done')],
        'PT1:future': [fact('future', captured='2026-12-25T00:00:00+00:00')],
        'PT1:disputed': [fact('disputed'), fact('disputed', captured='2026-12-23T00:00:00+00:00', home=2)]})
    latest = [dict(status='unconfirmed', event_id='covered')]
    result = with_retained_finals(latest, evidence, '2026-12-24T00:00:00+00:00', {'done'})
    assert result[:1] == latest and latest == [dict(status='unconfirmed', event_id='covered')]
    assert [(row['status'], row['event_id'], row['observation']['home_score']) for row in result[1:]] == [
        ('confirmed', 'late', 3)]


def test_italian_fallback_checks_provenance_and_only_fills_recent_unresolved():
    import hashlib
    from scripts.collect_licensed_football import build_italian_tr1_fallback
    from scripts.inspect_wikipedia_football import ITALIAN_TR1_FORMAT, italian_tr1_url, parse_italian_tr1_available

    raw = b'''<a href="https://creativecommons.org/licenses/by-sa/4.0/deed.it">CC</a>
    <table><tr><td>andata (16\xc2\xaa)</td><td>16\xc2\xaa giornata</td><td>ritorno (33\xc2\xaa)</td></tr>
    <tr><td rowspan="1">20 dic.</td><td>2-1</td><td>A-B</td><td>-</td><td rowspan="1">-</td></tr></table>'''
    rows, rounds, rejected = parse_italian_tr1_available(raw, 2026)
    assert rounds == [16] and len(rejected) == 16 and len(rows) == 1
    src = dict(format=ITALIAN_TR1_FORMAT, league="TR1", season="2026-27", source_url=italian_tr1_url(2026),
               captured_at_utc="2026-12-25T12:00Z", sha256=hashlib.sha256(raw).hexdigest(),
               license="CC-BY-SA-4.0", license_url="https://creativecommons.org/licenses/by-sa/4.0/",
               rows=rows, rounds=rounds, rejected_rounds=rejected)
    row = dict(base(), league="TR1", date="2026-12-20", status="unverified")
    f = pd.DataFrame([row])
    review = dict(event_id="x", status="confirmed", observation=dict(league="TR1", status="final",
                  start_utc="2026-12-20T19:00Z", captured_at="2026-12-21T12:00Z", home_name="A",
                  away_name="B", home_score=2, away_score=1, source_url="https://www.espn.com/soccer/game/_/gameId/1"))
    args = (src, raw, [review], "2026-12-25T13:00Z", {})
    recovered, skipped = build_italian_tr1_fallback(f, f, *args)
    assert len(recovered)==1 and recovered[0]["home_goals"]==2 and not skipped
    assert build_italian_tr1_fallback(f, pd.DataFrame([dict(row, status="final")]), *args)==([], [])
    assert build_italian_tr1_fallback(f, pd.DataFrame([dict(row, date="2026-11-01")]), *args)==([], [])
    for bad in (dict(src, sha256="bad"), dict(src, source_url="https://wrong.example/"),
                dict(src, captured_at_utc="2026-12-20T12:00Z"), dict(src, rows=[])):
        with pytest.raises(ValueError):
            build_italian_tr1_fallback(f, f, bad, *args[1:])
