"""Write today's pick list from the frozen forecasts and the published policy."""

import argparse
import json
import sys
from pathlib import Path


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


MONTHS = ("Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim",
          "Kasım", "Aralık")
WEEKDAYS = ("Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar")
LEAGUE_NAMES = {
    "E": "EuroLeague", "KBL": "Kore KBL", "JP_B1": "Japonya B.PREMIER", "JP_B2": "Japonya B.ONE",
    "PBA_GOV": "Filipinler PBA", "ABA": "Adriyatik Ligi (ABA)", "ECW": "Kadınlar EuroCup",
    "FEC": "FIBA Europe Cup", "UKR": "Ukrayna Süper Ligi", "TR_BSL": "Basketbol Süper Ligi",
    "ARG_LNB": "Arjantin Basketbol Ligi", "NBA": "NBA",
    "EN1": "İngiltere Premier Lig", "EN2": "İngiltere Championship", "ES1": "İspanya La Liga",
    "IT1": "İtalya Serie A", "DE1": "Almanya Bundesliga", "FR1": "Fransa Ligue 1",
    "NL1": "Hollanda Eredivisie", "PT1": "Portekiz Ligi", "TR1": "Futbol Süper Lig", "BR1": "Brezilya Série A",
}
# Plain Turkish for every known (market, pick); {home} and {away} are team names.
PICK_TEXTS = {
    ("winner", "home"): "{home} kazanır", ("winner", "away"): "{away} kazanır",
    ("1x2", "home"): "{home} kazanır", ("1x2", "away"): "{away} kazanır", ("1x2", "draw"): "beraberlik",
    ("double_chance", "1X"): "{home} kaybetmez", ("double_chance", "X2"): "{away} kaybetmez",
    ("double_chance", "12"): "beraberlik olmaz",
    ("over_under_2.5", "over"): "2,5 gol üstü", ("over_under_2.5", "under"): "2,5 gol altı",
    ("both_teams_score", "yes"): "karşılıklı gol var", ("both_teams_score", "no"): "karşılıklı gol yok",
}
STATE_TEXTS = {"hit": "✅ tuttu", "miss": "❌ tutmadı", "pending": "⏳ sonuç bekliyor",
               "excluded": "➖ sayılmadı (sonuç doğrulanamadı ya da maç incelemede)"}
SECOND_LIST = "İkinci liste (%70–75)"
CORE_LIST = "Çekirdek liste"
# A football report older than this no longer confirms a fixture; same limit as check_freshness.py.
FOOTBALL_REPORT_HOURS = 36
MARKET_TEXTS = {"winner": "maç kazananı", "1x2": "maç sonucu", "double_chance": "çifte şans",
                "over_under_2.5": "2,5 gol alt/üst", "both_teams_score": "karşılıklı gol"}


def _known(table, key, kind):
    if key not in table:
        raise ValueError(f"No Turkish text for {kind} {key!r}")
    return table[key]


