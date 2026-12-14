from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

from scripts import audit_tr1_friday_priors as audit


class FridayPriors(TestCase):
    def test_cutoff_is_strict(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "1.html").write_bytes(b"not parsed")
            for late in (audit.CUTOFF, audit.CUTOFF + timedelta(seconds=1)):
                (root / "1.utc").write_text(late.isoformat())
                with self.assertRaisesRegex(ValueError, "late capture"):
                    audit.fields(root, "1")

    def test_tied_or_unordered_kickoffs_rejected(self):
        day = audit.CUTOFF
        row = (day, set("abc"), {})
        with self.assertRaisesRegex(ValueError, "chronological"):
            audit.counts([row, row, row])

    def test_counts_from_distinct_ordered_xis(self):
        time = audit.CUTOFF - timedelta(days=3)
        squads = [{1, 2, 3}, {1, 2, 4}, {1, 4, 5}]
        rows = [(time + timedelta(days=index), squad, {}) for index, squad in enumerate(squads)]
        self.assertEqual(audit.counts(rows),
                         dict(starters_all_three=1, newest_vs_previous=2, newest_vs_oldest=1))

    def test_incomplete_prior_is_rejected(self):
        parser = Mock()
        parser.roster.return_value = [str(i) for i in range(10)]
        parser.label.return_value = "İlk 11"
        rows = (parser, audit.CUTOFF - timedelta(days=2), ["A", "B"], ["0", "0"],
                {"captured_utc": (audit.CUTOFF - timedelta(days=1)).isoformat()})
        with patch.object(audit, "fields", return_value=rows):
            with self.assertRaisesRegex(ValueError, "incomplete historical XI"):
                audit.enrolled_prior(Path("."), "1", "A")
