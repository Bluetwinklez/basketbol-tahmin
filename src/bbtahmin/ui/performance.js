"use strict";
const $ = (id) => document.getElementById(id);
let scorecard = null;
let activeSport = "basketball";

const pct = (value) =>
  typeof value === "number" && Number.isFinite(value)
    ? `${(value * 100).toFixed(1)}%`
    : "—";

const dec = (value, digits = 4) =>
  typeof value === "number" && Number.isFinite(value)
    ? value.toFixed(digits)
    : "—";

function node(tag, cls, text) {
  const el = document.createElement(tag);
  if (cls) el.className = cls;
  if (text !== undefined) el.textContent = text;
  return el;
}

function formatMetricWithCi(value, ci, isPercent) {
  const format = isPercent ? pct : dec;
  const main = format(value);
  if (main === "—") return "—";
  if (Array.isArray(ci) && ci.length === 2) {
    return `${main} [${format(ci[0])}, ${format(ci[1])}]`;
  }
  return main;
}

function formatCiOnly(ci, isPercent) {
  const format = isPercent ? pct : dec;
  if (Array.isArray(ci) && ci.length === 2) {
    return `95% CI [${format(ci[0])}, ${format(ci[1])}]`;
  }
  return "No CI (n = 0)";
}

function showError(message) {
  const el = $("perf-error");
  el.textContent = message;
  el.hidden = !message;
}

function buildMetricRow(leagueLabel, forecastLabel, metrics, rowClass = "") {
  const tr = node("tr", rowClass);
  const n = metrics && typeof metrics.n === "number" ? metrics.n : 0;
  const ci = (metrics && metrics.ci95) || {};
  tr.append(
    node("td", "", leagueLabel),
    node("td", "", forecastLabel),
    node("td", "", String(n)),
    node("td", "", formatMetricWithCi(metrics?.accuracy, ci.accuracy, true)),
    node("td", "", formatMetricWithCi(metrics?.log_loss, ci.log_loss, false)),
    node("td", "", formatMetricWithCi(metrics?.brier, ci.brier, false)),
  );
  return tr;
}

function buildGroupRows(leagueLabel, group) {
  const rows = [];
  if (!group) return rows;
  rows.push(buildMetricRow(leagueLabel, "Model", group.model, "perf-row-model"));
  rows.push(buildMetricRow(leagueLabel, "Always home", group.always_home));
  rows.push(
    buildMetricRow(leagueLabel, "Expanding league rate", group.expanding_rate),
  );
  const market = group.market;
  if (market && market.status === "available" && (market.metrics?.n || 0) > 0) {
    rows.push(buildMetricRow(leagueLabel, "Market", market.metrics));
    rows.push(
      buildMetricRow(
        leagueLabel,
        "Model on market games",
        market.model_same_games,
      ),
    );
    if (market.fixed_blend_same_games) {
      rows.push(
        buildMetricRow(
          leagueLabel,
          "Fixed 10/90 model-market blend",
          market.fixed_blend_same_games,
        ),
      );
    }
  } else {
    const tr = node("tr", "perf-row-muted");
    tr.append(
      node("td", "", leagueLabel),
      node("td", "", "Market (no market data)"),
      node("td", "", "0"),
      node("td", "", "—"),
      node("td", "", "—"),
      node("td", "", "—"),
    );
    rows.push(tr);
  }
  return rows;
}

function clampPct(value) {
  if (typeof value !== "number" || !Number.isFinite(value)) return 0;
  return Math.max(0, Math.min(100, value * 100));
}

