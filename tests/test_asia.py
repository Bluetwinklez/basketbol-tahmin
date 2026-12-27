import copy,json
import numpy as np
import pandas as pd
import pytest
from bbtahmin.veri.korea import parse as parse_korea
from bbtahmin.veri.japan import parse_topics
from bbtahmin.veri.philippines import parse as parse_pba


def kbl_fixture():
    season=dict(seasonCode=47,seasonName='2025-2026',glkey='S47G01',gamedateStart='20251003',gamedateEnd='20260408')
    game=dict(seasonCode=47,seasonName1='2025-2026',glkey='S47G01',gmkey='S47G01N1',gameNo=1,
        seasonGrade=1,gameCode='01',gameDate='20251003',gameStart='1900',tcodeH='06',tcodeA='16',
        tnameH='KT',tnameA='DB',tnameFH='KT Sonicboom',tnameFA='DB Promy',isEnded=1,playingQuarter='X',
        scoreH=80,scoreA=75,isStarted=1)
    return season,game


def test_kbl_exact_senior_game_identity_and_final_status():
    season,game=kbl_fixture();d=dict(game,seasonGrade=2);live=dict(game,isEnded=0,playingQuarter='3')
    games,fixtures,aliases,excluded=parse_korea([game,d,live],{47:season},'2026-10-23T00:00Z')
    assert len(games)==1 and games[0]['ev']=='KBL_06' and games[0]['tarih_utc']==pd.Timestamp('2025-10-03T10:00Z')
    assert excluded=={'other_competitions':1,'not_final':1}
    changed=dict(game,gmkey='S48G01N1')
    with pytest.raises(ValueError,match='key conflict'):parse_korea([changed],{47:season},'2026-10-23T00:00Z')


def japan_row(gid='1',round_label='第1節'):
    return f'''<li class="list-item" id="{gid}"><div class="game"><span class="team home"><img src="/logo/ls.png"><span class="team-name">滋賀</span></span>
        <span class="home-score">85</span><span class="away-score">80</span><span class="team away"><img src="/logo/nv.png"><span class="team-name">長崎</span></span></div>
        <div class="info-arena"><span>{round_label}</span><span>Hall</span><span>19:05</span></div><div class="info-scorestate">FINAL</div></li>'''


def test_japanese_all_star_rows_excluded_and_date_carried_between_pages():
    title='<div class="champion-box"><span class="title">2025.10.03(金)</span></div>'
    first=parse_topics([title+japan_row()],2025,1,'2026-10-23T00:00Z')
    assert first[0][0]['ev']=='JP_ls' and first[0][0]['tarih_utc']==pd.Timestamp('2025-10-03T10:05Z')
    second=parse_topics([japan_row('2')],2025,1,'2026-10-23T00:00Z',first[3])
    assert len(second[0])==1
    star=parse_topics(['<div class="champion-box"><span class="title">ALL STAR</span></div>'+japan_row('3','All-Star')],2025,1,'2026-10-23T00:00Z')
    assert not star[0] and star[4]==1
    with pytest.raises(ValueError,match='another season'):parse_topics([title+japan_row()],2024,1,'2026-10-23T00:00Z')
    hachioji=parse_topics([title+japan_row().replace('/logo/ls.png','/logo/hb.png').replace('滋賀','八王子')],2025,2,'2026-10-23T00:00Z')
    assert 'Tokyo Hac' in hachioji[2]['JP_hb']['aliases']
    new_title=title.replace('2025.','2026.')
    modern=japan_row().replace('<span>第1節</span>','<span class="setu-none"></span>')
    modern_rows=parse_topics([new_title+modern],2026,1,'2026-10-23T00:00Z')[0]
    assert len(modern_rows)==1 and modern_rows[0]['competition_code']=='JP_PREMIER'
    assert parse_topics([new_title+modern],2026,2,'2026-10-23T00:00Z')[0][0]['competition_code']=='JP_ONE'
    all_star=modern.replace('class="game"','class="game game_ajst"')
    assert not parse_topics([new_title+all_star],2026,1,'2026-10-23T00:00Z')[0]


