"""Text files must be read and written as UTF-8 on every platform.

Windows defaults to the ANSI code page (cp1252), so an encoding-less ``read_text()``
fails on Turkish or other non-ASCII data that Linux CI reads without complaint.
"""

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
# Prediction modules are part of the frozen prediction fingerprint; editing them resets
# running shadow cohorts, so they are fixed together with the next model change.
DEFERRED = {"src/bbtahmin/cba_model.py", "src/bbtahmin/football/data.py"}
BARE = re.compile(r"\.read_text\(\)|\.open\('x'\)")


def test_no_encoding_less_text_reads_outside_deferred_prediction_modules():
    offenders = []
    for folder in ("src", "scripts", "tests"):
        for path in sorted((ROOT / folder).rglob("*.py")):
            relative = path.relative_to(ROOT).as_posix()
            if relative in DEFERRED or path == Path(__file__).resolve():
                continue
            for number, line in enumerate(path.read_text(encoding="utf8").splitlines(), 1):
                if BARE.search(line):
                    offenders.append(f"{relative}:{number}")
    assert not offenders, "Pass encoding='utf8': " + ", ".join(offenders)