function renderCalibration(sportData) {
  const scope = $("calibration-scope").value || "total";
  const group =
    scope === "total"
      ? sportData?.total
      : sportData?.leagues?.[scope] || sportData?.total;
  const bins = group?.calibration || [];
  $("calibration-empty").hidden = bins.length > 0;
  const rows = bins.map((bin) => {
    const tr = node("tr");
    const lo = Math.round((bin.lower || 0) * 100);
    const hi = Math.round((bin.upper || 0) * 100);
    tr.append(
      node("td", "", `${lo}%–${hi}%`),
      node("td", "", String(bin.n ?? 0)),
      node("td", "", pct(bin.forecast_mean)),
      node("td", "", pct(bin.observed_frequency)),
    );
    const barCell = node("td", "perf-bar-cell");
    const stack = node("div", "perf-bar-stack");
    const fTrack = node("div", "perf-bar-track");
    const fFill = node("div", "perf-bar-fill perf-bar-forecast");
    fFill.style.width = `${clampPct(bin.forecast_mean)}%`;
    fTrack.append(fFill);
    const oTrack = node("div", "perf-bar-track");
    const oFill = node("div", "perf-bar-fill perf-bar-observed");
    oFill.style.width = `${clampPct(bin.observed_frequency)}%`;
    oTrack.append(oFill);
    stack.append(fTrack, oTrack);
    barCell.append(stack);
    tr.append(barCell);
    return tr;
  });
  $("calibration-body").replaceChildren(...rows);
}

function renderClassFrequencies(sportData) {
  const section = $("class-freq-section");
  const freqs = sportData?.total?.class_frequencies;
  if (!freqs || typeof freqs !== "object") {
    section.hidden = true;
    $("class-freq-body").replaceChildren();
    return;
  }
  const order = sportData.class_order || Object.keys(freqs);
  const rows = order
    .filter((label) => freqs[label])
    .map((label) => {
      const item = freqs[label];
      const tr = node("tr");
      tr.append(
        node("td", "", label),
        node("td", "", String(item.top_pick_n ?? 0)),
        node("td", "", pct(item.top_pick_rate)),
        node("td", "", String(item.actual_n ?? 0)),
        node("td", "", pct(item.actual_rate)),
        node("td", "", pct(item.forecast_mean)),
      );
      return tr;
    });
  section.hidden = rows.length === 0;
  $("class-freq-body").replaceChildren(...rows);
}

function renderScoreDiagnostics(sportData) {
  const diagnostics = sportData?.total?.basketball_diagnostics;
  const measures = [
    ["Margin MAE", "margin_absolute_error", dec],
    ["Total MAE", "total_absolute_error", dec],
    ["80% margin interval coverage", "margin_in_80", pct],
    ["80% total interval coverage", "total_in_80", pct],
    ["80% margin interval mean width", "margin_width_80", dec],
    ["80% total interval mean width", "total_width_80", dec],
  ];
  const rows = [];
  for (const [label, key, format] of measures) {
    const value = diagnostics?.score?.[key];
    if (!value?.n) continue;
    const row = node("tr");
    row.append(node("td", "", label), node("td", "", String(value.n)),
      node("td", "", format(value.mean)));
    rows.push(row);
  }
  const picks = diagnostics?.winner_margin;
  $("score-disagreement").textContent = picks?.compared
    ? `Winner and margin disagreed in ${picks.different} of ${picks.compared} games. ` +
      `On those games, the probability pick was right ${picks.probability_pick_correct} times ` +
      `and the margin pick ${picks.margin_pick_correct} times.`
    : "";
  $("score-diagnostics-section").hidden = !rows.length && !picks?.compared;
  $("score-diagnostics-body").replaceChildren(...rows);
}

function renderDefinitions() {
  const dl = $("definitions-list");
  const defs = scorecard?.definitions || {};
  const children = [];
  for (const [key, value] of Object.entries(defs)) {
    const label = key.replace(/_/g, " ");
    children.push(
      node("dt", "", label.charAt(0).toUpperCase() + label.slice(1)),
      node("dd", "", String(value)),
    );
  }
  dl.replaceChildren(...children);
}

