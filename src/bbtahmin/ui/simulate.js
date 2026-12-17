"use strict";
const $ = id => document.getElementById(id);
const token = document.querySelector('meta[name="app-token"]')?.content || '';

const BASKETBALL_LEAGUES = [
  ['E', 'EuroLeague'],
  ['NBA', 'NBA'],
  ['TR_BSL', 'Turkish BSL'],
  ['KBL', 'Korean KBL'],
  ['JP_B1', 'Japan B.League B1'],
  ['JP_B2', 'Japan B.League B2'],
  ['ABA', 'ABA League'],
  ['ECW', 'EuroCup Women'],
  ['FEC', 'FIBA Europe Cup'],
  ['PBA_GOV', 'PBA Governors Cup'],
  ['UKR', 'Ukraine SuperLeague'],
  ['ARG_LNB', 'Argentina Liga Nacional'],
];

const FOOTBALL_LEAGUES = [
  ['EN1', 'Premier League'],
  ['ES1', 'La Liga'],
  ['DE1', 'Bundesliga'],
  ['IT1', 'Serie A'],
  ['FR1', 'Ligue 1'],
  ['TR1', 'Turkish Süper Lig'],
  ['TR2', 'Turkish 1. Lig'],
  ['EN2', 'Championship'],
  ['DE2', '2. Bundesliga'],
  ['ES2', 'Segunda División'],
  ['IT2', 'Serie B'],
  ['FR2', 'Ligue 2'],
  ['NL1', 'Eredivisie'],
  ['PT1', 'Primeira Liga'],
  ['AT1', 'Austrian Bundesliga'],
  ['BE1', 'Belgian Pro League'],
  ['GR1', 'Greek Super League'],
  ['SC1', 'Scottish Premiership'],
  ['BR1', 'Brazilian Série A'],
  ['BR2', 'Brazilian Série B'],
  ['AR1', 'Argentine Primera División'],
  ['AR2', 'Argentine Primera Nacional'],
  ['US1', 'Major League Soccer'],
  ['JP1', 'Japan J1 League'],
  ['CN1', 'Chinese Super League'],
  ['CO1', 'Colombian Primera A'],
  ['MX2', 'Liga de Expansión MX'],
  ['UY1', 'Uruguay Primera División'],
  ['VE1', 'Venezuela Primera División'],
  ['SV1', 'El Salvador Primera División'],
  ['HN1', 'Honduras Liga Nacional'],
  ['BO1', 'Bolivia División Profesional'],
];

let sport = 'basketball';
let loadingTeams = false;
let running = false;

function el(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined && text !== null) node.textContent = String(text);
  if (className) node.className = className;
  return node;
}

const pct = v => (typeof v === 'number' && Number.isFinite(v) ? `${(v * 100).toFixed(1)}%` : '—');
const num = (v, digits = 1) => (typeof v === 'number' && Number.isFinite(v) ? v.toFixed(digits) : '—');
const signedPct = v => (typeof v === 'number' && Number.isFinite(v) ? `${v >= 0 ? '+' : ''}${(v * 100).toFixed(1)} pp` : '—');

function setError(message) {
  const box = $('sim-error');
  if (!message) {
    box.hidden = true;
    box.textContent = '';
  } else {
    box.hidden = false;
    box.textContent = message;
  }
}

function populateLeagues() {
  const list = sport === 'basketball' ? BASKETBALL_LEAGUES : FOOTBALL_LEAGUES;
  const select = $('sim-league');
  select.replaceChildren();
  for (const [code, name] of list) {
    const opt = el('option', `${code} · ${name}`);
    opt.value = code;
    select.append(opt);
  }
  const isFootball = sport === 'football';
  $('sim-variant-wrap').hidden = !isFootball;
  $('sim-home-odds-wrap').hidden = isFootball;
  $('sim-away-odds-wrap').hidden = isFootball;
}