def test_pba_conference_from_row_not_url_and_away_score_orientation():
    html='''<table><tr><td data-th="Date">Oct 10, 2025</td><td data-th="Opponent">@ <a href="/team/1744/Phoenix">Phoenix</a></td>
    <td data-th="Result"><a href="/international/boxscore/2025-10-10/a/123">W, 78 - 93</a></td>
    <td data-th="Venue">Arena PBA - Philippine Cup</td></tr></table>'''
    rows,n=parse_pba(html,'431',2026,'2026-10-23T00:00Z')
    assert rows[0]['lig']=='PBA_PHI' and rows[0]['ev']=='PBA_1744' and rows[0]['dep']=='PBA_431'
    assert rows[0]['ev_skor']==78 and rows[0]['dep_skor']==93 and rows[0]['tarafsiz_saha']
    with pytest.raises(ValueError,match='W/L'):parse_pba(html.replace('W,','L,'),'431',2026,'2026-10-23T00:00Z')
    assert not parse_pba(html.replace('PBA - Philippine Cup','Friendly'),'431',2026,'2026-10-23T00:00Z')[0]


def test_non_latin_team_names_do_not_collapse_to_empty_key():
    from bbtahmin.takim_ad import anahtar
    assert anahtar('滋賀') and anahtar('滋賀')!=anahtar('長崎')
    assert anahtar('수원 KT')!=anahtar('원주 KT')
    assert anahtar('Fenerbahçe')==anahtar('Fenerbahce')


def synthetic():
    rows=[]
    for season_index in range(3):
        for i in range(170):
            rows.append(dict(mac_id=f'{season_index}_{i}',lig='KBL',sezon=f'{2021+season_index}-{str(2022+season_index)[-2:]}',
                tarih_utc=pd.Timestamp(f'{2021+season_index}-07-02T12:00Z')+pd.Timedelta(days=i),ev='H' if i%2 else 'A',
                dep='A' if i%2 else 'H',ev_skor=70+i%25,dep_skor=72+(i*3)%23,tarafsiz_saha=False))
    return pd.DataFrame(rows)


def test_older_japanese_history_is_explicit_challenger_not_silent_default(tmp_path,monkeypatch):
    from bbtahmin.asia_model import load
    monkeypatch.chdir(tmp_path)
    path=tmp_path/'data/asia';path.mkdir(parents=True)
    g=synthetic();g=g[g.ev_skor!=g.dep_skor].reset_index(drop=True)
    g['lig']='JP_B1';g.loc[0,'sezon']='2016-17'
    g.to_parquet(path/'JP_B1.parquet')
    default=load('JP_B1');expanded=load('JP_B1',expanded_history=True)
    assert len(expanded)==len(default)+1
    assert default.sezon.min()=='2021-22' and expanded.sezon.min()=='2016-17'


def test_successful_empty_schedule_revokes_old_fixtures_but_history_only_keeps_them(tmp_path,monkeypatch):
    from bbtahmin.veri.asia import save
    monkeypatch.chdir(tmp_path)
    row=dict(mac_id='KBL_1',lig='KBL',sezon='2025-26',tarih_utc=pd.Timestamp('2025-10-01T00:00Z'),
             ev='H',dep='A',ev_skor=80,dep_skor=75)
    f=dict(row,mac_id='KBL_F',status='scheduled')
    save('KBL',[row],{}, {},[f])
    path=tmp_path/'data/asia/KBL_fixtures.parquet'
    save('KBL',[row],{}, {},None)
    assert len(pd.read_parquet(path))==1
    save('KBL',[row],{}, {},[])
    assert pd.read_parquet(path).empty


def test_asian_prior_selection_and_calibration_never_use_target_outcomes():
    from bbtahmin.asia_model import fit_fold
    from bbtahmin.ozellik import build_features
    g=synthetic();x=build_features(g);a=fit_fold(g,x,'2023-24')
    changed=g.copy();mask=changed.sezon=='2023-24';changed.loc[mask,['ev_skor','dep_skor']]=[10,200]
    # Keep earlier feature rows; the target labels must never enter training/calibration/selection.
    b=fit_fold(changed,x,'2023-24')
    assert a[2:]==b[2:]
    for name in a[0]:np.testing.assert_array_equal(a[0][name],b[0][name])
    assert a[3]['selection_window_start_utc'][:4]=='2022'
    assert a[3]['calibration_games']+a[3]['selection_games']==170