function renderSport() {
  for (const btn of document.querySelectorAll(".sport-tab")) {
    const selected = btn.dataset.sport === activeSport;
    btn.setAttribute("aria-selected", String(selected));
    btn.classList.toggle("active", selected);
  }
  const sportData = scorecard?.sports?.[activeSport];
  if (!sportData) {
    $("sport-cutoff").textContent = `No scorecard data for ${activeSport}.`;
    $("sport-meta").textContent = "";
    $("perf-total-n").textContent = "—";
    $("perf-total-acc").textContent = "—";
    $("perf-total-ll").textContent = "—";
    $("perf-total-brier").textContent = "—";
    $("league-table-body").replaceChildren();
    $("league-table-empty").hidden = false;
    $("calibration-body").replaceChildren();
    $("calibration-empty").hidden = false;
    $("class-freq-section").hidden = true;
    renderScoreDiagnostics();
    return;
  }

  const cutoff = sportData.cutoff_utc || "unavailable";
  const classes = (sportData.class_order || []).join(", ");
  $("sport-cutoff").textContent =
    `${activeSport.charAt(0).toUpperCase() + activeSport.slice(1)} ledger cutoff (UTC): ${cutoff}`;

  const metaParts = [];
  if (classes) metaParts.push(`Class order: ${classes}`);
  if (
    typeof sportData.publisher_finals_excluded_no_verified_kickoff === "number"
  ) {
    metaParts.push(
      `Excluded ${sportData.publisher_finals_excluded_no_verified_kickoff} publisher finals without verified kickoff`,
    );
  }
  const availability = sportData.availability?.total;
  if (availability) {
    metaParts.push(`Pending: ${availability.pending ?? 0}`);
    if (availability.final_conflict) metaParts.push(`Disputed finals: ${availability.final_conflict}`);
    if (availability.scored_without_observation) {
      metaParts.push(`Scored without final observation time: ${availability.scored_without_observation}`);
    }
  }
  $("sport-meta").textContent = metaParts.join(" · ");

  const totalModel = sportData.total?.model;
  $("perf-total-n").textContent =
    typeof totalModel?.n === "number" ? String(totalModel.n) : "—";
  $("perf-total-note").textContent = `${Object.keys(sportData.leagues || {}).length} leagues tracked`;
  $("perf-total-acc").textContent = pct(totalModel?.accuracy);
  $("perf-total-acc-ci").textContent = formatCiOnly(
    totalModel?.ci95?.accuracy,
    true,
  );
  $("perf-total-ll").textContent = dec(totalModel?.log_loss);
  $("perf-total-ll-ci").textContent = formatCiOnly(
    totalModel?.ci95?.log_loss,
    false,
  );
  $("perf-total-brier").textContent = dec(totalModel?.brier);
  const brierScale = activeSport === "basketball" ? "single-prob" : "3-class sum";
  $("perf-total-brier-ci").textContent =
    `${formatCiOnly(totalModel?.ci95?.brier, false)} · ${brierScale}`;

  const rows = [];
  rows.push(...buildGroupRows("Total", sportData.total));
  const leagueEntries = Object.entries(sportData.leagues || {});
  for (const [leagueCode, group] of leagueEntries) {
    rows.push(...buildGroupRows(leagueCode, group));
  }
  $("league-table-empty").hidden = rows.length > 0;
  $("league-table-body").replaceChildren(...rows);

  const select = $("calibration-scope");
  const options = [node("option", "", "Total")];
  options[0].value = "total";
  for (const [leagueCode] of leagueEntries) {
    const opt = node("option", "", leagueCode);
    opt.value = leagueCode;
    options.push(opt);
  }
  select.replaceChildren(...options);
  select.value = "total";
  renderCalibration(sportData);
  renderClassFrequencies(sportData);
  renderScoreDiagnostics(sportData);
}

const signed = (value, isPercent = false) => {
  if (typeof value !== "number" || !Number.isFinite(value)) return "—";
  const prefix = value > 0 ? "+" : "";
  return isPercent ? `${prefix}${(value * 100).toFixed(1)}pp` : `${prefix}${value.toFixed(4)}`;
};

