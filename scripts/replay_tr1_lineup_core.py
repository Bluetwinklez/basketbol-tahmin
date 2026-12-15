"""Compare two starting-XI selectors on an archived fixed TFF round."""
import argparse
from collections import defaultdict
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import re

if __package__:
    from .normalize_tff_lineup import MatchFields
else:
    from normalize_tff_lineup import MatchFields

MATCH = re.compile(r'<a href="Default.aspx\?pageId=29&macId=(\d+)" id="[^"]*'
                   r'_dtlHaftaninMaclari_ctl\d+_A3">')


def read_fixture(raw):
    p = MatchFields()
    p.feed(raw.decode("windows-1254"))
    p.close()
    league = p.label("_dtMacBilgisi_lblOrganizasyonAdi")
    if "Süper Lig" not in league or not all(
        p.label("_dtMacBilgisi_" + k).isdecimal() for k in ("lblTakim1Skor", "Label12")
    ):
        raise ValueError("Not a completed Süper Lig fixture")
    start = datetime.strptime(p.label("_dtMacBilgisi_lblTarih"), "%d.%m.%Y - %H:%M")
    teams = [p.label(f"_dtMacBilgisi_lnkTakim{i}") for i in (1, 2)]
    xis = [frozenset(p.roster(i, "Kadrolar")) for i in (1, 2)]
    if len(set(teams)) != 2 or any(len(x) != 11 for x in xis) or xis[0] & xis[1]:
        raise ValueError("Unusable lineup or ordered teams")
    return start, teams, xis


def expected(history):
    if len(history) != 3 or any(len(x) != 11 for x in history):
        raise ValueError("Need exactly three complete prior XIs")
    pool = set.union(*(set(x) for x in history))

    def rank(p):
        mask = tuple(p in roster for roster in reversed(history))
        return (-sum(mask), *[-int(x) for x in mask], int(p))

    return frozenset(sorted(pool, key=rank)[:11])


def run(directory):
    teams = defaultdict(dict)
    hashes = {}
    seen = set()
    for week in range(12, 16):
        board = directory / f"w{week}.html"
        raw = board.read_bytes()
        ids = MATCH.findall(raw.decode("windows-1254"))
        if len(ids) != 9 or len(set(ids)) != 9 or set(ids) & seen:
            raise ValueError("Incomplete, repeated or overlapping rounds")
        seen.update(ids)
        hashes[board.name] = sha256(raw).hexdigest()
        for id_ in ids:
            match = directory / f"{id_}.html"
            raw = match.read_bytes()
            hashes[match.name] = sha256(raw).hexdigest()
            stamp, names, xis = read_fixture(raw)
            for name, xi in zip(names, xis, strict=True):
                if week in teams[name]:
                    raise ValueError("Duplicate club in round")
                teams[name][week] = (stamp, id_, xi)
    if len(teams) != 18 or any(set(rows) != {12, 13, 14, 15} for rows in teams.values()):
        raise ValueError("Require all 18 clubs with all four matches")
    matches = []
    for team, rows in sorted(teams.items()):
        ordered = [rows[week] for week in range(12, 16)]
        if any(a[0] >= b[0] for a, b in zip(ordered, ordered[1:], strict=False)):
            raise ValueError("Target and prior matches are not chronological")
        priors = [item[2] for item in ordered[:3]]
        last, alternative, target = priors[-1], expected(priors), ordered[3][2]
        matches.append(dict(team=team, fixture=ordered[3][1], last_xi=len(last & target),
                            frequent_xi=len(alternative & target), replaced=len(last - alternative)))
    return dict(spec="tr1-lineup-core-replay-v1", evidence_kind="postmatch_reconstruction",
                training_rounds=[12, 13, 14], target_round=15, sides=len(matches),
                slots=11*len(matches), last=sum(r["last_xi"] for r in matches),
                frequent=sum(r["frequent_xi"] for r in matches), matches=matches,
                source_hashes=hashes, outcome_accuracy_measured=False)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    args = cli.parse_args()
    print(json.dumps(run(args.directory), ensure_ascii=False, indent=2))
