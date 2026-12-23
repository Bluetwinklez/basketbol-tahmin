"""Store a saved check as its difference from an earlier full check in the same folder.

Every run repeats almost all of the previous check. A difference file names its full
check and holds only what changed; reading it gives back exactly the report of that run.
A difference never points at another difference, so one extra file is enough to read it.
"""
import hashlib
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

SPEC = 'check-delta-v1'
# A new full check is written once the difference is no longer clearly smaller.
MAX_SHARE = .25
# These stay readable in the difference file itself, for freshness checks.
PLAIN = ('checked_at_utc', 'sources')
IDENTITY = ('experiment_id', 'record', 'league', 'event_id', 'variant')


def digest(report):
    # Of the content, not the bytes: a Windows checkout may change line endings.
    return hashlib.sha256(json.dumps(report, sort_keys=True, separators=(',', ':'),
                                     ensure_ascii=False).encode()).hexdigest()


def _same(a, b):
    # Plain equality would accept 1 == 1.0 == True, which are written differently.
    return a == b and json.dumps(a) == json.dumps(b)


def _identity(item):
    if not isinstance(item, dict):
        return json.dumps(item)
    source = item['fixture'] if isinstance(item.get('fixture'), dict) else item
    return json.dumps([source.get(key) for key in IDENTITY])


def diff(old, new):
    """None when equal, else {'=': value}, {'set': .., 'drop': ..} or {'list': ..}."""
    if isinstance(old, dict) and isinstance(new, dict):
        changed = {}
        for key, value in new.items():
            patch = diff(old[key], value) if key in old else {'=': value}
            if patch is not None:
                changed[key] = patch
        dropped = [key for key in old if key not in new]
        patch = {'set': changed} if changed else {}
        if dropped:
            patch['drop'] = dropped
        return patch or None
    if isinstance(old, list) and isinstance(new, list):
        places = {}
        for index, item in enumerate(old):
            places.setdefault(_identity(item), []).append(index)
        steps = []
        for item in new:
            found = places.get(_identity(item))
            if not found:
                steps.append({'=': item})
                continue
            index = found.pop(0)
            patch = diff(old[index], item)
            if patch is not None:
                steps.append([index, patch])
            elif steps and type(steps[-1]) is list and type(steps[-1][1]) is int and sum(steps[-1]) == index:
                steps[-1][1] += 1
            else:
                # [first, count] copies a run of unchanged items.
                steps.append([index, 1])
        return None if steps == ([[0, len(old)]] if old else []) else {'list': steps}
    return None if _same(old, new) else {'=': new}


def apply(old, patch):
    if patch is None:
        return old
    if '=' in patch:
        return patch['=']
    if 'list' in patch:
        result = []
        for step in patch['list']:
            if isinstance(step, dict):
                result.append(step['='])
            elif isinstance(step[1], int):
                result.extend(old[step[0]:step[0] + step[1]])
            else:
                result.append(apply(old[step[0]], step[1]))
        return result
    result = {key: value for key, value in old.items() if key not in patch.get('drop', ())}
    for key, inner in patch.get('set', {}).items():
        result[key] = apply(old.get(key), inner)
    return result


class CheckReader:
    """Read full and difference checks. Keeps one full check, so reading in name order is cheap.

    Reports read from differences share unchanged parts with it: do not modify them.
    """

    def __init__(self, load=None):
        self.load = load or (lambda path: json.loads(Path(path).read_text(encoding='utf8')))
        self.base = self.base_report = self.base_digest = None

    def full(self, path):
        if self.base != path:
            report = self.load(path)
            self.base, self.base_report, self.base_digest = path, report, None
        return self.base_report

    def read(self, path):
        path = Path(path)
        if path == self.base:
            return self.base_report
        report = self.load(path)
        if not isinstance(report, dict) or report.get('spec') != SPEC:
            self.base, self.base_report, self.base_digest = path, report, None
            return report
        name = report['base']
        if not isinstance(name, str) or Path(name).name != name or '\\' in name:
            raise ValueError(f'{path.name}: the full check must be a file in the same folder')
        base = self.full(path.with_name(name))
        if self.base_digest is None:
            self.base_digest = digest(base)
        if self.base_digest != report['base_sha256']:
            raise ValueError(f'{path.name}: {name} is not the full check it was written against')
        result = apply(base, report['patch'])
        return {key: report[key] if key in PLAIN and key in report else value for key, value in result.items()}


def difference(previous, report, share=None):
    """Text of the difference from the newest earlier check, or None when a full check is needed."""
    if previous is None:
        return None
    previous = Path(previous)
    try:
        reader = CheckReader()
        reader.read(previous)
        base = reader.base_report
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError):
        return None
    if not isinstance(base, dict):
        return None
    plain = {key: report[key] for key in PLAIN if key in report}
    # PLAIN keys keep the base value in the patch and are filled in from the file itself.
    patch = diff(base, {key: base[key] if key in plain and key in base else value for key, value in report.items()})
    delta = dict(spec=SPEC, base=reader.base.name, base_sha256=digest(base), **plain, patch=patch)
    text = json.dumps(delta, ensure_ascii=False, separators=(',', ':'), allow_nan=False)
    whole = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
    if len(text) > (MAX_SHARE if share is None else share) * len(whole):
        return None
    rebuilt = {key: plain.get(key, value) for key, value in apply(base, json.loads(text)['patch']).items()}
    # Keep the difference only when it gives back the exact text of the full check.
    return text if json.dumps(rebuilt, ensure_ascii=False, indent=2) == whole else None


def compact(path, previous, share=None):
    """Replace a full check this run has just written by its difference. Never for a published file."""
    path = Path(path)
    text = difference(previous, json.loads(path.read_text(encoding='utf8')), share)
    if text is None:
        return False
    with NamedTemporaryFile('w', encoding='utf8', newline='', dir=path.parent, suffix='.part', delete=False) as stream:
        stream.write(text)
    os.chmod(stream.name, 0o644)
    os.replace(stream.name, path)
    return True
