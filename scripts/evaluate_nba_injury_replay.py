"""Replay the NBA missing-player feature with injury reports captured before tipoff.

PROTOCOL (written after measuring report coverage, before computing any 2026-27 outcome)

Question: with only information captured before tipoff, does the existing feature in
bbtahmin.eksik_ozellik help on finished 2026-27 NBA games?

Games: finished 2026-27 games with at least one report row for the matchup and New York game
    date, published <= captured < scheduled tipoff, at most 48 hours old. The latest such report
    is used. Other games are listed as uncovered and are not scored.
Absent at prediction: players listed Out. Doubtful, Questionable, Probable and Available are
    treated as playing. A team with no row in the report has no known absence; it cannot be told
    apart from a team that had not submitted yet.
Feature: eksik_ozellikleri with its constants unchanged (12 minutes, alpha 0.2), including its
    rule that a reported player with no game this season keeps his last known value.
Model: the production NBA choice, the score model (Ridge margin, normal CDF), with the stored
    2026-27 Elo and form parameters. Train on seasons before 2025-26, choose the penalty and
    column set and measure residual spread on 2025-26, refit on both. 2026-27 trains nothing.
History: results and minutes from earlier UTC days only, for every arm. The published archive
    stopped on 2026-10-21, so these are not the probabilities production issued.
Arms, on identical games:
    base    no missing-player columns
    report  absences from the report
    oracle  absences from the actual participant list; LEAKY, an upper reference only
    report and oracle share one fitted model, trained on actual absences. That mismatch is part
    of what is tested.
Metrics: correct picks, accuracy, log loss, Brier (two-class sum), changed picks, paired 95%
    intervals from 5,000 resamples of New York game days.
Primary comparison: report minus base log loss. An interval that includes zero is not an
    improvement. Lead time (<=6 h, >6 h) and both-teams-listed splits are descriptive only.
Agreement: among players who averaged at least 12 minutes before the game, precision and recall
    of Out against not appearing in the game.
Exclusions: none beyond missing reports. There is no search over constants, statuses or models.

Research only. Downloads stay in the ignored data/raw cache; no production default changes.
"""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import unicodedata

import numpy as np
import pandas as pd
from scipy.stats import norm

from bbtahmin.eksik_ozellik import (ALPHA, DUZENLI_DK, EKSIK_FEATURES, _anahtar,
                                    eksik_ozellikleri, rapor_eslestir)
from bbtahmin.experiment_metrics import metrics, paired
from bbtahmin.model import regression
from bbtahmin.ozellik import FEATURES, build_features, select_columns
from bbtahmin.player_context import injuries_asof
from bbtahmin.tahmin import en_iyi_model, parametreler

SEASON, VALIDATION = "2026-27", "2025-26"
REPORTS = Path("data/observations/injuries")
OUTPUT = Path("docs/kanit/improvement/basketball/nba-injury-replay.json")
REPLICATES = 5000
FRESH_HOURS = 6
SUFFIXES = ("jr", "sr", "ii", "iii", "iv")
# Report spelling -> archive spelling, for names no general rule can join.
ALIASES = {"christophercenacjr": "chriscenacjr"}


def name_key(name):
    """Letters and digits only, without accents: 'Dončić' and 'Doncic' must agree."""
    text = unicodedata.normalize("NFKD", str(name))
    return _anahtar("".join(c for c in text if not unicodedata.combining(c)))


def _bare(key):
    for suffix in SUFFIXES:
        if key.endswith(suffix):
            return key[: -len(suffix)]
    return key


def name_index(players):
    """Exact folded names, plus suffix-free names that identify a single player."""
    pairs = players[["oyuncu_id", "ad"]].drop_duplicates()
    exact, bare = defaultdict(set), defaultdict(set)
    for player, name in pairs.itertuples(index=False):
        key = name_key(name)
        exact[key].add(player)
        bare[_bare(key)].add(player)
    return exact, bare


def find_player(keys, index):
    """One player id, or None when a name is unknown or ambiguous."""
    exact, bare = index
    for table, change in ((exact, str), (bare, _bare)):
        for key in keys:
            found = table.get(change(ALIASES.get(key, key)), ())
            if len(found) == 1:
                return next(iter(found))
            if found:
                return None
    return None