function renderExperiments(data) {
  const meta = $("experiments-meta");
  const badge = $("experiments-verdict");
  const body = $("experiments-body");
  const empty = $("experiments-empty");
  if (!meta || !body || !empty) return;
  if (!data || !Array.isArray(data.experiments) || !data.experiments.length) {
    meta.textContent = "No paired experiment status report available.";
    if (badge) badge.textContent = "UNAVAILABLE";
    body.replaceChildren();
    empty.hidden = false;
    return;
  }
  const active =
    data.experiments.find((e) => e.status === "active") ||
    data.experiments.find((e) => e.experiment_id === data.active_experiment_id) ||
    data.experiments[0];
  const supersededCount = data.experiments.filter((e) => e !== active).length;
  meta.textContent = `Active ${active.short_id || active.experiment_id?.slice(0, 12) || "—"} · ${active.frozen_pairs ?? 0} frozen / ${active.settled_pairs ?? 0} settled · ${supersededCount} superseded · Checked ${data.settlement_checked_at_utc || "unavailable"}`;
  if (badge) badge.textContent = String(active.verdict || "unknown").replace(/_/g, " ").toUpperCase();
  const rows = Object.entries(active.leagues || {}).map(([league, info]) => {
    const tr = node("tr");
    tr.append(
      node("td", "", league),
      node("td", "", String(info.frozen_pairs ?? 0)),
      node("td", "", String(info.settled_pairs ?? 0)),
      node("td", "", signed(info.accuracy_delta, true)),
      node("td", "", signed(info.log_loss_delta, false)),
      node("td", "", String(info.n_still_needed ?? "—")),
      node("td", "", String(info.verdict || "—").replace(/_/g, " ")),
    );
    return tr;
  });
  empty.hidden = rows.length > 0;
  body.replaceChildren(...rows);
}

function renderRefreshHealth(data) {
  const meta = $("refresh-health-meta");
  const badge = $("refresh-health-badge");
  const grid = $("refresh-health-grid");
  const empty = $("refresh-health-empty");
  if (!meta || !grid || !empty) return;
  if (!data || !data.sports) {
    meta.textContent = "No saved collector refresh health report available.";
    if (badge) badge.textContent = "UNAVAILABLE";
    grid.replaceChildren();
    empty.hidden = false;
    return;
  }
  const km = data.known_missing || {};
  const daysLeft = typeof km.days_until_earliest_review === "number"
    ? ` (${km.days_until_earliest_review < 0 ? `${Math.abs(km.days_until_earliest_review)}d overdue` : `${km.days_until_earliest_review}d left`})`
    : "";
  meta.textContent = `Last refresh (UTC): ${data.observed_at_utc || "unavailable"} · ${km.total ?? 0} known-missing tracked · ${km.expired_count ?? 0} expired · Earliest review: ${km.earliest_review_by || "none"}${daysLeft}`;
  if (badge) {
    badge.textContent =
      data.exit_code !== 0
        ? "ATTENTION NEEDED"
        : (km.expiring_soon_count || 0) > 0
          ? `REVIEW DUE SOON (${km.expiring_soon_count})`
          : "HEALTHY / KNOWN GAPS ONLY";
  }
  const cards = Object.entries(data.sports).map(([sport, info]) => {
    const card = node("article", "health-card");
    const title = sport.charAt(0).toUpperCase() + sport.slice(1);
    card.append(
      node("div", "metric-label", `${title.toUpperCase()} COLLECTOR`),
      node("strong", "", String(info.status || "unknown").toUpperCase()),
      node(
        "small",
        "",
        `Known missing: ${info.known_missing_count ?? 0} · Unexpected: ${info.unexpected_count ?? 0}`,
      ),
    );
    if (Array.isArray(info.skipped_auto_disabled) && info.skipped_auto_disabled.length) {
      const skippedText = info.skipped_auto_disabled
        .map((item) => `${item.league} (${item.failure_count} fails)`)
        .join(", ");
      card.append(node("small", "health-sub", `Auto-disabled: ${skippedText}`));
    }
    return card;
  });
  empty.hidden = cards.length > 0;
  grid.replaceChildren(...cards);
}

