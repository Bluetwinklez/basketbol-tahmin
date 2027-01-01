"""Fill exact existing fixture dates using licensed, independently checked scores.

Scores come from CC BY-SA Wikipedia matrices. Existing CC0 fixture dates must
also match a unique publisher final and its score. No dates or scores guessed;
unreviewed conflicts retain the entire prior league overlay. A reviewed score
conflict excludes only the identified source row. Originals remain untouched.
"""
import gzip
import hashlib
import json
from pathlib import Path

import pandas as pd

from bbtahmin.football.data import ROOT,key,load,write_json
from bbtahmin.football.fixture_confirmation import SETTLEMENT_FILE,read_settlement_evidence,settlement_finals
from bbtahmin.football.licensed import merge
from bbtahmin.football.storage import save
from bbtahmin.quality import timestamp


WIKI_ALIASES={
    'DE1':{'Mainz 05':'Mainz','SC Paderborn':'SC Paderborn 07','Union Berlin':'1. FC Union Berlin'},
    'EN1':{'Bournemouth':'AFC Bournemouth'},'ES1':{'Deportivo A Coruña':'Deportivo','Athletic Bilbao':'Athletic Club'},
    'FR1':{'Auxerre':'AJ Auxerre','Le Havre':'Le Havre AC','Monaco':'AS Monaco','Rennes':'Stade Rennais'},
    'IT1':{'Inter Milan':'Internazionale','Roma':'AS Roma'},
    'NL1':{'AZ':'AZ Alkmaar','Ajax':'Ajax Amsterdam','Cambuur':'SC Cambuur','Feyenoord':'Feyenoord Rotterdam',
           'Groningen':'FC Groningen','NEC':'NEC Nijmegen','Twente':'FC Twente','Utrecht':'FC Utrecht'},
    'PT1':{'Estoril Praia':'Estoril','Estrela da Amadora':'Estrela','Famalicão':'FC Famalicao','Nacional':'C.D. Nacional','Porto':'FC Porto'},
    'TR1':{'Amedspor':'Amed SFK','Başakşehir':'Istanbul Basaksehir','Erzurumspor':'Erzurum BB','Gaziantep':'Gaziantep FK','Rizespor':'Caykur Rizespor','Çorum':'Çorum FK'}}


def build(frame,source,reviews,now,aliases=None,*,score_reviews=None):
    now=timestamp(now)
    frame=frame.astype(object).where(pd.notna(frame),None)
    if source['license']!='CC-BY-SA-4.0' or timestamp(source['captured_at_utc'])>now:
        raise ValueError('Valid licensed source capture required')
    lookup={}
    links={key(k):key(v) for k,v in {**(aliases or {}),**WIKI_ALIASES.get(source['league'],{})}.items()}
    for r in source['rows']:
        pair=tuple(links.get(key(r[k]),key(r[k])) for k in ('home_name','away_name'))
        if pair in lookup:raise ValueError('Ambiguous licensed score pair')
        lookup[pair]=r
    indexed={r['event_id']:r for r in frame.to_dict('records')}
    rows=[];skipped=[]
    for review in reviews:
        if review['status'] not in ('confirmed','date_conflict'):continue
        observation=review['observation']
        if observation['league']!=source['league'] or observation['status']!='final':continue
        original=indexed.get(review['event_id'])
        if original is None or original['season']!=source['season']:continue
        actual_date=observation['start_utc'][:10]
        if actual_date>=now.strftime('%Y-%m-%d'):continue
        wiki=lookup.get((key(observation['home_name']),key(observation['away_name'])))
        if wiki is None:
            skipped.append(dict(event_id=original['event_id'],reason='No exact licensed club/score pair'));continue
        if wiki.get('date') is not None and wiki['date'] != actual_date:
            raise ValueError(f'Licensed/publisher date conflict: {original["event_id"]}')
        if not timestamp(observation['start_utc'])<timestamp(observation['captured_at'])<=now:
            raise ValueError('Independent date evidence invalid')
        licensed_score = [wiki['home_goals'], wiki['away_goals']]
        publisher_score = [observation['home_score'], observation['away_score']]
        if licensed_score != publisher_score:
            reviewed = (score_reviews or {}).get(original['event_id'], {})
            conflict = dict(date=actual_date, licensed_source_url=source['source_url'],
                            publisher_url=observation['source_url'], licensed_score=licensed_score,
                            publisher_score=publisher_score)
            if (reviewed.get('observed_conflict') == conflict and
                    (original['status'] != 'final'
                     or [original['home_goals'], original['away_goals']] == publisher_score)):
                skipped.append(dict(event_id=original['event_id'],
                                    reason='Reviewed licensed score conflict',
                                    official_source_url=reviewed['official_source_url'], **conflict))
                continue
            raise ValueError(f'Licensed/publisher score conflict: {original["event_id"]}')
        if original['status']=='final':
            if [int(original['home_goals']),int(original['away_goals'])]!=[wiki['home_goals'],wiki['away_goals']]:
                raise ValueError('Existing archive final conflicts; explicit review required')
            if actual_date==original['date']:continue
        rows.append(dict(original,status='final',date=actual_date,original_date=original['date'],
                         date_correction_verified=actual_date!=original['date'],home_goals=wiki['home_goals'],away_goals=wiki['away_goals'],
                         captured_at_utc=source['captured_at_utc'],source_url=source['source_url'],
                         source_kind='wikipedia_CC_BY_SA_independently_checked',license=source['license'],
                         attribution='Wikipedia contributors; extracted and matched by bbtahmin',
                         license_url=source['license_url'],source_sha256=source['sha256'],
                         fixture_verification_url=observation['source_url'],actual_start_utc=observation['start_utc']))
    merge(frame.to_dict('records'),rows)
    return rows,skipped