async function loadTeams() {
  if (loadingTeams) return;
  loadingTeams = true;
  setError('');
  const league = $('sim-league').value;
  $('sim-home').replaceChildren(el('option', 'Loading teams…'));
  $('sim-away').replaceChildren(el('option', 'Loading teams…'));
  $('sim-submit').disabled = true;
  try {
    const res = await fetch(`/api/teams?sport=${encodeURIComponent(sport)}&league=${encodeURIComponent(league)}`, { cache: 'no-store' });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || 'Could not load teams');
    const teams = Array.isArray(data.teams) ? data.teams : [];
    $('sim-home').replaceChildren();
    $('sim-away').replaceChildren();
    for (const t of teams) {
      const label = t.name && t.name !== t.code ? `${t.name} (${t.code})` : t.code;
      const o1 = el('option', label); o1.value = t.code;
      const o2 = el('option', label); o2.value = t.code;
      $('sim-home').append(o1);
      $('sim-away').append(o2);
    }
    if (teams.length >= 2) {
      $('sim-home').value = teams[0].code;
      $('sim-away').value = teams[1].code;
    }
    $('sim-submit').disabled = teams.length < 2;
    if (teams.length < 2) setError(`Fewer than 2 teams found in local archive for ${league}.`);
  } catch (err) {
    setError(err.message || 'Could not load teams');
    $('sim-submit').disabled = true;
  } finally {
    loadingTeams = false;
  }
}

function metricCard(label, value, note) {
  const card = el('article');
  card.append(el('div', label, 'metric-label'), el('strong', value), el('small', note));
  return card;
}

function renderResult(data) {
  const section = $('sim-result');
  section.hidden = false;
  const homeSelect = $('sim-home');
  const awaySelect = $('sim-away');
  const homeLabel = homeSelect.selectedOptions[0]?.textContent || data.home;
  const awayLabel = awaySelect.selectedOptions[0]?.textContent || data.away;
  $('sim-result-title').textContent = `${homeLabel} vs ${awayLabel}`;

  const metrics = $('sim-metrics');
  const details = $('sim-details');
  metrics.replaceChildren();
  details.replaceChildren();

  if (data.sport === 'basketball') {
    const p = data.prediction || {};
    const homeProb = Number(p.ev_kazanir);
    const awayProb = Number.isFinite(homeProb) ? 1 - homeProb : NaN;
    $('sim-result-meta').textContent = `${data.league_name} (${data.league}) · Kickoff ${data.kickoff_utc} · Model: ${p.model || 'production'}`;
    metrics.append(
      metricCard('HOME WIN PROB', pct(homeProb), `Away win: ${pct(awayProb)}`),
      metricCard('PROJECTED SCORE', `${num(p.ev_skor)} - ${num(p.dep_skor)}`, `Margin: ${num(p.fark)} pts`),
      metricCard('PROJECTED TOTAL', num(p.toplam), `80% range: ${Array.isArray(p.toplam_80) ? `${num(p.toplam_80[0])} – ${num(p.toplam_80[1])}` : '—'}`),
      metricCard('80% MARGIN RANGE', Array.isArray(p.fark_80) ? `${num(p.fark_80[0])} to ${num(p.fark_80[1])}` : '—', 'Points (home - away)'),
    );
    if (data.market_comparison) {
      const m = data.market_comparison;
      const box = el('div', '', 'sim-box');
      box.append(
        el('h3', 'Market odds comparison (no-vig, research only)'),
        el('p', `Implied no-vig: Home ${pct(m.no_vig_home)} · Away ${pct(m.no_vig_away)} · Book overround ${pct(m.overround)}`),
        el('p', `Model vs no-vig: Home ${signedPct(m.home_edge)} · Away ${signedPct(m.away_edge)}`),
      );
      details.append(box);
    }
    if (Array.isArray(data.total_estimates) && data.total_estimates.length) {
      const box = el('div', '', 'sim-box');
      box.append(el('h3', 'Reference total-points lines'));
      const list = el('ul', '', 'sim-list');
      for (const line of data.total_estimates) {
        list.append(el('li', `Line ${line.line}: Over ${pct(line.over)} · Under ${pct(line.under)}`));
      }
      box.append(list);
      details.append(box);
    }
    const issues = p.data_quality?.issues || [];
    if (issues.length) {
      const box = el('div', '', 'sim-box');
      box.append(el('h3', 'Data quality notes'));
      const list = el('ul', '', 'sim-list');
      for (const issue of issues) list.append(el('li', issue));
      box.append(list);
      details.append(box);
    }
  } else {
    const p = data.prediction || {};
    const probs = p.probabilities || {};
    const dc = data.double_chance || {};
    $('sim-result-meta').textContent = `${data.league_name} (${data.league}) · Date ${data.date} · Variant: ${data.model_variant} (${p.model || ''})`;
    metrics.append(
      metricCard('HOME / DRAW / AWAY', `${pct(probs.home)} / ${pct(probs.draw)} / ${pct(probs.away)}`, `Top outcome: ${p.predicted_outcome || '—'}`),
      metricCard('EXPECTED GOALS', `${num(p.expected_home_goals, 2)} - ${num(p.expected_away_goals, 2)}`, `Most likely score: ${Array.isArray(p.most_likely_score) ? p.most_likely_score.join('-') : '—'}`),
      metricCard('DOUBLE CHANCE', `1X ${pct(dc['1X'])} · X2 ${pct(dc['X2'])}`, `12: ${pct(dc['12'])}`),
      metricCard('GOALS & BTTS', `O2.5 ${pct(p.over?.['2.5'])} · BTTS ${pct(p.both_teams_score)}`, `80% total goals: ${Array.isArray(p.total_goals_80) ? p.total_goals_80.join('–') : '—'}`),
    );
    const box = el('div', '', 'sim-box');
    box.append(
      el('h3', 'Goal thresholds'),
      el('p', `Over 1.5: ${pct(p.over?.['1.5'])} · Over 2.5: ${pct(p.over?.['2.5'])} · Over 3.5: ${pct(p.over?.['3.5'])}`),
    );
    if (p.note) box.append(el('p', p.note, 'muted'));
    details.append(box);
  }
}

