"""Validate canonical JSONL or the Claude/Gemini archive delivery formats."""

import argparse
import hashlib
import json
from pathlib import Path

from bbtahmin.forecast_exchange import ARCHIVE, FINAL_SPEC, PREDICTION_SPEC, _timestamp, verify_delivery


def _object(fields):
    result = dict(fields)
    if len(fields) != len(result):
        raise ValueError("Duplicate JSON field")
    return result


def read_jsonl(path):
    raw = path.read_bytes()
    rows = []
    for number, line in enumerate(raw.decode("utf-8-sig").splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line, object_pairs_hook=_object)
            if not isinstance(row, dict):
                raise ValueError("Expected a JSON object")
        except ValueError as exc:
            raise ValueError(f"{path}:{number}: {exc}") from exc
        rows.append(row)
    return rows, hashlib.sha256(raw).hexdigest()


def adapt_predictions(rows, format_name):
    if format_name == "canonical":
        yield from rows
        return
    for row in rows:
        if format_name == "claude-football":
            if (row.get("sport") != "football" or row.get("cutoff_kind") != ARCHIVE
                    or row.get("period") not in ("calibration", "selection", "exploratory_test")):
                raise ValueError("Unexpected Claude football archive row")
            model = row.get("model_id")
            reference = row.get("variant") == "reference"
            if reference and model == "opponent":
                # The export stores one reference; export it in both comparisons
                # only in periods in which the producer evaluated both candidates.
                yield dict(row, spec=PREDICTION_SPEC, experiment="davidson_elo")
                if row["period"] != "calibration":
                    yield dict(row, spec=PREDICTION_SPEC, experiment="opponent_draw")
            elif row.get("variant") == "candidate" and model in ("davidson_elo", "opponent_draw"):
                if model == "opponent_draw" and row["period"] == "calibration":
                    raise ValueError("Unexpected draw candidate in Claude calibration period")
                yield dict(row, spec=PREDICTION_SPEC, experiment=model)
            else:
                raise ValueError("Unexpected model or variant in Claude football export")
        else:
            if (row.get("sport") != "basketball"
                    or row.get("cutoff_kind") != "hypothetical_archive_utc_day_start"):
                raise ValueError("Unexpected Gemini basketball archive row")
            # Its published contract uses UTC day-start and explicit kickoff.
            kickoff = _timestamp(row.get("kickoff_utc"), "kickoff_utc")
            cutoff = _timestamp(row.get("cutoff_utc"), "cutoff_utc")
            if cutoff != cutoff.normalize() or kickoff.date() != cutoff.date():
                raise ValueError("Gemini export requires the kickoff day's UTC midnight cutoff")
            yield dict(row, spec=PREDICTION_SPEC, cutoff_kind=ARCHIVE,
                       match_date=kickoff.date().isoformat(), lead_days=0, period="archive_replay")


def adapt_finals(rows, format_name):
    if format_name == "canonical":
        yield from rows
        return
    for row in rows:
        if row.get("sport") != "football":
            raise ValueError("Unexpected Claude archive final")
        yield {"provider_event_id": None, "kickoff_utc": None, **row,
               "spec": FINAL_SPEC, "cutoff_kind": ARCHIVE}


def run(predictions, finals=None, *, format_name="canonical", finals_format=None, require_finals=False):
    rows, prediction_hash = read_jsonl(predictions)
    inputs = {"predictions_sha256": prediction_hash}
    result_rows = []
    if finals is not None:
        result_rows, final_hash = read_jsonl(finals)
        inputs["finals_sha256"] = final_hash
    if finals_format is None:
        finals_format = "claude-football" if format_name == "claude-football" else "canonical"
    report = verify_delivery(adapt_predictions(rows, format_name),
                             adapt_finals(result_rows, finals_format),
                             require_finals=require_finals)
    report["inputs"] = inputs
    report["prediction_format"] = format_name
    if finals is not None:
        report["final_format"] = finals_format
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--predictions", required=True, type=Path)
    parser.add_argument("--finals", type=Path)
    parser.add_argument("--format", dest="format_name", default="canonical",
                        choices=("canonical", "claude-football", "gemini-basketball"))
    parser.add_argument("--finals-format", choices=("canonical", "claude-football"))
    parser.add_argument("--require-finals", action="store_true")
    parser.add_argument("--output", type=Path, help="New JSON report path, otherwise print to stdout")
    args = parser.parse_args()
    if args.require_finals and args.finals is None:
        parser.error("--require-finals requires --finals")
    try:
        report = run(args.predictions, args.finals, format_name=args.format_name,
                     finals_format=args.finals_format, require_finals=args.require_finals)
        encoded = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        if args.output is not None:
            with args.output.open("x", encoding="utf-8") as stream:
                stream.write(encoded)
        else:
            print(encoded, end="")
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Forecast exchange validation failed: {exc}\n")


if __name__ == "__main__":
    main()
