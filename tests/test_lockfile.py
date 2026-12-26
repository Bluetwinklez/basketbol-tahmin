"""The hash-pinned locks must agree with the hand-edited requirement pins."""

from pathlib import Path
import re

import pytest

ROOT = Path(__file__).resolve().parents[1]
PIN = re.compile(r"^([A-Za-z0-9_.-]+)==([^\s;\\]+)")
LOCKS = {
    "requirements-lock.txt": ("requirements.txt", "requirements-dev.txt"),
    "requirements-mcp-lock.txt": ("requirements.txt", "requirements-dev.txt", "requirements-mcp.txt"),
    "requirements-lint-lock.txt": ("requirements-lint.txt",),
    "requirements-audit-lock.txt": ("requirements-audit.txt",),
}


def _pins(name):
    pins = {}
    for line in (ROOT / name).read_text(encoding="utf-8").splitlines():
        match = PIN.match(line.split("#", 1)[0].strip())
        if match:
            pins[match.group(1).lower().replace("_", "-")] = match.group(2)
    return pins


@pytest.mark.parametrize("lock,inputs", LOCKS.items())
def test_lock_pins_every_direct_requirement_at_the_same_version(lock, inputs):
    locked = _pins(lock)
    direct = {name: version for source in inputs for name, version in _pins(source).items()}
    mismatched = {name: (version, locked.get(name)) for name, version in direct.items() if locked.get(name) != version}
    assert not mismatched, f"Regenerate {lock} (see its header): {mismatched}"


@pytest.mark.parametrize("lock", LOCKS)
def test_every_locked_package_carries_a_hash(lock):
    text = (ROOT / lock).read_text(encoding="utf-8")
    blocks = re.split(r"\n(?=[A-Za-z0-9])", text)
    unhashed = [block.split()[0] for block in blocks if PIN.match(block) and "--hash=sha256:" not in block]
    assert not unhashed


def test_mcp_lock_uses_the_main_lock_versions():
    main = _pins("requirements-lock.txt")
    mcp = _pins("requirements-mcp-lock.txt")
    drift = {name: (version, mcp.get(name)) for name, version in main.items() if mcp.get(name) != version}
    assert not drift, f"requirements-mcp-lock.txt must be compiled with the main lock as constraints: {drift}"


@pytest.mark.parametrize("lock", LOCKS)
def test_locks_name_no_local_paths(lock):
    text = (ROOT / lock).read_text(encoding="utf-8")
    assert not re.search(r"(^|\s)(/tmp/|/home/|[A-Za-z]:\\\\)", text)


def test_pytest_is_not_a_runtime_dependency():
    assert "pytest" not in _pins("requirements.txt")