async function loadOptional(url, renderer) {
  try {
    const response = await fetch(url, { cache: "no-store" });
    if (!response.ok) {
      renderer(null);
      return;
    }
    renderer(await response.json());
  } catch {
    renderer(null);
  }
}

async function load() {
  try {
    const response = await fetch("/api/performance", { cache: "no-store" });
    if (!response.ok) {
      let detail = `Server returned ${response.status}`;
      try {
        const body = await response.json();
        if (body?.error) detail = body.error;
      } catch {}
      throw Error(detail);
    }
    scorecard = await response.json();
    showError("");
    $("data-cutoff").textContent =
      `Data cutoff (UTC): ${scorecard.data_cutoff_utc || "unavailable"}`;
    const availableSports = Object.keys(scorecard.sports || {});
    if (availableSports.length && !scorecard.sports[activeSport]) {
      activeSport = availableSports[0];
    }
    renderDefinitions();
    renderSport();
  } catch (error) {
    $("data-cutoff").textContent = "Data cutoff (UTC): unavailable";
    showError(`Could not load live scorecard: ${error.message}`);
  }
  await Promise.all([
    loadOptional("/api/experiments", renderExperiments),
    loadOptional("/api/refresh-health", renderRefreshHealth),
  ]);
}

function init() {
  for (const btn of document.querySelectorAll(".sport-tab")) {
    btn.addEventListener("click", () => {
      activeSport = btn.dataset.sport;
      renderSport();
    });
  }
  $("calibration-scope").addEventListener("change", () => {
    renderCalibration(scorecard?.sports?.[activeSport]);
  });
  load();
}

const finalLabels = {
  pending: 'Final pending', reported_final: 'Final reported; verification pending',
  verified_final: 'Verified final', fixture_review: 'Fixture under review',
  final_conflict: 'Conflicting final evidence',
};
const coverageLabels = {
  confirmation_missing: 'Independent confirmation is missing. Check the fixture source.',
  source_missing: 'Source data is missing. Check the next source refresh.',
  source_error: 'Source refresh failed. Inspect the fixture source.',
  source_stale: 'Fixture confirmation is stale. Wait for a fresh check.',
  stale_confirmation: 'Fixture confirmation is stale. Wait for a fresh check.',
  identity_conflict: 'Fixture identities disagree. Resolve the source conflict.',
  fixture_conflict: 'Fixture evidence conflicts. Review the source records.',
  conflict: 'Fixture evidence conflicts. Review the source records.',
  postponed: 'The fixture was postponed. Check the revised kickoff.',
  fixture_review: 'The fixture is under review. Check the scheduling evidence.',
  outside_window: 'Outside the day-before recording window.',
  history_blocked: 'Team history needs review before a pair can be recorded.',
  pair_missing: 'The first live pair is still pending.',
  forecast_missing: 'The first live pair is still pending.',
  due_no_pair: 'The first live pair is still pending.',
  recorded: 'The coverage report lists a saved pair. Open its match record to verify it.',
  forecast_recorded: 'The coverage report lists a saved pair. Open its match record to verify it.',
};
const pairLabels = {
  ledger_not_published: 'The shadow ledger is awaiting its first publication.',
  pair_missing: 'No verified shadow pair is saved for this fixture.',
  choose_experiment: 'Choose the experiment to compare. Each experiment has its own cutoff.',
  pair_mismatch: 'The saved roles cannot be paired. Check fixture identity, source and UTC cutoff.',
  pair_model_same: 'Both saved roles carry the same model ID. This record cannot be exported as a model comparison.',
  identity_mismatch: 'The saved evidence points to different fixtures. Review the match identity.',
  ambiguous_pair: 'Multiple records claim this fixture. Review the selected experiment.',
  record_corrupt: 'The shadow record failed verification. Review the saved record before exporting.',
};
const classNames = {home: 'Home', draw: 'Draw', away: 'Away'};
let matchOffset = 0;
let matchListVersion = 0;
let matchDetailVersion = 0;
let matchTrigger = null;

