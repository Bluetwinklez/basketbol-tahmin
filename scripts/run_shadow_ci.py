"""Run the canonical paired cycle and summarize its active experiment."""

import os
from pathlib import Path

ROOT = Path("data/improvement_shadow")
# A shadow check is large and changes slowly, so a fresh full check pays off early.
MAX_SHARE = .1


def render_summary(report):
    experiment_id = report["experiment_id"]
    active = [experiment for experiment in report["experiments"] if experiment["active_experiment"]]
    if len(active) != 1 or active[0]["experiment_id"] != experiment_id:
        raise ValueError("Expected one active experiment matching the cycle report")
    experiment = active[0]
    rejected = len(experiment["rejected"])
    waiting = experiment["pending"] - rejected
    if waiting < 0:
        raise ValueError("Rejected settlements must be included in the unresolved total")

    snapshot = "Verified" if experiment["source_snapshot_verified"] else "Unverified"
    lines = [
        "### Paired forward forecasts",
        "",
        f"Active experiment: `{experiment_id}`",
        "",
        "| Measure | Count or status |",
        "| --- | --- |",
        f"| New pregame pairs this run | {report['new_pairs']} |",
        f"| Reused pregame pairs this run | {report['reused_pairs']} |",
        f"| Settled games in active experiment | {experiment['settled_games']} |",
        f"| Pending games in active experiment (excluding rejected settlements) | {waiting} |",
        f"| Rejected settlements in active experiment | {rejected} |",
        f"| Skipped entries this run | {len(report['skipped'])} |",
        f"| Frozen source snapshot | {snapshot} |",
        "",
        "| League with settled games | Settled games | Match days | Promotion review eligible |",
        "| --- | ---: | ---: | --- |",
    ]
    for league in experiment["leagues"]:
        paired = league["paired"]
        eligibility = "Yes" if league["promotion_review_eligible"] else "No"
        lines.append(
            f"| {league['league']} | {paired['games']} | {paired['day_blocks']} | {eligibility} |"
        )
    return "\n".join(lines) + "\n"


def run_and_compact(run, root=ROOT):
    """Run the cycle, then store the check it wrote as a difference from the one before."""
    from bbtahmin.check_delta import compact

    before = set((root / "checks").glob("*.json"))
    report = run(root)
    written = set((root / "checks").glob("*.json")) - before
    try:
        for path in written:
            compact(path, max(before, default=None), MAX_SHARE)
    except Exception as exc:  # The full check is already saved and stays valid.
        print(f"::warning::Shadow check kept in full: {type(exc).__name__}: {exc}")
    return report


def main():
    # The cycle's file hash is part of the frozen experiment identity. Keep
    # Actions presentation here so report changes preserve the active cohort.
    from scripts.run_shadow_cycle import run

    summary = render_summary(run_and_compact(run))
    print(summary, end="")
    if summary_path := os.getenv("GITHUB_STEP_SUMMARY"):
        with Path(summary_path).open("a", encoding="utf-8") as output:
            output.write(summary)


if __name__ == "__main__":
    main()
