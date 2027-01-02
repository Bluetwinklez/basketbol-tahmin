"""Sealed storage of the US college archive, and the budget of API calls.

Pull requests from forks can restore an Actions cache of this public repository, so only what seal()
returns may be written to a cached folder. The plain archive exists in memory only. Messages carry
fixed words and counts.
"""
import io
import json
import os
import re
import zipfile
from dataclasses import asdict, dataclass

import pandas as pd
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.hashes import SHA256
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from .veri import ncaa

MAGIC, NONCE, TAG = b"BBNCAA1\n", 12, 16
INFO = b"bbtahmin-ncaa-archive-v1"
# The ciphertext is public, so a key that could be guessed offline is refused.
MIN_KEY = 32
COLUMNS = ["mac_id", "lig", "sezon", "tarih_utc", "ev", "dep", "ev_skor", "dep_skor", "tarafsiz_saha"]

MONTH_LIMIT, REBUILD_LIMIT = 950, 900
REBUILD_EVERY = pd.Timedelta(days=7)
MONTH = re.compile(r"20\d\d-(0[1-9]|1[0-2])")


class StoreError(ValueError):
    """A failure whose message is safe to print in a public log."""


class Refused(StoreError):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def _cipher(key):
    key = (key or "").strip()
    if len(key) < MIN_KEY:
        raise StoreError("CBBD_API_KEY is missing or too short to seal with")
    return AESGCM(HKDF(algorithm=SHA256(), length=32, salt=None, info=INFO).derive(key.encode()))


def seal(raw, key, name="archive"):
    nonce = os.urandom(NONCE)
    return MAGIC + nonce + _cipher(key).encrypt(nonce, raw, MAGIC + name.encode())


def open_(blob, key, name="archive"):
    cipher, start = _cipher(key), len(MAGIC) + NONCE
    if blob.startswith(MAGIC) and len(blob) >= start + TAG:
        try:
            return cipher.decrypt(blob[len(MAGIC):start], blob[start:], MAGIC + name.encode())
        except InvalidTag:
            pass
    raise StoreError(f"The sealed {name} cannot be opened")


def pack(archive):
    table, out = io.BytesIO(), io.BytesIO()
    archive.games[COLUMNS].to_parquet(table, index=False)
    facts = dict(updated=archive.updated.isoformat(), teams=archive.teams, waiting=archive.waiting,
                 outsiders=archive.outsiders)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as file:
        file.writestr("games.parquet", table.getvalue())
        file.writestr("facts.json", json.dumps(facts))
    return out.getvalue()


def defect(archive):
    games, seen = archive.games, set()
    if list(games.columns) != COLUMNS or games.isna().any().any() or not games.mac_id.is_unique:
        return "columns"
    if not ((games.ev_skor > 0) & (games.dep_skor > 0) & (games.ev_skor != games.dep_skor)).all():
        return "scores"
    for season, rows in archive.teams.items():
        ncaa.division_one(rows, season)
    if set(games.sezon) - {ncaa.label(season) for season in archive.teams} or archive.updated.utcoffset() is None:
        return "seasons"
    if any(type(row["id"]) is not int for rows in archive.outsiders.values() for row in rows):
        return "other teams"
    if any(ncaa.structure_defect(row, row.get("season"), seen) for row in archive.waiting):
        return "waiting games"
    return None


def unpack(raw):
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as file:
            games = pd.read_parquet(io.BytesIO(file.read("games.parquet")))
            facts = json.loads(file.read("facts.json"))
        games["tarih_utc"] = games.tarih_utc.dt.tz_convert("UTC").dt.as_unit("ns")
        archive = ncaa.Archive(games, {int(season): rows for season, rows in facts["teams"].items()},
                               facts["waiting"], pd.Timestamp(facts["updated"]),
                               {int(season): rows for season, rows in facts.get("outsiders", {}).items()})
        problem = defect(archive)
    except Exception:  # Its message could quote a row.
        problem = "format"
    if problem:
        raise StoreError(f"The archive is damaged: {problem}")
    return archive


def save_archive(path, archive, key):
    blob = seal(pack(archive), key)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(blob)


def load_archive(path, key):
    return unpack(open_(path.read_bytes(), key))


@dataclass
class Budget:
    """Calls of one calendar month (UTC), counted before they are made and never given back."""
    month: str
    calls: int
    last_rebuild_utc: str | None

    @classmethod
    def parse(cls, text, now):
        try:
            value = json.loads(text)
            budget = cls(**value)
            last = budget.last_rebuild
            budget.last_rebuild_utc = last and last.isoformat()
            good = (MONTH.fullmatch(budget.month) and budget.month <= now.strftime("%Y-%m")
                    and type(budget.calls) is int and 0 <= budget.calls <= 10_000
                    and (last is None or last <= now + pd.Timedelta(hours=1)))
        except (TypeError, ValueError):
            good = False
        if not good:
            raise StoreError("A call budget is malformed")
        return budget

    @property
    def last_rebuild(self):
        return None if self.last_rebuild_utc is None else pd.Timestamp(self.last_rebuild_utc)

    def text(self):
        return json.dumps(asdict(self), indent=2) + "\n"

    def reserve(self, calls, now, rebuild=False):
        """Add the calls before the first request, or refuse."""
        if rebuild:
            if self.calls + calls > REBUILD_LIMIT:
                raise Refused("refused_month", f"Rebuild refused: {self.calls} calls this month")
            if self.last_rebuild is not None and now - self.last_rebuild < REBUILD_EVERY:
                raise Refused("refused_recent_rebuild", "Rebuild refused: the last one is under 7 days old")
            self.last_rebuild_utc = now.isoformat()
        elif self.calls >= MONTH_LIMIT:
            raise Refused("refused_month", f"Update refused: {self.calls} calls this month")
        self.calls += calls


def merge_budgets(copies):
    """Copies of one history of counts: the newest month, its highest count and the latest rebuild."""
    month = max(copy.month for copy in copies)
    last = max((copy for copy in copies if copy.last_rebuild is not None), key=lambda copy: copy.last_rebuild,
               default=None)
    return Budget(month, max(copy.calls for copy in copies if copy.month == month), last and last.last_rebuild_utc)


def load_budget(plain, sealed, key, now):
    """The count from the repository and from the sealed copy; refused when neither can be read.

    The sealed copy holds reservations whose refresh run never reached the repository.
    """
    copies, lost = [], 0
    for path, read in ((plain, lambda raw: raw), (sealed, lambda raw: open_(raw, key, "budget"))):
        if path.is_file():
            try:
                copies.append(Budget.parse(read(path.read_bytes()), now))
            except StoreError:
                lost += 1
    if not copies:
        raise StoreError("No readable call budget; restore data/ncaa_ledger/budget.json")
    budget, month = merge_budgets(copies), now.strftime("%Y-%m")
    return (budget if budget.month == month else Budget(month, 0, budget.last_rebuild_utc)), lost