function utcLabel(value) {
  return value ? String(value).replace('T', ' ').replace(/(?:\+00:00|Z)$/, ' UTC') : 'Unavailable';
}

function sourceLink(label, value) {
  try {
    const url = new URL(value);
    if (url.protocol !== 'https:' || url.username || url.password) return null;
    const link = node('a', 'match-source', label);
    link.href = url.href;
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
    return link;
  } catch {
    return null;
  }
}

function facts(items) {
  const list = node('dl', 'match-facts');
  for (const [label, value] of items) {
    const dd = node('dd');
    if (typeof value === 'object' && value !== null) dd.append(value);
    else dd.textContent = value ?? 'Unavailable';
    list.append(node('dt', '', label), dd);
  }
  return list;
}

async function matchJSON(path, params) {
  const response = await fetch(`${path}?${params}`, {cache: 'no-store'});
  const body = await response.json();
  if (!response.ok) throw Error(body.error || 'The match request failed.');
  return body;
}

function coverageText(row) {
  return Object.hasOwn(coverageLabels, row.status) ? coverageLabels[row.status]
    : 'This coverage status needs review. Check the reason and source.';
}

function appendCoverageReasons(container, row) {
  const published = Array.isArray(row.published_skip_reasons) ? row.published_skip_reasons : [];
  const reasons = [row.reason_detail, ...published]
    .filter(reason => typeof reason === 'string' && reason.trim())
    .map(reason => reason.trim());
  for (const reason of new Set(reasons)) container.append(node('p', 'muted', reason));
}

function renderCoverage(report) {
  const panel = $('match-coverage');
  panel.hidden = report?.spec !== 'ligue1-coverage-v1';
  if (panel.hidden) return;
  const run = {published: 'Run published', not_published: 'Run awaiting publication', unknown: 'Run publication unknown'};
  const source = {healthy: 'Sources current', partial: 'Source coverage partial', stale: 'Sources stale', unknown: 'Source status unknown'};
  const description = node('p', 'muted', `${run[report.run_state] || run.unknown} · ${source[report.source_state] || source.unknown}`);
  const window = facts([
    ['Window (UTC)', `${utcLabel(report.window_start_utc)} to ${utcLabel(report.window_end_utc)}`],
    ['Source check (UTC)', utcLabel(report.source_checked_at_utc)],
    ['Inside window', String(report.inside ?? 0)], ['Window unknown', String(report.unknown ?? 0)],
  ]);
  const list = node('ul', 'match-coverage-list');
  for (const row of report.fixtures || []) {
    const entry = node('li');
    entry.append(node('strong', '', `${row.home || 'Unknown home'} – ${row.away || 'Unknown away'}`),
      node('p', '', coverageText(row)), node('small', 'muted', `${row.window_membership || 'unknown'} · ${utcLabel(row.kickoff_utc)}`));
    appendCoverageReasons(entry, row);
    const link = sourceLink('Fixture source', row.source_url);
    if (link) entry.append(link);
    list.append(entry);
  }
  $('match-coverage-body').replaceChildren(description, window, list);
}

