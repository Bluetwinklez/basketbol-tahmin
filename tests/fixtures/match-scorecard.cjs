// Deliberately synthetic UI evidence. Native verification is covered in the Python API tests.
const kickoff = '2025-12-04T19:45:00+00:00';
const freeze = '2025-12-03T06:45:00+00:00';
const experiment = 'a'.repeat(64);
const source = 'https://www.espn.com/soccer/game/_/gameId/1234';
const match = {
  sport: 'football', league: 'FR1', event_id: 'fixture-1',
  home: 'Toulouse <img src=x>', away: 'Paris Saint-Germain',
  kickoff_utc: kickoff, provider_event_id: '1234', final_status: 'pending',
};
const model = (role, model_id) => ({
  role, model_id, recorded_at_utc: freeze, training_cutoff: '2025-12-03T00:00:00+00:00',
  class_labels: ['home', 'draw', 'away'], probabilities: [.28, .27, .45],
  native_sha256: 'b'.repeat(64), hash_verified: true,
});
const coverage = {
  spec: 'ligue1-coverage-v1', run_state: 'published', source_state: 'partial',
  window_start_utc: '2025-12-04T00:00:00+00:00', window_end_utc: '2025-12-05T00:00:00+00:00',
  inside: 1, unknown: 1, fixtures: [
    {...match, fixture_key: 'inside-1', status: 'confirmation_missing', window_membership: 'inside',
      reason_detail: 'Unknown publisher response', source_url: 'javascript:alert(9)',
      published_skip_reasons: ['Unknown publisher response', 'History incomplete <img src=x>', 'Verification timed out']},
    {fixture_key: 'unknown-1', status: 'new-status', window_membership: 'unknown'},
  ],
};
const matchList = {matches: [match], leagues: ['FR1'], total: 1, offset: 0, coverage};
const matchDetail = {
  ...match, source_url: source, final: {status: 'pending'}, coverage: coverage.fixtures[0],
  production: model('production', 'football-opponent-v1'), pair_state: 'verified',
  experiments: [experiment], final_exportable: false,
  pair: {experiment_id: experiment, provider_event_id: '1234', kickoff_utc: kickoff,
    recorded_at_utc: freeze, source_url: source, models: [
      {...model('reference', 'football-opponent-v1'), expected_home: 1.2, expected_away: 1.5},
      model('candidate', 'davidson-elo-v1'),
    ]},
};
module.exports = {matchList, matchDetail};