def test_pba_cross_source_duplicates_and_ambiguous_matches():
    from bbtahmin.veri.asia import cross_source_pba
    g=pd.DataFrame([dict(mac_id='PBA_R1',sezon='2025-26',tarih_utc=pd.Timestamp('2026-10-01T00:00Z'),ev='H',dep='A',ev_skor=80,dep_skor=75),
        dict(mac_id='PBA_SM_x',sezon='2025-26',tarih_utc=pd.Timestamp('2026-10-01T00:00Z'),ev='A',dep='H',ev_skor=75,dep_skor=80)])
    result,links=cross_source_pba(g);assert len(result)==1 and links=={'PBA_SM_x':'PBA_R1'}
    other=g.iloc[:1].copy();other['mac_id']='PBA_R2';other['tarih_utc']=pd.Timestamp('2026-10-02T00:00Z')
    with pytest.raises(ValueError,match='Ambiguous'):cross_source_pba(pd.concat([g,other],ignore_index=True))


def pba_card(n,label,away,home,scores=('','')):
    row=lambda name,score:(f'<div class="gc-row"><span data-team-mark="{name[:3].upper()}"></span><p title="{name}">{name}</p>'
                           +(f'<span class="type-score-md">{score}</span>' if score else '')+'</div>')
    return (f'<a href="/games/00000000-0000-0000-0000-{n:012d}"><article><div class="gc-head"><span class="num">{label}</span></div>'
            +row(away,scores[0])+row(home,scores[1])+'<div class="gc-foot"><span class="truncate">Test Arena</span></div></article></a>')


def pba_page(*days):
    from bbtahmin.veri.pba_current import TITLE
    sections=''.join(f'<section id="schedule-day-{day}"><div><h2>day</h2><span>{len(cards)} <!-- -->GAME</span></div>{"".join(cards)}</section>'
                     for day,cards in days)
    return f'<html><head><title>{TITLE.replace("&","&amp;")}</title></head><body><div data-testid="season-schedule">{sections}</div></body></html>'


PHOENIX,ROS,TNT='Phoenix Super LPG Fuel Masters','Rain or Shine Elasto Painters','TNT Tropang 5G'


def test_pba_publisher_schedule_lists_away_first_and_keeps_source_campaign():
    from bbtahmin.veri.pba_current import parse
    html=pba_page(('2026-12-25',[pba_card(1,'Fri, Dec 25 · 7:00 PM',TNT,ROS)]),
                  ('2026-10-21',[pba_card(2,'FINAL/OT · Wed, Oct 21',PHOENIX,ROS,('80','75'))]))
    games,fixtures,teams,started=parse(html,'2026-10-23T07:00Z')
    game=games[0]
    assert len(games)==1 and game['sezon']=='2025-26' and game['date_precision']=='day'
    assert (game['ev'],game['dep'],game['ev_skor'],game['dep_skor'])==('PBA_938','PBA_1744',75,80)
    assert game['tarih_utc']==pd.Timestamp('2026-10-21T00:00Z') and game['mac_id'].startswith('PBA_SM_')
    assert fixtures[0]['tarih_utc']==pd.Timestamp('2026-12-25T11:00Z') and fixtures[0]['ev']=='PBA_938'
    assert teams['PBA_1744']['name']==PHOENIX and not started
    games,fixtures,_,started=parse(html,'2026-12-26T00:00Z')
    assert not fixtures and len(started)==1


def test_pba_live_game_is_started_without_result_and_keeps_the_rest():
    from bbtahmin.veri.pba_current import parse
    html=pba_page(('2026-12-27',[pba_card(1,'LIVE · Q2 00:00 · Sun, Dec 27',TNT,ROS,('41','38'))]),
                  ('2026-10-21',[pba_card(2,'FINAL · Wed, Oct 21',PHOENIX,ROS,('80','75'))]))
    games,fixtures,_,started=parse(html,'2026-12-27T13:48Z')
    assert [g['ev_skor'] for g in games]==[75] and not fixtures and len(started)==1
    for broken,captured in ((html.replace('Sun, Dec 27','Mon, Dec 28'),'2026-12-27T13:48Z'),(html,'2026-12-26T13:48Z')):
        with pytest.raises(ValueError,match='status/date'):parse(broken,captured)


