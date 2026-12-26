# Match records and verified JSONL

Run the local app from the checkout with the package installed, or set
`PYTHONPATH=src`. Start it with `python -m bbtahmin app --no-browser`.
Open **Live performance → Football or Basketball → Match records**. Search by
team, archive match ID or provider ID. League and final-status filters can be
combined. Select a match to inspect it and press Escape to return focus to it.

The first production forecast is selected by UTC freeze time. The original
fixture date, verified kickoff, training cutoff, and record timestamp are
separate. A date-only fixture stays date-only. Later coverage or settlement
evidence is shown separately from what the original forecast knew.

Select a shadow experiment when multiple experiments have saved a pair for the
same fixture. The comparison requires both native records to agree on identity,
provider ID and forecast cutoff. The native record checksum is recomputed both
for display and before download. A probability-only candidate has unavailable
score and interval values. Pending fixtures show probabilities and final status.

## Read-only HTTP routes

All routes use the existing loopback host check. They return `no-store`.
The filesystem roots are fixed workspace ledger locations.

| GET | Parameters and result |
| --- | --- |
| `/api/performance/matches` | Optional `sport`, `league`, `status`, `q` and `offset`. Returns `scorecard-match-list-v1`, up to 40 metadata rows, the total, available leagues and optional source coverage. |
| `/api/performance/match` | Exact `sport`, `league`, `event_id`, optional `experiment`. Returns `scorecard-match-detail-v1`, first verified production record when present, final status, experiment choices and the verified pair when available. |
| `/api/performance/match/predictions.jsonl` | Same identity parameters. Downloads two UTF-8 `forecast-exchange-prediction-v1` rows in reference/candidate order. |
| `/api/performance/match/final.jsonl` | Same identity parameters. Downloads one `forecast-exchange-final-v1` row only if independently captured final evidence agrees with the selected pair. |

Errors expose a short code and message. Unknown identities return 404.
Conflicting identity or cutoff, failed native verification, and missing pair
are distinct states. An intact first forecast can still be inspected when the
shadow comparison fails. An unreadable native file without recoverable identity
is counted in the list warning.

The optional coverage consumer reads `data/ligue1_coverage/latest.json` with
`spec: ligue1-coverage-v1`. The report exposes publication and source health
once plus each fixture’s own disposition. Only rows marked `inside` count
toward the window. Unknown membership is shown separately. Details attach a
coverage row only when league, event ID and provider ID agree. A missing or
unsupported optional report leaves the scorecard usable.

### Verify the download offline

```sh
python -m scripts.verify_forecast_exchange --predictions verified-pair.jsonl
python -m scripts.verify_forecast_exchange --predictions verified-pair.jsonl --finals verified-final.jsonl --require-finals
```

The first command treats missing finals as pending. The native SHA-256 shown
in the UI belongs to the saved ledger record. The verifier independently
hashes the downloaded exchange files. JSONL preserves the recorded
probabilities and deterministic UTF-8 ordering.

On the common base, the published Ligue 1 Davidson–Elo experiment contains
zero saved pairs. The regression examples use synthetic records and outcomes.
The production ledger remains a usable read-only source for individual
records. A shadow record without a provider ID, real kickoff or season cannot
be exported as live exchange evidence. Some historical shadow policies store
the same native model ID for both roles. Those records are ineligible for
exchange export under its distinct-model rule.