def turkish_markdown(report):
    """The pick list in Turkish for a phone screen, from the target_picks.json payload alone.

    Unknown leagues, markets, picks and impossible probabilities raise.
    """
    from bbtahmin.japan_names import english_name
    from bbtahmin.quality import timestamp
    from bbtahmin.target_picks import PROBABILITY_BANDS, _band

    def local(value):
        return timestamp(value).tz_convert("Europe/Istanbul")

    def date(value):
        return f"{value.day} {MONTHS[value.month - 1]}"

    def moment(value):
        value = local(value)
        return f"{date(value)} {value.year} {value:%H:%M}"

    def percent(value):
        if not 0 <= value <= 1:
            raise ValueError(f"Invalid probability {value!r}")
        # Rounded down, so a value is never overstated and only certainty reads %100.
        return f"%{int(value * 100 + 1e-7)}"

    def league(code):
        return _known(LEAGUE_NAMES, code, "league")

    def team(row, side):
        name = english_name(row[side]) if row["league"].startswith("JP_") else row[side]
        return "".join("\\" + c if c in "\\`*_[]<>|#~" else c for c in " ".join(str(name).split()))

    def match(row):
        return f"{team(row, 'home')} – {team(row, 'away')}"

    def ordered(rows):
        return sorted(rows, key=lambda row: (timestamp(row["start_utc"]), row["league"], row["event_id"]))

    def day_name(day):
        return f"{date(day)} {WEEKDAYS[day.weekday()]}"

    def by_day(rows, level="##", newest_first=False):
        days = {}
        for row in ordered(rows):
            days.setdefault(local(row["start_utc"]).date(), []).append(row)
        lines = []
        for day in sorted(days, reverse=newest_first):
            lines += ["", f"{level} {day_name(day)}{tally(days[day])}"]
            for row in days[day]:
                lines += ["", *pick_lines(row)]
        return lines

    def tally(rows):
        """Hits of the settled picks of one list; the first list leaves out rules that are counted apart."""
        done = [row["state"] == "hit" for row in rows if row.get("state") in ("hit", "miss")
                and ("registered_at_utc" not in row or "maximum_probability" in row)]
        return f" · {sum(done)}/{len(done)} tuttu" if done else ""

    def record(total):
        if not total["n"]:
            return "henüz sonuç yok"
        return f"{total['hits']}/{total['n']} tuttu ({percent(total['hits'] / total['n'])})"

    def pick_lines(row):
        start = local(row["start_utc"])
        text = _known(PICK_TEXTS, (row["market"], row["pick"]), "pick")
        text = text.format(home=team(row, "home"), away=team(row, "away"))
        apart = " · ayrı sayılır" if "registered_at_utc" in row and "maximum_probability" not in row else ""
        # The trailing backslash is a Markdown line break.
        star = " ★" if row.get("marked") else ""
        lines = [f"**{start:%H:%M}** · {league(row['league'])} · {match(row)}\\",
                 f"{text} · **{percent(row['model_probability'])}**{star}{apart}"]
        if "state" in row:
            score = "" if row["home_score"] is None else f" · {row['home_score']}–{row['away_score']}"
            lines[-1] += "\\"
            lines.append(f"{_known(STATE_TEXTS, row['state'], 'state')}{score}")
        return lines

    def core_lines(core, total):
        """The core tier: a second view of main list picks, so nothing below it changes."""
        lower, marked = percent(core["minimum_probability"]), percent(core["marked_probability"])
        lines = ["", f"## {CORE_LIST} ({lower} ve üzeri)"]
        if core["withdrawn"]:
            seen = core["withdrawn"]["total"]
            return [*lines, "", f"Geri çekildi: {seen['n']} sonuçta {record(seen)}, isabet beklenenin altında kaldı. "
                    "Yeni bir kayda kadar çekirdek tahmin gösterilmez. Ana liste aşağıda sürüyor."]
        past, start = core["record"]["core"]["confirm"], moment(core["registered_at_utc"])
        lines += ["", f"Ana listenin model olasılığı en az {lower} olan tahminleri; ★ en az {marked}. "
                  "Aynı tahminler aşağıdaki ana listede de yer alır, burada ayrıca sayılır.", "",
                  f"Geriye dönük ölçüm: son tamamlanan sezonda {record(past)}. Bu seviye sonuçlar görüldükten sonra "
                  "seçildi; gelecek için söz değildir."]
        if not core["in_force"]:
            lines += ["", f"Başlangıç: {start} (İstanbul). Daha önce başlayan maçlar bu bölüme girmez ve sayılmaz."]
        elif total:
            lines += ["", f"**{start} sonrasındaki maçlar: {record(total)}**"]
        return lines + (by_day(core["picks"], "###") if core["picks"] else ["", "Şu anda çekirdek tahmin yok."])

    # The second list has its own section below, so every count above it is the first list's.
    picks = [row for row in report["picks"] if "maximum_probability" not in row]
    second_picks = [row for row in report["picks"] if "maximum_probability" in row]
    bands = [_band(row["model_probability"]) for row in picks]
    summary = [f"**{len(picks)} tahmin**"]
    for label, lower, upper in PROBABILITY_BANDS:
        summary.append(f"%{lower * 100:.0f}–{upper * 100:.0f}: {bands.count(label)}")
    if None in bands:
        summary.append(f"diğer: {bands.count(None)}")
    lines = ["# Günün tahmin listesi", "", f"Hazırlanma: {moment(report['generated_at_utc'])} (İstanbul)", "",
             " · ".join(summary), "",
             "Yüzdeler model olasılığıdır. Bahis tavsiyesi değildir; hiçbir sonuç garanti değildir."]
    results = report.get("results")
    if results:
        lines += ["", f"**Listenin başından beri: {record(results['totals'][0])}**"]
        for total in results["totals"][1:]:
            if total["n"]:
                name = (SECOND_LIST if "maximum_probability" in total
                        else f"Ek kural ({moment(total['registered_at_utc'])} sonrası, ayrı)")
                lines += ["", f"{name}: {record(total)}"]
    elif "results" in report:
        lines += ["", "Biten maçların sonuçları bu kez hazırlanamadı. Sayılar için: [karne](scorecard.md)."]
    if "core" in report:
        lines += core_lines(report["core"], (results or {}).get("core"))
    # The day the list was written, not the day it is read, so the heading always carries its date.
    today = local(report["generated_at_utc"]).date()
    finished = [row for row in (results["picks"] if results else []) if "maximum_probability" not in row]
    second_finished = [row for row in (results["picks"] if results else []) if "maximum_probability" in row]
    current = [row for row in [*finished, *picks] if local(row["start_utc"]).date() == today]
    if picks or finished:
        lines += ["", f"## Bugün · {day_name(today)}{tally(current)}"]
        for row in ordered(current):
            lines += ["", *pick_lines(row)]
        if not current:
            lines += ["", "Bugün listede maç yok."]
    older = [row for row in finished if local(row["start_utc"]).date() != today]
    if older:
        lines += ["", f"## Son {results['days']} gün{tally(older)}", *by_day(older, "###", newest_first=True)]
    upcoming = [row for row in picks if local(row["start_utc"]).date() != today]
    if upcoming:
        lines += by_day(upcoming)
    elif not picks:
        lines += ["", "Şu anda listelenecek tahmin yok."]
    if second_picks or second_finished:
        lines += ["", f"## {SECOND_LIST}", "", "Ana listeden daha zayıf tahminler: geçmişte yaklaşık %73'ü tuttu. "
                  "Ana listenin isabetine katılmaz."]
        if second_picks:
            lines += by_day(second_picks, "###")
        if second_finished:
            lines += ["", f"### Biten maçlar{tally(second_finished)}",
                      *by_day(second_finished, "####", newest_first=True)]
    lines += ["", "---"]
    if not report["in_force"]:
        lines += ["", f"Liste başlangıcı: {moment(report['registered_at_utc'])} (İstanbul). "
                  "Daha önce başlayan maçlar listelenmez."]
    live = (report.get("record") or {}).get("live")
    if live and live["n"]:
        lines += ["", f"Canlı kayıt (liste öncesi, geriye dönük): {live['hits']}/{live['n']} tuttu "
                  f"({percent(live['hit_rate'])}). Güncel sonuçlar: [karne](scorecard.md)."]
    else:
        lines += ["", "Canlı sonuçlar: [karne](scorecard.md)."]
    for group in report.get("groups", []):
        rules = ", ".join(f"{league(row['league'])} {_known(MARKET_TEXTS, row['market'], 'market')}"
                          for row in group["rules"])
        name = SECOND_LIST if "maximum_probability" in group else "Ek kural"
        lines += ["", f"{name}, {moment(group['registered_at_utc'])} (İstanbul) ve sonrasındaki maçlar için: "
                  f"{rules}. Ayrı sayılır."]
    stopped = [*report.get("suspended", []),
               *(row for group in report.get("groups", []) for row in group["suspended"])]
    for row in stopped:
        lines += ["", f"Durdurulan kural: {league(row['league'])} "
                  f"{_known(MARKET_TEXTS, row['market'], 'market')} (isabet düşük kaldı; yeni tahmin eklenmez)."]
    if report["withheld"]:
        lines += ["", "---", "", f"**Bekletilen: {len(report['withheld'])} maç.** Kurala uyuyorlar, ama son "
                  "program kontrolü maçı doğrulayamadı (ertelenmiş, saati değişmiş ya da kontrol eskimiş olabilir). "
                  "Bu yüzden tahmin listede değil.", ""]
        for row in ordered(report["withheld"]):
            start = local(row["start_utc"])
            lines.append(f"- {date(start)} {start:%H:%M} · {league(row['league'])} · {match(row)}")
    return "\n".join(lines + [""])