@pytest.mark.parametrize('change,message',[
    (lambda h:h.replace('Governors','Commissioners'),'senior PBA'),
    (lambda h:h.replace(PHOENIX,'New Club'),'Unknown publisher team names: New Club'),
    (lambda h:h.replace('>75<','>80<'),'Invalid publisher final score'),
    (lambda h:h.replace('>75<','>0<'),'Invalid publisher final score'),
    (lambda h:h.replace('FINAL · Wed','LIVE · Wed'),'status/date'),
    (lambda h:h.replace('Wed, Oct 21','Thu, Oct 22'),'status/date'),
    (lambda h:h.replace('2026-10-21','2025-10-21'),'season'),
    (lambda h:h.replace('1 <!-- -->GAME','2 <!-- -->GAME'),'count mismatch'),
    (lambda h:h.replace('000000000001','000000000002'),'Duplicate'),
    (lambda h:h.replace('</body>','<a href="/games/x">x</a></body>'),'outside the schedule'),
])
def test_pba_publisher_rejects_unexpected_structure(change,message):
    from bbtahmin.veri.pba_current import parse
    html=pba_page(('2026-10-23',[pba_card(1,'Fri, Oct 23 · 7:00 PM',TNT,ROS)]),
                  ('2026-10-21',[pba_card(2,'FINAL · Wed, Oct 21',PHOENIX,ROS,('80','75'))]))
    with pytest.raises(ValueError,match=message):parse(change(html),'2026-10-22T07:00Z')


def test_pba_publisher_without_finals_fails():
    from bbtahmin.veri.pba_current import parse
    with pytest.raises(ValueError,match='No publisher final'):
        parse(pba_page(('2026-12-25',[pba_card(1,'Fri, Dec 25 · 7:00 PM',TNT,ROS)])),'2026-10-23T07:00Z')


def test_pba_refresh_skips_archived_games_and_keeps_stored_boxes(tmp_path,monkeypatch):
    from bbtahmin.veri import pba_current as source
    monkeypatch.chdir(tmp_path);root=tmp_path/'data/asia';root.mkdir(parents=True)
    boxes=root/'PBA_GOV_player_boxes.parquet'
    pd.DataFrame([dict(mac_id='old',team='PBA_938',player_id='kept')]).to_parquet(boxes);before=boxes.read_bytes()
    archived=dict(mac_id='PBA_R1',lig='PBA_GOV',sezon='2025-26',tarih_utc=pd.Timestamp('2026-10-21T00:00Z'),
                  ev='PBA_1744',dep='PBA_938',ev_skor=80,dep_skor=75)
    pd.DataFrame([archived]).to_parquet(root/'PBA_GOV.parquet')
    html=pba_page(('2026-10-23',[pba_card(1,'FINAL · Fri, Oct 23',TNT,ROS,('90','99'))]),
                  ('2026-10-21',[pba_card(2,'FINAL · Wed, Oct 21',PHOENIX,ROS,('80','75'))]))
    monkeypatch.setattr(source,'fetch',lambda *a,**k:html)
    source.collect();source.collect()
    g=pd.read_parquet(root/'PBA_GOV.parquet')
    assert len(g)==2 and 'PBA_R1' in set(g.mac_id) and boxes.read_bytes()==before
    report=json.loads((tmp_path/'docs/kanit/asia_data/PBA_GOV_collection.json').read_text(encoding='utf8'))
    assert report['new_final_games']==0 and report['player_boxes'].startswith('Not refreshed')
    html=html.replace('>75<','>74<')
    with pytest.raises(ValueError,match='disagrees'):source.collect()


def japan_archive(code,identity):
    """Three synthetic seasons; identity is stored on the 2026-27 rows."""
    rng=np.random.default_rng(3);rows=[]
    for season,start,days in (('2024-25','2024-10-01',60),('2025-26','2025-10-01',45),('2026-27','2026-10-01',20)):
        for day in range(days):
            order=rng.permutation(6)
            for i in range(3):
                home,away=(f'JP_{order[2*i+k]}' for k in (0,1));margin=int(rng.integers(1,20))*(1 if rng.random()<.6 else -1)
                current=season=='2026-27'
                rows.append(dict(mac_id=f'{code}_{len(rows):05d}',lig=code,sezon=season,
                    tarih_utc=pd.Timestamp(start,tz='UTC')+pd.Timedelta(days=2*day,hours=5+i),ev=home,dep=away,
                    ev_skor=80+max(margin,0),dep_skor=80-min(margin,0),tarafsiz_saha=False,
                    competition_code=identity[0] if current else code,source_division=identity[1],source_event=identity[2]))
    return pd.DataFrame(rows)


