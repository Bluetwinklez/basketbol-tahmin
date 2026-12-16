from dataclasses import dataclass
import unittest
from unittest.mock import patch

import pandas as pd

from scripts.evaluate_football_h2h import adjust, cohort, pair


@dataclass
class Reference:
    def predict(self, *_clubs):
        return {"probabilities": {"home": .4, "draw": .3, "away": .3}}


class PairDraw(unittest.TestCase):
    def test_fallback_and_unordered_pair(self):
        p = [.4, .3, .3]
        self.assertEqual(adjust(p, [], 4, 12), p)
        self.assertEqual(pair("Man U", "Leeds"), pair(" Leeds ", "MAN U"))

    def test_smoothing_and_winner_odds(self):
        p = [.51, .29, .20]
        high = adjust(p, [1] * 6, 30, 100)
        low = adjust(p, [0] * 6, 30, 100)
        self.assertGreater(high[1], p[1])
        self.assertLess(low[1], p[1])
        self.assertAlmostEqual(sum(high), 1)
        self.assertAlmostEqual(high[0] / high[2], p[0] / p[2])

    @patch("scripts.evaluate_football_h2h.fit", return_value=Reference())
    @patch("scripts.evaluate_football_h2h.LEAGUES", ("EN1",))
    def test_same_day_and_future_are_not_available(self, _fit):
        frame = pd.DataFrame([
            dict(event_id="old", date="2025-06-03", home="A", away="B", home_goals=1, away_goals=1),
            dict(event_id="first", date="2025-08-09", home="A", away="B", home_goals=2, away_goals=1),
            dict(event_id="same", date="2025-08-09", home="B", away="A", home_goals=0, away_goals=0),
            dict(event_id="later", date="2025-08-10", home="A", away="B", home_goals=0, away_goals=3),
        ])
        frame["league"], frame["status"] = "EN1", "final"
        frame["season"] = ["2024-25", "2025-26", "2025-26", "2025-26"]
        a = cohort(frame)
        frame.loc[2, "home_goals"] = 5
        frame.loc[3, "away_goals"] = 0
        b = cohort(frame)
        self.assertEqual([r["evidence"] for r in a], [1, 1, 3])
        self.assertEqual(a[0]["h2h"], b[0]["h2h"])
        self.assertEqual(a[1]["h2h"], b[1]["h2h"])
        self.assertNotEqual(a[2]["h2h"], b[2]["h2h"])
