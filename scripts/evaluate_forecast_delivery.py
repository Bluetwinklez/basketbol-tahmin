"""Score a canonical delivery at a fixed instant without writing any ledgers."""

import argparse
from hashlib import sha256
import json
from pathlib import Path

from bbtahmin.independent_evaluation import evaluate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--predictions", required=True, type=Path)
    parser.add_argument("--finals", required=True, type=Path)
    parser.add_argument("--policy", required=True, type=Path)
    parser.add_argument("--baseline", required=True, type=Path)
    parser.add_argument("--as-of", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    inputs = {name: getattr(args, name).read_bytes()
              for name in ("predictions", "finals", "policy", "baseline")}
    report = evaluate(
        [json.loads(line) for line in inputs["predictions"].splitlines() if line.strip()],
        [json.loads(line) for line in inputs["finals"].splitlines() if line.strip()],
        json.loads(inputs["policy"]), args.as_of, json.loads(inputs["baseline"]),
    )
    report["input_sha256"] = {name: sha256(content).hexdigest() for name, content in inputs.items()}
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