def report_player(name, index):
    """'Doncic,Luka' -> id. Family-name-first archive entries are tried second."""
    family, _, given = name.partition(",")
    return find_player([name_key(given + family), name_key(family + given)], index)


def pregame_report(reports, game):
    """Latest report for this game captured strictly before the scheduled tipoff."""
    tip = pd.Timestamp(game.tarih_utc)
    return injuries_asof(reports, game.dep, game.ev, tip, tip - pd.Timedelta(microseconds=1))


def listed(rows, team, index, status="Out"):
    """(matched ids, unmatched names) for one team and status."""
    names = [r["oyuncu"] for r in rows if r["takim"] == team and r["durum"] == status]
    ids = {name: report_player(name, index) for name in names}
    return {i for i in ids.values() if i is not None}, sorted(n for n, i in ids.items() if i is None)


def roster_state(games, players, wanted):
    """Minutes known before each wanted game: {game: {team: (this season, last known)}}.

    Mirrors the minute state inside eksik_ozellikleri, which returns only team sums. main()
    checks that both give the same totals.
    """
    played = defaultdict(dict)
    for r in players.itertuples(index=False):
        if r.dakika and r.dakika > 0:
            played[(r.mac_id, r.rol)][r.oyuncu_id] = float(r.dakika)
    squad, season, last_team, last_known, result = defaultdict(dict), {}, {}, {}, {}
    ordered = games.sort_values(["tarih_utc", "mac_id"])
    for _, day in ordered.groupby(ordered.tarih_utc.dt.floor("D")):
        for game in day.itertuples(index=False):
            for team in (game.ev, game.dep):
                if season.get(team) != game.sezon:
                    squad[team], season[team] = {}, game.sezon
            if game.mac_id in wanted:
                known = {p: v[0] for p, v in last_known.items()}
                result[game.mac_id] = {t: ({p: v[0] for p, v in squad[t].items()}, known)
                                       for t in (game.ev, game.dep)}
        for game in day.itertuples(index=False):
            for team, role in ((game.ev, "ev"), (game.dep, "dep")):
                present = played.get((game.mac_id, role), {})
                if not present:
                    continue
                for player, minutes in squad[team].items():
                    if player not in present:
                        minutes[0] *= 1 - ALPHA
                for player, value in present.items():
                    old = last_team.get(player)
                    if old and old != team:
                        squad[old].pop(player, None)
                    last_team[player] = team
                    if player in squad[team]:
                        squad[team][player][0] += ALPHA * (value - squad[team][player][0])
                    else:
                        squad[team][player] = [value]
                    last_known[player] = squad[team][player]
    return result


def current_games():
    from bbtahmin.veri.http import CachedHTTP
    from bbtahmin.veri.nba_bref import collect
    rows, status = collect(CachedHTTP(), int(SEASON[:4]))
    if status["partial"]:
        raise ValueError(f"Incomplete schedule: {status['errors']}")
    games = pd.DataFrame(rows)
    games["tarih_utc"] = pd.to_datetime(games.tarih_utc, utc=True)
    games["tarafsiz_saha"] = False  # production queries make the same assumption
    return games


