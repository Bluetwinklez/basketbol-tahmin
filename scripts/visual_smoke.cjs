// Real Chromium rendering with deterministic API fixtures. This is not a live-provider test.
const { chromium } = require('playwright');
const fs = require('node:fs');
const assert = require('node:assert/strict');
const path = require('node:path');
const { matchList, matchDetail } = require('../tests/fixtures/match-scorecard.cjs');
const codes = ['E','KBL','JP_B1','JP_B2','PBA_GOV','ABA','ECW','FEC','UKR','TR_BSL','ARG_LNB','NBA'];
const entry = (code, i) => ({fixture:{event_id:code+'_1',league:code,home:'H',away:'A',home_name:code==='UKR'?'PRYKARPATTIA-GOVERLA-KFV (Iv-Frankivsk)':'Türk Telekom Basketbol',away_name:'Yukatel Denizli Basket',start_utc:'2099-10-25T15:00Z',captured_at:new Date().toISOString(),source_url:'https://example.org'},prediction:{ev_kazanir:.7,ev_skor:90,dep_skor:80,toplam:170,fark:10,toplam_80:[140,200],fark_80:[-5,25],model:'fixture model',data_quality:{issues:[]}},selected:i%2===0,threshold_passed:true,source_confirmation_fresh:true,record_status:'existing_immutable',total_estimates:[{line:170.5,over:.49,under:.51}]});
const basketball = {sample:false,job:{status:'idle',message:'Ready'},report_age_minutes:1,results:[],report:{checked_at_utc:'2026-10-23T12:00Z',upcoming:codes.map(entry),performance:{settled_games:1,pending_games:1,winner_accuracy:1,mean_score_mae:3.5},sources:{TR_BSL:{status:'failed',error:'Fixture source unavailable; prior snapshot retained'}},skipped:[]}};
basketball.results=[{fixture:entry('TR_BSL',0).fixture,prediction:entry('TR_BSL',0).prediction,game:{status:'final',actual_home:85,actual_away:82,winner_correct:true,home_absolute_error:5,away_absolute_error:2,total_absolute_error:3,margin_absolute_error:7,total_in_80:true,margin_in_80:false}},{fixture:entry('UKR',0).fixture,prediction:entry('UKR',0).prediction,game:{status:'pending'}}];
const football={sample:true,job:{status:'idle',message:'Ready'},leagues:{TR1:'Turkish Süper Lig',BE1:'Belgian Pro League',GR1:'Greek Super League',SC1:'Scottish Premiership'},report:{checked_at_utc:'2026-10-23T12:00Z',pending:1,publisher_performance:{games:1},source_errors:[],skipped:[],forecasts:['pending','publisher_final'].map((status,i)=>({status,fixture:{event_id:'football'+i,league:i?'BE1':'TR1',date:'2099-10-25',home_name:i?'Club Brugge':'Galatasaray',away_name:i?'Anderlecht':'Fenerbahçe',source_url:'https://github.com/openfootball/football.json'},prediction:{model:'fixture model',expected_home_goals:1.5,expected_away_goals:1,probabilities:{home:.45,draw:.3,away:.25},over:{'1.5':.7,'2.5':.4,'3.5':.2},both_teams_score:.5,total_goals_80:[0,5],issues:[]},result:i?{actual_home:2,actual_away:1,winner_correct:true,total_absolute_error:.5,margin_absolute_error:.5}:null}))}};
async function assertNoPageOverflow(page, viewport) {
 const sizes = await page.evaluate(() => {
  const root = document.documentElement;
  return { viewport: root.clientWidth, page: root.scrollWidth };
 });
 assert.ok(sizes.page <= sizes.viewport,
  `${new URL(page.url()).pathname} at ${viewport.width}px: page width ${sizes.page}px exceeds viewport ${sizes.viewport}px`);
 const nav = page.getByRole('navigation', {name: 'Sport', exact: true});
 assert.equal(await nav.getByRole('link').count(), 4);
 assert.equal(await nav.evaluate(element => element.scrollWidth <= element.clientWidth), true,
  `${new URL(page.url()).pathname} at ${viewport.width}px: sport links exceed navigation width`);
}

