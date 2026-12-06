"use strict";
const $ = id => document.getElementById(id);
const token = document.querySelector('meta[name="app-token"]').content;
let state = null, busy = false, fetching = false, interactionError = null, pollingError = null, renderedKey = null;
const pct = n => typeof n === 'number' && Number.isFinite(n) ? `${(100*n).toFixed(1)}%` : '—';
function el(tag, text) { const n = document.createElement(tag); if (text !== undefined) n.textContent = text; return n; }
function mostLikely(options) {
  return options.reduce((best, option) => option[1] > best[1] ? option : best);
}
function formatIssue(issue) {
  if (!issue || typeof issue !== 'object') return String(issue ?? '');
  const prefix = [issue.league, issue.source, issue.event_id].filter(Boolean).join(' · ');
  const detail = issue.reason || issue.error || issue.message || JSON.stringify(issue);
  return prefix ? `${prefix}: ${detail}` : String(detail);
}
function controls() {
  const running = busy || state?.job?.status === 'running';
  $('saved').disabled = running; $('refresh').disabled = running;
  const message = pollingError || interactionError || state?.job?.message || 'Ready';
  if ($('status').textContent !== message) $('status').textContent = message;
  $('status').className = `notice ${pollingError || interactionError || state?.job?.status === 'failed' ? 'error' : ''}`;
  for (const link of document.querySelectorAll('.exports a')) {
    link.setAttribute('aria-disabled', String(!state?.report));
    if (!state?.report) link.removeAttribute('href'); else link.href = link.dataset.export;
  }
}
function render() {
  controls();
  const report = state?.report;
  if (!report) {
    for (const id of ['fb-metric-total', 'fb-metric-pending', 'fb-metric-finals', 'fb-metric-review']) {
      if ($(id)) $(id).textContent = '—';
    }
    $('empty').hidden = false;
    return;
  }
  const reviewCount = report.forecasts.filter(item => item.status === 'fixture_review_required').length;
  if ($('fb-metric-total')) $('fb-metric-total').textContent = String(report.forecasts.length);
  if ($('fb-metric-pending')) $('fb-metric-pending').textContent = String(report.pending ?? 0);
  if ($('fb-metric-finals')) $('fb-metric-finals').textContent = String(report.publisher_performance?.games ?? 0);
  if ($('fb-metric-review')) $('fb-metric-review').textContent = String(reviewCount);
  $('summary').textContent = `${state.sample ? 'Saved demonstration · ' : ''}${report.forecasts.length} recorded forecasts · ${report.pending} pending · ${report.publisher_performance.games} community finals · 0 officially verified. Checked ${report.checked_at_utc}.`;
  const search = $('search').value.toLocaleLowerCase(), league = $('league').value, status = $('result-status').value, sortBy = $('sort-order')?.value || 'date';
  const opened = new Set([...document.querySelectorAll('#cards article')].filter(c => c.querySelector('details')?.open).map(c => c.dataset.event));
  const items = [...report.forecasts].sort((a, b) => {
    if (sortBy === 'confidence') {
      const pa = a.prediction?.probabilities || {};
      const pb = b.prediction?.probabilities || {};
      const ca = Math.max(pa.home || 0, pa.draw || 0, pa.away || 0);
      const cb = Math.max(pb.home || 0, pb.draw || 0, pb.away || 0);
      if (cb !== ca) return cb - ca;
    } else if (sortBy === 'league') {
      const cmp = String(a.fixture?.league || '').localeCompare(String(b.fixture?.league || ''));
      if (cmp !== 0) return cmp;
    }
    return String(a.fixture?.verified_start_utc || a.fixture?.date || '').localeCompare(String(b.fixture?.verified_start_utc || b.fixture?.date || ''));
  });
  const cards = [];
  for (const item of items) {
    const f = item.fixture, p = item.prediction;
    if (league && f.league !== league) continue;
    const reviewRequired = item.status === 'fixture_review_required';
    const interrupted = item.fixture_review?.status === 'interrupted_pending_review';
    const postponed = item.fixture_review?.status === 'postponed_pending_review';
    if (status && !(status === 'pending' ? !item.result : item.status === status)) continue;
    if (search && !`${f.home_name} ${f.away_name}`.toLocaleLowerCase().includes(search)) continue;
    const {home, draw, away} = p.probabilities;
    const topPick = p.predicted_outcome ?? mostLikely(Object.entries({home, draw, away}))[0];
    const pickLabel = {home: 'Home', draw: 'Draw', away: 'Away'}[topPick];
    const [chance, chanceProbability] = mostLikely([['1X', home + draw], ['X2', draw + away], ['12', home + away]]);
    const card = el('article'); card.className = 'forecast-card match-card'; card.dataset.event = f.event_id || `${f.league}:${f.date}:${f.home_name}`;
    card.append(el('small', `${f.league} · ${f.date}${postponed ? ' · postponed fixture' : reviewRequired ? ' · disputed original date' : f.verified_start_utc ? ` · confirmed kickoff ${f.verified_start_utc}` : ' · time unavailable'}`), el('h2', `${f.home_name} - ${f.away_name}`),
      el('p', `Expected goals ${p.expected_home_goals.toFixed(2)} - ${p.expected_away_goals.toFixed(2)}`),
      el('p', `Top pick: ${pickLabel} · Draw ${pct(draw)}`),
      el('p', `Home ${pct(home)} · Away ${pct(away)} · Best double chance: ${chance} ${pct(chanceProbability)}`),
      el('p', `Over 1.5 ${pct(p.over['1.5'])} · Over 2.5 ${pct(p.over['2.5'])} · Over 3.5 ${pct(p.over['3.5'])}`),
      el('p', `Both teams score ${pct(p.both_teams_score)} · Total 80% range ${p.total_goals_80.join('-')}`),
      el('p', reviewRequired ? interrupted ? `Match interrupted · scheduled to resume ${item.fixture_review.resume_at_utc}. Result pending review.` : postponed ? `Match postponed · rescheduled kickoff ${item.fixture_review.rescheduled_start_utc}. Result pending review.` : `Review required · fixture date conflict. Provider start: ${item.fixture_review?.observed_start_utc || 'unavailable'}. Original forecast retained; result scoring withheld.` : item.result ? `Community final ${item.result.actual_home}-${item.result.actual_away}; outcome ${item.result.winner_correct ? 'correct' : 'incorrect'}; total error ${item.result.total_absolute_error.toFixed(2)}; margin error ${item.result.margin_absolute_error.toFixed(2)}` : 'Pending · no final result'));
    if (reviewRequired && ((interrupted && /^https:\/\/www\.laliga\.com\/partido\//.test(item.fixture_review?.source_url || '')) || /^https:\/\/www\.espn\.com\/soccer\/game\//.test(item.fixture_review?.source_url || ''))) {
      const reviewLink = el('a', 'Fixture review source'); reviewLink.href = item.fixture_review.source_url;
      reviewLink.target = '_blank'; reviewLink.rel = 'noopener noreferrer'; card.append(reviewLink);
    }
    const details = el('details'); details.open = opened.has(card.dataset.event);
    details.append(el('summary', 'Model and source details'), el('p', `Model: ${p.model || 'saved model'} · recorded ${item.recorded_at_utc || 'time unavailable'}`));
    if (p.most_likely_score) details.append(el('p', `Most likely score ${p.most_likely_score.join('-')} · not an exact-score guarantee`));
    if (p.issues?.length) details.append(el('p', p.issues.join('; ')));
    if (/^https:\/\/www\.espn\.com\/soccer\/game\//.test(f.independent_fixture?.source_url || '')) {
      const fixtureLink = el('a', 'Independent fixture confirmation'); fixtureLink.href = f.independent_fixture.source_url;
      fixtureLink.target = '_blank'; fixtureLink.rel = 'noopener noreferrer'; details.append(fixtureLink);
    }
    const a = el('a', 'Data source'); a.href = /^https:\/\/github\.com\/openfootball\//.test(f.source_url) ? f.source_url : '#'; a.target = '_blank'; a.rel = 'noopener noreferrer';
    details.append(a); card.append(details); cards.push(card);
  }
  $('cards').replaceChildren(...cards); $('visible-count').textContent = cards.length; $('empty').hidden = cards.length > 0;
  $('issues').replaceChildren();
  for (const issue of [...report.source_errors, ...report.skipped]) $('issues').append(el('li', formatIssue(issue)));
}
async function poll() {
  if (fetching) return;
  fetching = true;
  try {
    const res = await fetch('/api/football', {cache:'no-store'});
    if (!res.ok) throw Error('Could not load report');
    state = await res.json();
    pollingError = null;
    const leagues = state.leagues || Object.fromEntries([...new Set((state.report?.forecasts || []).map(x => x.fixture.league))].map(c => [c, c]));
    const value = $('league').value, key = JSON.stringify(Object.keys(leagues));
    if ($('league').dataset.options !== key) {
      $('league').replaceChildren(el('option', 'All football leagues')); $('league').firstChild.value = '';
      for (const [code,name] of Object.entries(leagues)) { const o = el('option', `${code} · ${name}`); o.value = code; $('league').append(o); }
      $('league').value = value; $('league').dataset.options = key;
    }
    const reportKey = `${state.report?.checked_at_utc}:${state.sample}`;
    if (reportKey !== renderedKey) { renderedKey = reportKey; render(); } else controls();
  } catch (e) { pollingError = `Connection unavailable: ${e.message}`; controls(); }
  finally { fetching = false; }
}
async function run(refresh) {
  if (busy || state?.job?.status === 'running') return;
  const daysInput = $('days');
  const days = daysInput ? Number(daysInput.value) : 7;
  if (!Number.isInteger(days) || days < 1 || days > 14) {
    interactionError = 'Choose a horizon between 1 and 14 days.';
    controls();
    return;
  }
  busy = true; interactionError = null; controls();
  try {
    const res = await fetch('/api/football/run', {method:'POST', headers:{'Content-Type':'application/json','X-App-Token':token}, body:JSON.stringify({refresh, days})});
    if (!res.ok) { const data = await res.json(); throw Error(data.error || 'Run failed'); }
    await poll();
  } catch (e) { interactionError = e.message; }
  finally { busy = false; controls(); }
}
$('saved').addEventListener('click', () => run(false)); $('refresh').addEventListener('click', () => run(true));
$('search').addEventListener('input', render); $('league').addEventListener('change', render); $('result-status').addEventListener('change', render); $('sort-order')?.addEventListener('change', render);
let coverageLoaded = false;
async function loadCoverage() {
  if (coverageLoaded) return;
  const summary = $('coverage-summary'), body = $('coverage-body');
  if (!summary || !body) return;
  summary.textContent = 'Loading league coverage…';
  try {
    const res = await fetch('/api/football/coverage', { cache: 'no-store' });
    if (!res.ok) throw new Error('Coverage unavailable');
    const data = await res.json();
    const leagues = Array.isArray(data.leagues) ? data.leagues : [];
    const active = leagues.filter(item => item.status === 'active').length;
    summary.textContent = `${active}/${leagues.length} active leagues · checked ${data.checked_at_utc || ''}`;
    body.replaceChildren();
    for (const item of leagues) {
      const tr = el('tr');
      tr.append(
        el('td', `${item.league} · ${item.name || ''}`),
        el('td', item.status || '—'),
        el('td', item.expected_active_season || '—'),
        el('td', String(item.historical_finals ?? 0)),
        el('td', String(item.active_season_finals ?? 0)),
        el('td', item.last_completed_date || '—'),
      );
      body.append(tr);
    }
    coverageLoaded = true;
  } catch (err) {
    summary.textContent = `Coverage unavailable (${err.message || 'error'})`;
  }
}
$('coverage-drawer')?.addEventListener('toggle', () => {
  if ($('coverage-drawer').open) loadCoverage();
});
poll(); setInterval(poll, 3000);