def current_players(games, archive):
    """This season's minutes from the existing box-score release, on archive player ids."""
    from bbtahmin.veri.nba_kutu import _indir, mac_kimligi
    box = _indir("espn_nba_player_boxscores", "player_box", int(SEASON[:4]) + 1)
    box = box[box.season_type.isin([2, 3])]
    home = np.where(box.home_away == "home", box.team_abbreviation, box.opponent_team_abbreviation)
    box = box.assign(mac_id=[mac_kimligi(d, h) for d, h in zip(box.game_date, home)],
                     rol=np.where(box.home_away == "home", "ev", "dep"),
                     dakika=pd.to_numeric(box.minutes, errors="coerce"),
                     pm=pd.to_numeric(box.plus_minus, errors="coerce"))
    scores = {(r.mac_id, r.rol): int(r.team_score) for r in box.itertuples()}
    for game in games.itertuples():
        if (scores.get((game.mac_id, "ev")), scores.get((game.mac_id, "dep"))) != (game.ev_skor, game.dep_skor):
            raise ValueError(f"Player source and schedule disagree on {game.mac_id}")
    box = box[(box.dakika > 0) & box.mac_id.isin(games.mac_id)]
    if box.pm.isna().any() or box.duplicated(["mac_id", "athlete_id"]).any():
        raise ValueError("Incomplete or duplicate player rows")
    index = name_index(archive)
    ids = {}
    for athlete, name in box[["athlete_id", "athlete_display_name"]].drop_duplicates().itertuples(index=False):
        found = find_player([name_key(name)], index)
        ids[athlete] = -int(athlete) if found is None else found  # negative: new to the archive
    if len(set(ids.values())) != len(ids):
        raise ValueError("Two players share one archive id")
    table = box.assign(oyuncu_id=box.athlete_id.map(ids), ad=box.athlete_display_name)
    return table[["mac_id", "rol", "oyuncu_id", "ad", "dakika", "pm"]], sum(i < 0 for i in ids.values())


def load():
    archive = pd.read_parquet("data/maclar.parquet")
    archive = archive[(archive.lig == "NBA") & (archive.sezon < SEASON)
                      & (archive.ev_skor > 0) & (archive.dep_skor > 0)]
    old = pd.read_parquet("data/nba_oyuncu_mac.parquet")
    old = old[old.mac_id.isin(archive.mac_id)]
    current = current_games()
    new, unknown = current_players(current, old)
    games = pd.concat([archive.drop(columns=["ev_iy", "dep_iy"]),
                       current.drop(columns=["ev_iy", "dep_iy"])], ignore_index=True)
    games["tarih_utc"] = pd.to_datetime(games.tarih_utc, utc=True)
    games = games.sort_values(["tarih_utc", "mac_id"]).reset_index(drop=True)
    if games.mac_id.duplicated().any():
        raise ValueError("Duplicate games")
    return games, pd.concat([old, new], ignore_index=True), unknown


def cover(games, reports, index):
    """Report facts per game, without looking at scores or participants."""
    covered, uncovered = {}, []
    for game in games[games.sezon == SEASON].itertuples(index=False):
        report = pregame_report(reports, game)
        if not report["known"]:
            uncovered.append(game.mac_id)
            continue
        rows, tip = report["players"], pd.Timestamp(game.tarih_utc)
        out = {team: listed(rows, team, index) for team in (game.ev, game.dep)}
        covered[game.mac_id] = dict(
            rows=rows, absent={t: v[0] for t, v in out.items()},
            unmatched=sorted(n for v in out.values() for n in v[1]),
            lead=(tip - pd.Timestamp(report["captured_at_utc"])).total_seconds() / 3600,
            both={r["takim"] for r in rows} >= {game.ev, game.dep},
            day=tip.tz_convert("America/New_York").strftime("%Y-%m-%d"))
    return covered, uncovered


def describe(covered, uncovered):
    lead = np.array([c["lead"] for c in covered.values()])
    quantiles = np.quantile(lead, [0, .1, .25, .5, .75, .9, 1])
    return dict(finished_games=len(covered) + len(uncovered), covered=len(covered),
                lead_hours=dict(zip(("min", "p10", "p25", "median", "p75", "p90", "max"), map(float, quantiles))),
                lead_at_most_6h=int((lead <= FRESH_HOURS).sum()),
                games_with_a_team_missing_from_report=sum(not c["both"] for c in covered.values()),
                unmatched_out_names=sorted({n for c in covered.values() for n in c["unmatched"]}),
                uncovered=uncovered)