def write_japan(tmp_path,monkeypatch,code,games):
    monkeypatch.chdir(tmp_path);(tmp_path/'data/asia').mkdir(parents=True,exist_ok=True)
    games.to_parquet(tmp_path/f'data/asia/{code}.parquet')
    (tmp_path/f'data/asia/{code}_teams.json').write_text(json.dumps({f'JP_{i}':{} for i in range(6)}))


@pytest.mark.parametrize('code,identity',[('JP_B1',('JP_PREMIER',1,2)),('JP_B2',('JP_ONE',2,7))])
def test_reorganised_japan_is_served_for_the_validated_competition_only(tmp_path,monkeypatch,code,identity):
    from bbtahmin.asia_model import predict,walk_forward
    games=japan_archive(code,identity);write_japan(tmp_path,monkeypatch,code,games)
    result=predict(code,'JP_0','JP_1','2026-12-25T10:00Z')
    assert 0<result['ev_kazanir']<1 and result['selection']['season']=='2026-27'
    assert '2026-27' in set(walk_forward(code)[0].sezon)
    with pytest.raises(ValueError,match='2026-27 only, not 2027-28'):
        predict(code,'JP_0','JP_1','2027-10-02T10:00Z')


@pytest.mark.parametrize('change',[dict(competition_code='JP_B1'),dict(competition_code='JP_ONE'),
                                   dict(source_event=7),dict(source_division=2),dict(competition_code=None)])
def test_reorganised_japan_refuses_other_competition_rows(tmp_path,monkeypatch,change):
    from bbtahmin.asia_model import predict,walk_forward
    games=japan_archive('JP_B1',('JP_PREMIER',1,2))
    # One foreign row in the season is enough.
    games.loc[games.index[-1],list(change)]=list(change.values())
    write_japan(tmp_path,monkeypatch,'JP_B1',games)
    with pytest.raises(ValueError,match='not the validated'):
        predict('JP_B1','JP_0','JP_1','2026-12-25T10:00Z')
    out,_,skipped=walk_forward('JP_B1')
    assert [s['season'] for s in skipped]==['2026-27'] and (out.empty or '2026-27' not in set(out.sezon))
    games=games.drop(columns='competition_code');write_japan(tmp_path,monkeypatch,'JP_B1',games)
    with pytest.raises(ValueError,match='not the validated'):
        predict('JP_B1','JP_0','JP_1','2026-12-25T10:00Z')


def test_daily_run_freezes_a_reorganised_japanese_fixture(tmp_path,monkeypatch):
    import shutil
    from pathlib import Path
    from bbtahmin import daily
    from bbtahmin.prospective import prediction_source_paths
    repository=Path(__file__).resolve().parents[1]
    games=japan_archive('JP_B1',('JP_PREMIER',1,2))
    write_japan(tmp_path,monkeypatch,'JP_B1',games)
    fixture=dict(games.iloc[-1][['lig','sezon','competition_code','source_division','source_event']],
        mac_id='JP_B1_99999',tarih_utc=pd.Timestamp('2026-11-11T10:05Z'),ev='JP_0',dep='JP_1',status='scheduled',
        captured_at_utc='2026-11-10T06:00:00+00:00',source_url='https://www.bleague.jp/game_detail/?ScheduleKey=99999')
    pd.DataFrame([fixture]).to_parquet(tmp_path/'data/asia/JP_B1_fixtures.parquet')
    # A frozen record hashes the source tree of the working directory.
    for source in (*repository.glob('src/bbtahmin/**/*.py'),*repository.glob('scripts/*.py'),*prediction_source_paths(repository)):
        target=tmp_path/source.relative_to(repository);target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(source,target)
    report=daily.run(['JP_B1'],now='2026-11-10T12:00Z')
    assert not report['skipped']
    entry,=report['upcoming']
    assert entry['record_status']=='new_immutable'
    assert entry['prediction']['model'].startswith('asia-separate-prior-policy-v1/')
    assert entry['prediction']['selection_eligible'] is True