def with_retained_finals(reviews,evidence,now,already_final=()):
    """Add finals that an earlier check saw, for fixtures the latest check no longer covers.

    The licensed page can post a score after the fixture has left the daily lookback window.
    The retained publisher final is the same independent evidence, only captured earlier.
    Fixtures that already have a final in the archive are left alone.
    """
    seen={review['event_id'] for review in reviews}|set(already_final)
    return list(reviews)+[dict(status='confirmed',event_id=fact['event_id'],observation=fact)
                          for fact in settlement_finals(evidence,now=now) if fact['event_id'] not in seen]



def build_italian_tr1_fallback(base, combined, source, raw, reviews, now, aliases, score_reviews=None):
    """Only recover recently unresolved TR1 archive rows with an exact dated licensed score."""
    if __package__:
        from .inspect_wikipedia_football import ITALIAN_TR1_FORMAT, italian_tr1_url, parse_italian_tr1_available
    else:
        from inspect_wikipedia_football import ITALIAN_TR1_FORMAT, italian_tr1_url, parse_italian_tr1_available

    now=timestamp(now)
    year=now.year if now.month>=7 else now.year-1
    if (source.get("format")!=ITALIAN_TR1_FORMAT or source.get("league")!="TR1"
            or source.get("season")!=f"{year}-{str(year+1)[-2:]}" or source.get("source_url")!=italian_tr1_url(year)
            or hashlib.sha256(raw).hexdigest()!=source.get("sha256")
            or not now-pd.Timedelta(hours=24)<=timestamp(source["captured_at_utc"])<=now):
        raise ValueError("Invalid Italian fallback provenance or capture")
    rows,rounds,rejected=parse_italian_tr1_available(raw,year)
    if (rows,rounds,rejected)!=(source["rows"],source["rounds"],source["rejected_rounds"]):
        raise ValueError("Italian fallback extraction no longer matches its captured source")
    start=(now-pd.Timedelta(days=21)).strftime("%Y-%m-%d")
    today=now.strftime("%Y-%m-%d")
    candidates=set(combined.loc[(combined.league=="TR1")&(combined.status!="final")
                                &(combined.date>=start)&(combined.date<today),"event_id"])
    scoped=[r for r in reviews if r["event_id"] in candidates]
    return build(base,source,scoped,now,aliases,score_reviews=score_reviews)

