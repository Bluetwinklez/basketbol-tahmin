"""The hash-pinned lock must agree with the hand-edited requirement pins."""

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
PIN = re.compile(r"^([A-Za-z0-9_.-]+)==([^\s;\\]+)")


def _pins(name):
    pins = {}
    for line in (ROOT / name).read_text(encoding="utf-8").splitlines():
        match = PIN.match(line.split("#", 1)[0].strip())
        if match:
            pins[match.group(1).lower().replace("_", "-")] = match.group(2)
    return pins


def test_lock_pins_every_direct_requirement_at_the_same_version():
    lock = _pins("requirements-lock.txt")
    direct = {**_pins("requirements.txt"), **_pins("requirements-dev.txt")}
    mismatched = {name: (version, lock.get(name)) for name, version in direct.items() if lock.get(name) != version}
    assert not mismatched, f"Regenerate requirements-lock.txt (see its header): {mismatched}"


def test_every_locked_package_carries_a_hash():
    text = (ROOT / "requirements-lock.txt").read_text(encoding="utf-8")
    blocks = re.split(r"\n(?=[A-Za-z0-9])", text.split("\n", 4)[-1])
    unhashed = [block.split()[0] for block in blocks if PIN.match(block) and "--hash=sha256:" not in block]
    assert not unhashed


def test_pytest_is_not_a_runtime_dependency():
    assert "pytest" not in _pins("requirements.txt")
