from unittest import TestCase

from scripts.replay_tr1_lineup_core import expected


def eleven(start):
    return {str(x) for x in range(start, start+11)}


class LineupCore(TestCase):
    def test_repeated_starter_can_replace_latest_one_off_starter(self):
        latest = eleven(10)
        result = expected([eleven(1), eleven(2), latest])
        self.assertIn("2", result)
        self.assertNotIn("20", result)
        self.assertEqual(len(result), 11)

    def test_unchanged_lineup_is_preserved(self):
        xi = eleven(1)
        self.assertEqual(xi, expected([xi]*3))

    def test_wrong_history_length_and_incomplete_roster_fail(self):
        xi = eleven(1)
        for prior in ([xi, xi], [xi, xi, set()]):
            with self.assertRaisesRegex(ValueError, "three complete"):
                expected(prior)