def agreement(games, players, covered, state, index):
    present = players[players.dakika > 0].groupby(["mac_id", "rol"]).oyuncu_id.agg(set).to_dict()
    rows, fallback = [], []
    for game in games[games.mac_id.isin(covered)].itertuples(index=False):
        fact = covered[game.mac_id]
        for team, role in ((game.ev, "ev"), (game.dep, "dep")):
            squad, known = state[game.mac_id][team]
            status = {report_player(r["oyuncu"], index): r["durum"] for r in fact["rows"] if r["takim"] == team}
            rows += [dict(lead=fact["lead"], status=status.get(p, "Not listed"),
                          absent=p not in present[(game.mac_id, role)])
                     for p, minutes in squad.items() if minutes >= DUZENLI_DK]
            fallback += [known[p] for p in fact["absent"][team] if p not in squad and known.get(p, 0) >= DUZENLI_DK]
    table = pd.DataFrame(rows)

    def rates(part):
        out, absent = part.status == "Out", part.absent
        hit = int((out & absent).sum())
        return dict(player_games=len(part), out=int(out.sum()), absent=int(absent.sum()), both=hit,
                    precision=hit / int(out.sum()), recall=hit / int(absent.sum()))
    by_status = table.groupby("status").absent.agg(["size", "mean"])
    return dict(all=rates(table), lead_at_most_6h=rates(table[table.lead <= FRESH_HOURS]),
                lead_over_6h=rates(table[table.lead > FRESH_HOURS]),
                absent_rate_by_status={s: dict(player_games=int(r["size"]), absent_rate=float(r["mean"]))
                                       for s, r in by_status.iterrows()},
                out_without_a_game_this_season=dict(player_games=len(fallback),
                                                    mean_carried_minutes=float(np.mean(fallback)) if fallback else None))


def fit(x, margin, train, validation, test, columns):
    columns = select_columns(x, margin, train, validation, columns)
    prediction, details = regression(x, margin, train, validation, test, columns)
    return norm.cdf(prediction / max(details["residual_sigma"], 1e-6)), dict(
        columns=columns, alpha=details["alpha"], residual_sigma=details["residual_sigma"])


def predict(games, players, covered):
    """Home-win probability per arm for covered games, in games order."""
    if en_iyi_model("NBA", sezon=SEASON) != "skor":
        raise ValueError("Production NBA model changed; the protocol names the score model")
    elo, alpha = parametreler("NBA", sezon=SEASON)
    x = build_features(games, k=elo["k"], advantage=elo["home_advantage"], shrink=elo["shrink"],
                       alpha=alpha, mov=True).reset_index(drop=True)
    if not x.mac_id.equals(games.mac_id):
        raise ValueError("Feature order differs from game order")
    margin = (games.ev_skor - games.dep_skor).to_numpy(float)
    train = (games.sezon < VALIDATION).to_numpy()
    validation = (games.sezon == VALIDATION).to_numpy()
    test = games.mac_id.isin(covered).to_numpy()
    absent = {game: fact["absent"] for game, fact in covered.items()}
    frames = dict(base=(x, FEATURES))
    for arm, query in (("report", absent), ("oracle", None)):
        extra = eksik_ozellikleri(games, players, query)[EKSIK_FEATURES]
        frames[arm] = (pd.concat([x, extra], axis=1), [*FEATURES, *EKSIK_FEATURES])
    if not frames["report"][0][~test].equals(frames["oracle"][0][~test]):
        raise ValueError("Report rows changed training features")
    probabilities, details = {}, {}
    for arm, (frame, columns) in frames.items():
        probabilities[arm], details[arm] = fit(frame, margin, train, validation, test, list(columns))
    if details["report"] != details["oracle"]:
        raise ValueError("Report and oracle arms must share one model")
    sums = {arm: frames[arm][0].loc[test, "eksik_dk_top"].to_numpy() for arm in ("report", "oracle")}
    return probabilities, details, sums


def check_state(games, players, covered, state, sums):
    present = players[players.dakika > 0].groupby(["mac_id", "rol"]).oyuncu_id.agg(set).to_dict()
    expected = {"report": [], "oracle": []}
    for game in games[games.mac_id.isin(covered)].itertuples(index=False):
        report = oracle = 0.
        for team, role in ((game.ev, "ev"), (game.dep, "dep")):
            squad, known = state[game.mac_id][team]
            oracle += sum(m for p, m in squad.items()
                          if m >= DUZENLI_DK and p not in present[(game.mac_id, role)])
            minutes = (squad.get(p, known.get(p, 0)) for p in covered[game.mac_id]["absent"][team])
            report += sum(m for m in minutes if m >= DUZENLI_DK)
        expected["report"].append(report / 48)
        expected["oracle"].append(oracle / 48)
    for arm in expected:
        if not np.allclose(expected[arm], sums[arm]):
            raise ValueError(f"Roster state differs from the feature module: {arm}")