def turkish_or_notice(report):
    """The Turkish view, or a short notice when it cannot be written: the main list must not wait for a translation."""
    try:
        return turkish_markdown(report)
    except (KeyError, TypeError, ValueError) as error:
        print(f"::warning::Turkish pick list not written: {error}")
        return ("# Günün tahmin listesi\n\nTürkçe liste bu kez hazırlanamadı. "
                "Güncel liste: [İngilizce liste](target_picks.md).\n")


def results_or_none(root, policy, now, looks):
    """Finished picks from the scorecard's own inputs, or None: the list must not wait for its results."""
    from bbtahmin.live_scorecard import settled_games
    from bbtahmin.target_picks import list_results
    from scripts.live_scorecard import load_inputs

    try:
        inputs = load_inputs(root)
        return list_results(policy, settled_games(*inputs[:5]), inputs[0], inputs[2], inputs[3], now, looks)
    except Exception as error:  # Reported here, and the page says so.
        print(f"::warning::Pick list results not written: {type(error).__name__}: {error}")
        return None


def run(root, output, now=None):
    import pandas as pd
    from bbtahmin.check_delta import CheckReader
    from bbtahmin.quality import timestamp
    from bbtahmin.target_picks import LOOKS, build_list, list_markdown, load_policy, read_looks

    basketball, football = root / "data/basketball_ledger", root / "data/football_ledger"
    checks = sorted(basketball.glob("check_*.json"))
    football_report = football / "latest.json"
    policy = load_policy(root / "docs/kanit/target_picks/policy.json")
    now = timestamp(now if now is not None else pd.Timestamp.now(tz="UTC"))
    looks = read_looks(root / LOOKS, policy)
    football_check = _read(football_report) if football_report.exists() else None
    if football_check and now - timestamp(football_check["checked_at_utc"]) > pd.Timedelta(hours=FOOTBALL_REPORT_HOURS):
        football_check = None  # The football step has been failing; its picks are withheld, basketball goes on.
    report = build_list(
        policy,
        [_read(path) for path in sorted((basketball / "forecasts").glob("*.json"))],
        CheckReader().read(checks[-1]) if checks else None,
        [_read(path) for path in sorted((football / "forecasts").glob("*.json"))],
        football_check, now, looks,
    )
    report["results"] = results_or_none(root, policy, now, looks)
    output.mkdir(parents=True, exist_ok=True)
    (output / "target_picks.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    (output / "target_picks.md").write_text(list_markdown(report), encoding="utf-8")
    (output / "target_picks.tr.md").write_text(turkish_or_notice(report), encoding="utf-8")
    return report


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    sys.path[:0] = [str(root), str(root / "src")]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=root / "docs/kanit/live_scorecard")
    run(root, parser.parse_args().output)