async function loadMatches(offset = 0) {
  const version = ++matchListVersion;
  const filters = new FormData($('match-filters'));
  const params = new URLSearchParams({sport: activeSport, offset: String(offset)});
  for (const [name, value] of filters) if (value) params.set(name, value);
  $('match-list-status').textContent = 'Loading match records…';
  $('match-list').replaceChildren();
  $('match-paging').hidden = true;
  try {
    const result = await matchJSON('/api/performance/matches', params);
    if (version !== matchListVersion) return;
    matchOffset = result.offset;
    const select = $('match-league');
    const league = select.value;
    const options = [node('option', '', 'All')];
    options[0].value = '';
    for (const id of result.leagues || []) {
      const option = node('option', '', id);
      option.value = id;
      options.push(option);
    }
    select.replaceChildren(...options);
    if (result.leagues?.includes(league)) select.value = league;
    const entries = (result.matches || []).map((match) => {
      const item = node('li');
      const button = node('button', 'match-result');
      button.type = 'button';
      button.append(node('strong', '', `${match.home} – ${match.away}`),
        node('span', 'muted', `${match.league} · ${match.kickoff_utc ? utcLabel(match.kickoff_utc) : (match.match_date || 'Kickoff unavailable')} · ${finalLabels[match.final_status] || 'Status unknown'}`));
      button.addEventListener('click', () => openMatch(match, button));
      item.append(button);
      return item;
    });
    $('match-list').replaceChildren(...entries);
    const range = entries.length ? `${offset + 1}–${offset + entries.length} of ${result.total} match records.`
      : (offset ? 'No records on this page.' : 'No saved match records match these filters.');
    $('match-list-status').textContent = range + (result.unreadable ? ' Some local records could not be read.' : '');
    $('match-prev').disabled = offset === 0;
    $('match-next').disabled = offset + entries.length >= result.total;
    $('match-paging').hidden = offset === 0 && $('match-next').disabled;
    renderCoverage(result.coverage);
  } catch (error) {
    if (version !== matchListVersion) return;
    $('match-coverage').hidden = true;
    $('match-list-status').textContent = error.message;
  }
}

function modelCard(model) {
  const card = node('article', 'match-model');
  const label = {production: 'First production forecast', reference: 'Shadow reference', candidate: 'Shadow candidate'};
  const expected = model.expected_home != null && model.expected_away != null
    ? `${dec(model.expected_home, 2)} – ${dec(model.expected_away, 2)}` : 'Unavailable';
  const range = (value) => Array.isArray(value) ? `${dec(value[0], 2)} to ${dec(value[1], 2)}` : 'Unavailable';
  const training = model.training_cutoff && !String(model.training_cutoff).includes('T')
    ? `${model.training_cutoff} (date only)` : utcLabel(model.training_cutoff);
  card.append(node('h3', '', label[model.role]), node('p', 'match-model-id', model.model_id),
    facts([
      ['Recorded (UTC)', utcLabel(model.recorded_at_utc)], ['Training cutoff', training],
      ...model.class_labels.map((label, i) => [`${classNames[label] || label} probability`, pct(model.probabilities[i])]),
      ['Expected score (home–away)', expected], ['80% total interval', range(model.total_interval_80)],
      ['80% margin interval', range(model.margin_interval_80)],
      [model.hash_verified ? 'Native hash verified' : 'Native record hash', model.native_sha256],
    ]));
  return card;
}