(async()=>{
 const directory=process.env.VISUAL_OUTPUT||'.runtime/visual';fs.mkdirSync(directory,{recursive:true});
 const browser=await chromium.launch({headless:true,...(process.env.CHROMIUM_EXECUTABLE?{executablePath:process.env.CHROMIUM_EXECUTABLE}:{})});
 const evidence={browser:browser.version(),api:'deterministic intercepted fixtures',live_server_verified:false,viewports:[],checks:[]};
 try{
  for(const viewport of [{width:1440,height:900},{width:390,height:844},{width:320,height:844}]){
   const page=await browser.newPage({viewport});const errors=[];let failFootballPoll=false;page.on('pageerror',e=>errors.push(e.message));
   await page.route('http://127.0.0.1:8765/**',async route=>{
    const url=new URL(route.request().url());let body,type='application/json';
    if(url.pathname==='/api/state')body=JSON.stringify(basketball);
    else if(url.pathname==='/api/football'){
      if(failFootballPoll)return route.fulfill({status:503,contentType:type,body:'{}'});
      body=JSON.stringify(football);
    }
    else if(url.pathname==='/api/football/run'){body=JSON.stringify({error:'Controlled request error'});return route.fulfill({status:409,contentType:type,body});}
    else if(url.pathname==='/api/performance')body=JSON.stringify({spec:'live-scorecard-v1',sports:{football:{}}});
    else if(url.pathname==='/api/experiments')body=JSON.stringify({spec:'paired-forward-status-v1',experiments:[]});
    else if(url.pathname==='/api/refresh-health')body=JSON.stringify({spec:'refresh-health-summary-v1',sports:{},known_missing:{}});
    else if(url.pathname==='/api/performance/matches')body=JSON.stringify(matchList);
    else if(url.pathname==='/api/performance/match')body=JSON.stringify(matchDetail);
    else if(url.pathname==='/api/football/coverage')body=JSON.stringify({checked_at_utc:'2026-10-23T12:00Z',leagues:[{league:'TR1',name:'Turkish Süper Lig',status:'active',expected_active_season:'2026-27',historical_finals:800,active_season_finals:80,last_completed_date:'2026-10-22'}]});
    else if(url.pathname==='/api/teams')body=JSON.stringify({sport:url.searchParams.get('sport')||'basketball',league:url.searchParams.get('league')||'E',teams:[{code:'ULK',name:'Fenerbahçe Beko'},{code:'MAD',name:'Real Madrid'}]});
    else if(url.pathname==='/api/simulate')body=JSON.stringify({spec:'matchup-simulation-v1',sport:'basketball',league:'E',league_name:'EuroLeague',home:'ULK',away:'MAD',kickoff_utc:'2099-10-25T18:00:00+00:00',read_only:true,prediction:{ev_kazanir:.62,ev_skor:85.4,dep_skor:79.8,toplam:165.2,fark:5.6,toplam_80:[148,182],fark_80:[-6,17],model:'mov_elo',data_quality:{issues:[]}},total_estimates:[{line:165.5,over:.49,under:.51}],market_comparison:null});
    else {const names={'/':'index.html','/football':'football.html','/performance':'performance.html','/simulate':'simulate.html'};const name=names[url.pathname]||url.pathname.slice(1);const file=path.join('src/bbtahmin/ui',name);if(!fs.existsSync(file))return route.fulfill({status:404,body:'Not found'});body=fs.readFileSync(file,'utf8').replace('__CSRF_TOKEN__','test');type=name.endsWith('.css')?'text/css':name.endsWith('.js')?'text/javascript':'text/html';}
    return route.fulfill({status:200,contentType:type,body});
   });
   await page.goto('http://127.0.0.1:8765/');await page.waitForSelector('.match-card');
   assert.equal(await page.locator('#run-leagues input').count(),12);assert.equal(await page.locator('#league-filter option').count(),13);
   for(const code of codes){await page.selectOption('#league-filter',code);assert.equal(await page.locator('.match-card').count(),1);}
   await page.selectOption('#league-filter','UKR');await page.locator('.match-card summary').click();await page.waitForTimeout(2200);assert.equal(await page.locator('.match-card details').getAttribute('open'),'');
   await page.screenshot({path:path.join(directory,`basketball-${viewport.width}.png`),fullPage:true});
   await page.fill('#search','no matching team');assert.equal(await page.locator('#empty').isVisible(),true);await page.fill('#search','');
   await page.selectOption('#league-filter','');await page.check('#passed-only');assert.equal(await page.locator('.match-card').count(),6);
   assert.match(await page.locator('#results-body').innerText(),/85.*82/);assert.match(await page.locator('#results-body').innerText(),/Pending/);
   await assertNoPageOverflow(page,viewport);
   await page.goto('http://127.0.0.1:8765/football');await page.waitForSelector('.forecast-card');
   await page.selectOption('#result-status','pending');assert.equal(await page.locator('.forecast-card').count(),1);
   await page.selectOption('#result-status','publisher_final');assert.equal(await page.locator('.forecast-card').count(),1);
   await page.selectOption('#result-status','');await page.locator('.forecast-card details summary').first().click();
   failFootballPoll=true;await page.evaluate(()=>poll());assert.match(await page.locator('#status').innerText(),/Connection unavailable/);
   failFootballPoll=false;await page.evaluate(()=>poll());assert.equal(await page.locator('#status').innerText(),'Ready');
   await page.locator('#saved').click();await page.waitForTimeout(3200);assert.match(await page.locator('#status').innerText(),/Controlled request error/);
   assert.equal(await page.locator('#saved').isDisabled(),false);
   await page.screenshot({path:path.join(directory,`football-${viewport.width}.png`),fullPage:true});
   await assertNoPageOverflow(page,viewport);assert.deepEqual(errors,[]);
   await page.goto('http://127.0.0.1:8765/performance');await assertNoPageOverflow(page,viewport);
   await page.locator('#match-explorer > summary').focus();
   await page.keyboard.press('Enter');
   const match=page.locator('.match-result');
   await match.focus();
   await page.keyboard.press('Enter');
   await page.waitForSelector('.match-pair-grid .match-model');
   assert.equal(await page.evaluate(()=>document.activeElement.id),'match-close');
   assert.equal(await page.locator('#match-dialog').evaluate(el=>el.scrollWidth<=el.clientWidth),true);
   const modelPositions=await page.locator('.match-pair-grid .match-model').evaluateAll(
     models=>models.map(model=>model.getBoundingClientRect().top));
   assert.equal(modelPositions[0]===modelPositions[1],viewport.width>620);
   await page.keyboard.press('Tab');
   assert.equal(await page.evaluate(()=>document.activeElement.matches('#match-dialog a:focus-visible')),true);
   await page.screenshot({path:path.join(directory,`match-detail-${viewport.width}.png`)});
   await page.keyboard.press('Escape');
   await page.waitForSelector('#match-dialog',{state:'hidden'});
   assert.equal(await match.evaluate(el=>document.activeElement===el),true);
   await page.goto('http://127.0.0.1:8765/simulate');
   await page.waitForSelector('#sim-submit:not([disabled])');
   await page.locator('#sim-submit').click();
   await page.waitForSelector('#sim-result:not([hidden])');
   await assertNoPageOverflow(page,viewport);
   await page.screenshot({path:path.join(directory,`simulate-${viewport.width}.png`),fullPage:true});
   assert.deepEqual(errors,[]);
   evidence.viewports.push(viewport);await page.close();
  }
  evidence.checks=['12 basketball leagues (including NBA) and domestic filters','selected and empty views','expanded details across polling','pending and final results','football status filters','persistent request errors','polling errors clear after recovery','all four sport links fit and there is no page overflow on all routes at 1440/390/320','keyboard match disclosure and dialog, visible focus, responsive comparison and focus return'];
  fs.writeFileSync(path.join(directory,'validation.json'),JSON.stringify(evidence,null,2));console.log(JSON.stringify(evidence));
 }finally{await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