def score(scored, probabilities, covered, keep):
    """Metrics for one subset of the common cohort."""
    rows = [dict(event_id=g.mac_id, day=covered[g.mac_id]["day"], y=int(g.ev_skor > g.dep_skor), variant=arm,
                 p=[1 - float(p[i]), float(p[i])])
            for arm, p in probabilities.items() for i, g in enumerate(scored.itertuples(index=False)) if keep[i]]
    y = (scored.ev_skor > scored.dep_skor).to_numpy(int)[keep]
    result = dict(arms={}, comparisons={})
    for arm, p in probabilities.items():
        stats = metrics(y, np.column_stack((1 - p[keep], p[keep])))["all"]
        result["arms"][arm] = dict(stats, correct=int(((p[keep] > .5) == y).sum()))
    for reference, candidate in (("base", "report"), ("base", "oracle"), ("oracle", "report")):
        test = paired(rows, reference, candidate, replicates=REPLICATES)
        a, b = probabilities[reference][keep] > .5, probabilities[candidate][keep] > .5
        result["comparisons"][f"{candidate}_minus_{reference}"] = dict(
            changes=test["changes"], day_blocks=test["day_blocks"], changed_picks=int((a != b).sum()),
            changed_picks_candidate_correct=int(((a != b) & (b == y)).sum()))
    return result


def digest(paths):
    result = hashlib.sha256()
    for path in sorted(paths):
        result.update(path.name.encode() + path.read_bytes())
    return result.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--coverage-only", action="store_true", help="stop before any outcome is used")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    paths = sorted(REPORTS.glob("*.json"))
    reports = [json.loads(p.read_text(encoding="utf8")) for p in paths]
    games, players, unknown = load()
    index = name_index(players)
    covered, uncovered = cover(games, reports, index)
    result = dict(season=SEASON, reports=len(paths), coverage=describe(covered, uncovered),
                  players_new_to_archive=unknown)
    rows = pd.DataFrame([r for c in covered.values() for r in c["rows"]])
    archive = pd.read_parquet("data/nba_oyuncu_mac.parquet").drop_duplicates(["oyuncu_id", "ad"])
    _, missed = rapor_eslestir(rows.drop_duplicates(["takim", "oyuncu", "durum"]), archive, sorted(rows.takim.unique()))
    known = name_index(archive)
    result["names_missed_by_current_helper"] = sorted({n for n in missed if report_player(n, known) is not None})
    if args.coverage_only:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return
    state = roster_state(games, players, set(covered))
    probabilities, details, sums = predict(games, players, covered)
    check_state(games, players, covered, state, sums)
    scored = games[games.mac_id.isin(covered)]
    lead = np.array([covered[g]["lead"] for g in scored.mac_id])
    both = np.array([covered[g]["both"] for g in scored.mac_id])
    result.update(
        agreement=agreement(games, players, covered, state, index), models=details,
        primary=score(scored, probabilities, covered, np.ones(len(scored), bool)),
        descriptive=dict(lead_at_most_6h=score(scored, probabilities, covered, lead <= FRESH_HOURS),
                         lead_over_6h=score(scored, probabilities, covered, lead > FRESH_HOURS),
                         both_teams_listed=score(scored, probabilities, covered, both)),
        bootstrap=dict(replicates=REPLICATES, block="New York game day"),
        inputs=dict(reports_sha256=digest(paths), games_sha256=digest([Path("data/maclar.parquet")]),
                    players_sha256=digest([Path("data/nba_oyuncu_mac.parquet")]),
                    current_player_box_sha256=digest([Path("data/raw/espn/player_box_2027.parquet")]),
                    current_games_sha256=hashlib.sha256(
                        games[games.sezon == SEASON][["mac_id", "tarih_utc", "ev", "dep", "ev_skor", "dep_skor"]]
                        .to_csv(index=False).encode()).hexdigest()),
        note="Oracle uses the actual participant list and is leaky. Research only; production is unchanged.")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
    print(json.dumps({k: result[k] for k in ("coverage", "agreement", "models", "primary")}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
