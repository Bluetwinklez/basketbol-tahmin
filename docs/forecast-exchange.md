# Forecast exchange validation

The exchange validates independently delivered predictions at a fixed evaluation cutoff. It reads UTF-8 JSONL and emits an audit JSON. The validator runs offline and does not modify forecast, result, or shadow records.

## Run

From a checkout with the package installed (or `PYTHONPATH=src`):

```sh
python -m scripts.verify_forecast_exchange --predictions predictions.jsonl --finals finals.jsonl --require-finals --output audit.json
python -m scripts.verify_forecast_exchange --format claude-football --predictions predictions.jsonl --finals archive-finals.jsonl --require-finals
python -m scripts.verify_forecast_exchange --format gemini-basketball --predictions rows.jsonl
```

A failed validation returns a nonzero exit status. Without `--require-finals`, a verified pair with no matching final is counted as pending. `--output` creates a new file and refuses to overwrite an existing one. Input SHA-256 hashes are included in the audit. `--finals-format canonical` can be supplied when using the Claude adapter with already normalized finals.

## File contract

Use the [JSON Schema](forecast-exchange.schema.json) per row. Keep prediction and final rows in separate files. The Python verifier also checks chronology, probability sums, interval ordering and cross-row relationships.

| Field | Meaning |
|---|---|
| `sport`, `league`, `season`, `event_id` | Stable fixture identity. A provider event ID, when present, must map to one fixture within the sport and league. |
| `provider_event_id`, `match_date`, `kickoff_utc` | Provider identity, UTC match day and real kickoff. Provider ID and kickoff may be null in applicable archive deliveries. |
| `cutoff_kind` | `hypothetical_archive` for replay evidence and `live_frozen` for pregame evidence. Joins keep the two apart. |
| `cutoff_utc`, `lead_days` | Shared forecast cutoff and UTC calendar-day difference. For live rows supply the actual pregame freeze instant as the cutoff. A training cutoff may precede it and is a separate concept. |
| `experiment`, `period`, `variant`, `model_id` | Panel identifiers, reference/candidate role and stable model identifier. |
| `class_labels`, `probabilities`, `selected` | Football `[home, draw, away]`, basketball `[home, away]`. Supply recorded selection as a boolean, even when false. |
| `expected_home`, `expected_away`, `margin_interval_80`, `total_interval_80`, `nominal_coverage` | Optional forecast outputs. A probability-only model can omit them. Supply both expected scores when supplying one and `nominal_coverage: 0.8` when supplying an 80% interval. |
| `score`, `source`, `first_final_observed_utc` | In a final row, ordered home/away scores, HTTPS provenance and first observed result time. Archive observation time can be null. |

One reference and one candidate are required for the same evidence kind, experiment, period, lead, sport, league, season and fixture. Their provider ID, UTC match day, kickoff and forecast cutoff must agree. Timestamps with different offsets may represent the same instant. The cutoff must precede kickoff. When football archive data has a date only, an earlier UTC cutoff day is required and no kickoff is invented.

Live finals require provider ID, kickoff and first observation. The final must match fixture identity and UTC date, and matched live kickoff and provider must exactly agree with the pair. A moved kickoff requires separate review. Archive joins can use the stable fixture ID and UTC day if a kickoff is unavailable. The exchange checks supplied evidence and is separate from the native shadow ledger's checksum, history and source-verification gates.

Panels report paired and scored fixture counts, pending finals, probabilities scored against the same outcomes, date-block uncertainty and recorded selection coverage. Brier is summed over classes. Divide basketball Brier by two for the live scorecard convention. Score and interval fields are validated structurally. This audit scores winner probabilities; score and interval metric reports remain separate. Counts are per panel; an event can appear in multiple experiments or horizons, with a separate distinct-fixture count. The audit does not promote a model.

## Compatibility with current deliveries

- **Claude football:** A single exported Opponent reference is used in the Davidson comparison and in the draw comparison when that candidate was evaluated. Calibration has Davidson only. One-day and seven-day forecasts, and the calibration, selection and exploratory periods, remain separate.
- **Gemini basketball:** The producer's UTC day-start replay marker becomes archive evidence with zero calendar days of lead. The three experiment identifiers stay separate. For scoring, supply matching canonical finals with the same UTC dates and kickoff where available.
- **Ligue 1 forward tests:** Export verified native ledger facts with `live_frozen`. Forecasts frozen the preceding UTC day have `lead_days: 1`. The exchange does not register the experiment, run the GitHub workflow, or modify the native ledger.
