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

    def by_day(rows, lines_of):
        lines, day = [], None
        for row in ordered(rows):
            start = local(row["start_utc"])
            if start.date() != day:
                day = start.date()
                lines += ["", f"## {date(start)} {WEEKDAYS[start.weekday()]}"]
            lines += ["", *lines_of(row, start)]
        return lines

    def pick_lines(row, start):
        text = _known(PICK_TEXTS, (row["market"], row["pick"]), "pick")
        text = text.format(home=team(row, "home"), away=team(row, "away"))
        apart = " · ayrı sayılır" if "registered_at_utc" in row else ""
        # The trailing backslash is a Markdown line break.
        return [f"**{start:%H:%M}** · {league(row['league'])} · {match(row)}\\",
                f"{text} · **{percent(row['model_probability'])}**{apart}"]

    picks = report["picks"]
    bands = [_band(row["model_probability"]) for row in picks]
    summary = [f"**{len(picks)} tahmin**"]
    for label, lower, upper in PROBABILITY_BANDS:
        summary.append(f"%{lower * 100:.0f}–{upper * 100:.0f}: {bands.count(label)}")
    if None in bands:
        summary.append(f"diğer: {bands.count(None)}")
    lines = ["# Günün tahmin listesi", "", f"Hazırlanma: {moment(report['generated_at_utc'])} (İstanbul)", "",
             " · ".join(summary), "",
             "Yüzdeler model olasılığıdır. Bahis tavsiyesi değildir; hiçbir sonuç garanti değildir."]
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
        lines += ["", f"Ek kural, {moment(group['registered_at_utc'])} (İstanbul) ve sonrasındaki maçlar için: "
                  f"{rules}. Ayrı sayılır."]
    stopped = [*report.get("suspended", []),
               *(row for group in report.get("groups", []) for row in group["suspended"])]
    for row in stopped:
        lines += ["", f"Durdurulan kural: {league(row['league'])} "
                  f"{_known(MARKET_TEXTS, row['market'], 'market')} (isabet düşük kaldı; yeni tahmin eklenmez)."]
    if picks:
        lines += by_day(picks, pick_lines)
    else:
        lines += ["", "Şu anda listelenecek tahmin yok."]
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


def run(root, output, now=None):
    import pandas as pd
    from bbtahmin.check_delta import CheckReader
    from bbtahmin.target_picks import LOOKS, build_list, list_markdown, load_policy, read_looks

    basketball, football = root / "data/basketball_ledger", root / "data/football_ledger"
    checks = sorted(basketball.glob("check_*.json"))
    football_report = football / "latest.json"
    policy = load_policy(root / "docs/kanit/target_picks/policy.json")
    report = build_list(
        policy,
        [_read(path) for path in sorted((basketball / "forecasts").glob("*.json"))],
        CheckReader().read(checks[-1]) if checks else None,
        [_read(path) for path in sorted((football / "forecasts").glob("*.json"))],
        _read(football_report) if football_report.exists() else None,
        now if now is not None else pd.Timestamp.now(tz="UTC"),
        read_looks(root / LOOKS, policy),
    )
    output.mkdir(parents=True, exist_ok=True)
    (output / "target_picks.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    (output / "target_picks.md").write_text(list_markdown(report), encoding="utf-8")
    (output / "target_picks.tr.md").write_text(turkish_or_notice(report), encoding="utf-8")
    return report


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root / "src"))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=root / "docs/kanit/live_scorecard")
    run(root, parser.parse_args().output)
