import numpy as np
import pandas as pd

from scripts.evaluate_japan_lead_time import power, visible


def test_previous_day_result_is_visible_only_after_the_game():
    starts = pd.to_datetime(["2026-12-19T05:05Z", "2026-12-20T04:05Z", "2026-12-26T05:05Z"])
    rows = pd.DataFrame(dict(league="JP_B1", start=starts, home="a", away="b"))
    # The first game ends about 07:20 UTC, so a 06:30 run misses it. The third game has no recent one.
    assert visible(rows, (6.5, 9)) == dict(games=1, result_visible_by_run_hour_utc={"6.5": 0., "9": 1.})


def test_power_grows_with_the_sample_and_is_low_without_an_effect():
    rng = np.random.default_rng(1)
    stale = rng.uniform(.3, .7, 2000)
    y = (rng.random(2000) < np.clip(stale + .1 * np.sign(stale - .5), 0, 1)).astype(int)
    rows = pd.DataFrame(dict(day=np.arange(2000) // 10, y=y, stale=stale, fresh=np.clip(stale + .1 * np.sign(stale - .5), 0, 1)))
    assert power(rows, 1500) > power(rows, 200) > power(rows, 200, 0.)
    assert power(rows, 1500, 0.) < .06