def main():
    now=pd.Timestamp.now(tz='UTC');frame=load(include_licensed=False)
    before=load();before_final_ids=set(before.loc[before.status=='final','event_id'])
    checks=json.loads(Path('data/football_fixture_checks/latest.json').read_text(encoding='utf8'))
    aliases=json.loads(Path('data/football/provider_aliases.json').read_text(encoding='utf8'))['aliases']
    score_reviews = json.loads((ROOT/'licensed_score_reviews.json').read_text(encoding='utf8'))
    if now-timestamp(checks['checked_at_utc'])>pd.Timedelta(hours=24):raise ValueError('Refresh independent fixture checks')
    reviews=with_retained_finals(checks['reviews'],read_settlement_evidence(
        Path('data/football_fixture_checks')/SETTLEMENT_FILE),now,before_final_ids)
    reports=[];errors=[];fallback_errors=[]
    optional_failed=False
    refresh_status=ROOT/'licensed_source_refresh.json'
    if refresh_status.exists():
        status=json.loads(refresh_status.read_text(encoding='utf8'))
        errors.extend(dict(league=r['league'],reason=r['error'],retained_previous=True)
                      for r in status['results'] if 'error' in r)
        optional_errors=[r for r in status.get('optional_results',[]) if r.get('format')=='italian-first-leg-v1' and r.get('optional_error')]
        optional_failed=bool(optional_errors)
        fallback_errors.extend(dict(league='TR1',reason=r['optional_error'],retained_previous=True) for r in optional_errors)
    for path in sorted(Path('.runtime/wiki_football').glob('*.json')):
        if path.name in ('report.json','TR1_italian.json'):continue
        source=json.loads(path.read_text(encoding='utf8'))
        try:
            if now-timestamp(source['captured_at_utc'])>pd.Timedelta(hours=24):raise ValueError('Refresh licensed score source')
            from inspect_wikipedia_football import parse
            raw_path=Path('data/raw/domestic_feeds')/(hashlib.sha256(source['source_url'].encode()).hexdigest()+'.bin')
            raw=raw_path.read_bytes()
            if hashlib.sha256(raw).hexdigest()!=source['sha256'] or parse(raw)!=source['rows']:
                raise ValueError('Licensed score extraction no longer matches its captured source')
            rows,skipped=build(frame,source,reviews,now,aliases,score_reviews=score_reviews)
            if rows:
                # Preserve attribution-licensed derivatives apart from CC0 base.
                save(rows,source['league'],source['season'],ROOT/'licensed_overlays',dict(
                    license='CC-BY-SA-4.0',attribution='Wikipedia contributors',source_url=source['source_url']))
                evidence=ROOT/'licensed_source_evidence'/(source['sha256']+'.json.gz')
                evidence.parent.mkdir(parents=True,exist_ok=True)
                if not evidence.exists():evidence.write_bytes(gzip.compress(json.dumps(dict(source,
                    training_imported=True,matched_fixture_ids=[r['event_id'] for r in rows],
                    note='Only the listed fixture IDs were independently matched; matrix dates remain unavailable.'),ensure_ascii=False).encode(),mtime=0))
            reports.append(dict(league=source['league'],added_candidates=len(rows),skipped=skipped,source_url=source['source_url']))
        except Exception as exc:errors.append(dict(league=source['league'],reason=f'{type(exc).__name__}: {exc}',retained_previous=True))
    # Apply optional licensed fallback only after the normal sources. Preserve
    # already-final rows and the prior overlay on any parsing/matching error.
    fallback=Path(".runtime/wiki_football/TR1_italian.json")
    if fallback.exists() and not optional_failed:
        try:
            source=json.loads(fallback.read_text(encoding="utf8"))
            raw_path=Path("data/raw/domestic_feeds")/(hashlib.sha256(source["source_url"].encode()).hexdigest()+".bin")
            rows,skipped=build_italian_tr1_fallback(frame,load(),source,raw_path.read_bytes(),reviews,now,aliases,score_reviews)
            if rows:
                save(rows,"TR1",source["season"],ROOT/"licensed_overlays",dict(
                    license="CC-BY-SA-4.0",attribution="Wikipedia contributors",source_url=source["source_url"]))
                evidence=ROOT/"licensed_source_evidence"/(source["sha256"]+".json.gz")
                evidence.parent.mkdir(parents=True,exist_ok=True)
                if not evidence.exists():
                    evidence.write_bytes(gzip.compress(json.dumps(dict(source,training_imported=True,
                        matched_fixture_ids=[r["event_id"] for r in rows]),ensure_ascii=False).encode(),mtime=0))
            reports.append(dict(league="TR1",format="italian-first-leg-v1",added_candidates=len(rows),skipped=skipped,source_url=source["source_url"]))
        except Exception as exc:
            fallback_errors.append(dict(league="TR1",reason=f"{type(exc).__name__}: {exc}",retained_previous=True))
    # Verify the combined archive and expose all remaining missing sources.
    combined=load()
    registry_path=ROOT/'fixture_reviews.json'
    registry=json.loads(registry_path.read_text(encoding='utf8')) if registry_path.exists() else dict(spec='football-fixture-reviews-v1',reviews={})
    for row in combined.loc[combined.get('date_correction_verified',pd.Series(False,index=combined.index)).fillna(False).astype(bool)].to_dict('records'):
        registry['reviews'].setdefault(row['event_id'],dict(league=row['league'],home=row['home'],away=row['away'],
            original_date=row['original_date'],observed_start_utc=row['actual_start_utc'],source_url=row['fixture_verification_url'],
            checked_at_utc=now.isoformat(),status='quarantined_date_conflict',
            note='Training date independently checked against licensed score; original forecast settlement still requires timing review.'))
    write_json(registry_path,registry)
    report=dict(checked_at_utc=now.isoformat(),leagues=reports,errors=errors,fallback_errors=fallback_errors,
                licensed_finals=int((combined.source_kind=='wikipedia_CC_BY_SA_independently_checked').sum()),
                new_unique_finals=len(set(combined.loc[combined.status=='final','event_id'])-before_final_ids),
                note='Partial CC BY-SA supplement; original CC0 archives and frozen forecasts retained. Same-day, unknown date, name mismatch and conflicting results are excluded; calendar completeness is unverified.')
    write_json(ROOT/'licensed_collection.json',report)
    print(json.dumps(report,ensure_ascii=False))
    return 1 if errors else 0


if __name__=='__main__':raise SystemExit(main())