async function runSimulation(event) {
  event.preventDefault();
  if (running) return;
  const league = $('sim-league').value;
  const home = $('sim-home').value;
  const away = $('sim-away').value;
  if (!home || !away || home === away) {
    setError('Home and away teams must be different.');
    return;
  }
  const payload = { sport, league, home, away };
  const dateVal = $('sim-date').value.trim();
  if (dateVal) payload.date = sport === 'basketball' ? `${dateVal}T18:00:00Z` : dateVal;
  if (sport === 'football') {
    payload.model_variant = $('sim-variant').value;
  } else {
    const ho = $('sim-home-odds').value.trim();
    const ao = $('sim-away-odds').value.trim();
    if (ho || ao) {
      if (!ho || !ao) {
        setError('Provide both home and away decimal odds, or leave both blank.');
        return;
      }
      payload.home_odds = Number(ho);
      payload.away_odds = Number(ao);
    }
  }
  running = true;
  setError('');
  $('sim-submit').disabled = true;
  $('sim-submit').textContent = 'Running…';
  try {
    const res = await fetch('/api/simulate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-App-Token': token },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || 'Simulation failed');
    renderResult(data);
  } catch (err) {
    setError(err.message || 'Simulation failed');
  } finally {
    running = false;
    $('sim-submit').disabled = false;
    $('sim-submit').textContent = 'Run simulation';
  }
}

for (const btn of document.querySelectorAll('.sport-tab')) {
  btn.addEventListener('click', () => {
    const next = btn.dataset.sport;
    if (next === sport) return;
    sport = next;
    for (const tab of document.querySelectorAll('.sport-tab')) {
      const active = tab.dataset.sport === sport;
      tab.classList.toggle('active', active);
      tab.setAttribute('aria-selected', String(active));
    }
    $('sim-result').hidden = true;
    populateLeagues();
    loadTeams();
  });
}

$('sim-league').addEventListener('change', loadTeams);
$('sim-swap').addEventListener('click', () => {
  const h = $('sim-home').value;
  $('sim-home').value = $('sim-away').value;
  $('sim-away').value = h;
});
$('sim-form').addEventListener('submit', runSimulation);

populateLeagues();
loadTeams();