function renderMatch(match, params, reload) {
  $('match-dialog-title').textContent = `${match.home} – ${match.away}`;
  const body = $('match-detail-body');
  const start = match.kickoff_utc ? utcLabel(match.kickoff_utc) :
    (match.match_date ? `${match.match_date} (date only)` : 'Unavailable');
  const result = match.final || {};
  const header = facts([
    ['League', match.league], ['Fixture ID', match.event_id], ['Provider ID', match.provider_event_id],
    ['Kickoff (UTC)', start], ['Kickoff source', sourceLink('Open saved fixture source', match.source_url)],
    ['Final status', finalLabels[result.status] || 'Status unknown'],
    ...(result.score ? [['Final score (home–away)', result.score.join(' – ')],
      ['First final observed (UTC)', utcLabel(result.observed_at_utc)], ['Final source', sourceLink('Open observed result', result.source_url)]] : []),
  ]);
  body.replaceChildren(header);
  if (match.coverage) {
    const status = node('div', 'match-coverage-note');
    status.append(node('strong', '', 'Source coverage'), node('p', '', coverageText(match.coverage)));
    appendCoverageReasons(status, match.coverage);
    body.append(status);
  }
  if (match.production) body.append(modelCard(match.production));
  const comparison = node('section', 'match-comparison');
  comparison.append(node('h3', '', 'Shadow comparison'));
  if ((match.experiments || []).length > 1) {
    const label = node('label', 'match-experiment', 'Experiment');
    const select = node('select');
    const first = node('option', '', 'Choose an experiment');
    first.value = '';
    select.append(first);
    for (const id of match.experiments) {
      const option = node('option', '', id.slice(0, 12));
      option.value = id;
      select.append(option);
    }
    select.value = match.pair?.experiment_id || params.get('experiment') || '';
    select.addEventListener('change', () => reload(select.value));
    label.append(select);
    comparison.append(label);
  }
  if (!match.pair) {
    comparison.append(node('p', 'muted', pairLabels[match.pair_state] || 'The shadow record could not be verified.'));
  } else {
    comparison.append(facts([['Shared kickoff (UTC)', utcLabel(match.pair.kickoff_utc)],
      ['Shared freeze (UTC)', utcLabel(match.pair.recorded_at_utc)],
      ['Provider ID', match.pair.provider_event_id], ['Pair source', sourceLink('Open saved fixture source', match.pair.source_url)]]));
    const grid = node('div', 'match-pair-grid');
    grid.append(...match.pair.models.map(modelCard));
    comparison.append(grid);
    const actions = node('div', 'match-actions');
    const exportParams = new URLSearchParams(params);
    exportParams.set('experiment', match.pair.experiment_id);
    for (const [file, label] of [['predictions', 'Download verified pair JSONL'],
      ...(match.final_exportable ? [['final', 'Download verified final JSONL']] : [])]) {
      const link = node('a', 'match-control', label);
      link.href = `/api/performance/match/${file}.jsonl?${exportParams}`;
      actions.append(link);
    }
    comparison.append(actions);
  }
  body.append(comparison);
}

function openMatch(match, trigger) {
  const dialog = $('match-dialog');
  matchTrigger = trigger;
  $('match-dialog-title').textContent = `${match.home} – ${match.away}`;
  if (typeof dialog.showModal === 'function') dialog.showModal();
  else dialog.setAttribute('open', '');
  $('match-close').focus();
  const params = new URLSearchParams({sport: match.sport, league: match.league, event_id: match.event_id});
  async function refresh(experiment) {
    if (experiment) params.set('experiment', experiment); else params.delete('experiment');
    const version = ++matchDetailVersion;
    $('match-detail-status').textContent = 'Verifying saved match records…';
    $('match-detail-body').replaceChildren();
    $('match-close').focus();
    try {
      const answer = await matchJSON('/api/performance/match', params);
      if (version !== matchDetailVersion) return;
      renderMatch(answer, params, refresh);
      $('match-detail-status').textContent = '';
    } catch (err) {
      if (version === matchDetailVersion) $('match-detail-status').textContent = err.message;
    }
  }
  refresh();
}

function returnMatchFocus() {
  ++matchDetailVersion;
  matchTrigger?.focus();
  matchTrigger = null;
}

function initMatches() {
  const explorer = $('match-explorer');
  const dialog = $('match-dialog');
  explorer.addEventListener('toggle', () => {if (explorer.open) loadMatches();});
  for (const btn of document.querySelectorAll('.sport-tab')) btn.addEventListener('click', () => {
    $('match-league').value = '';
    if (explorer.open) loadMatches();
  });
  $('match-filters').addEventListener('submit', (event) => {event.preventDefault(); loadMatches();});
  $('match-prev').addEventListener('click', () => loadMatches(Math.max(0, matchOffset - 40)));
  $('match-next').addEventListener('click', () => loadMatches(matchOffset + 40));
  function close() {
    if (typeof dialog.close === 'function') dialog.close();
    else {dialog.removeAttribute('open'); returnMatchFocus();}
  }
  $('match-close').addEventListener('click', close);
  dialog.addEventListener('close', returnMatchFocus);
  dialog.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && dialog.open && typeof dialog.close !== 'function') close();
  });
}

init();
initMatches();
