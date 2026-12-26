"""Say whether a change would start a new paired forward experiment epoch.

The scheduled shadow cycle keys its experiment on the reviewed prediction
source, the cycle script, the frozen pipeline registry and the numeric package
pins. Changing any of them starts a new epoch, and settled pairs are never
pooled across epochs. This read-only check names what changed so a merge that
resets the running experiment is a visible choice, not a side effect.
"""
import argparse
import json
import re
import ast
import subprocess
from pathlib import Path

CYCLE_SCRIPT = 'scripts/run_shadow_cycle.py'
REGISTRY = 'data/improvement_policy/current.json'
LOCK = 'requirements-lock.txt'
PACKAGES = ('numpy', 'pandas', 'scipy', 'scikit-learn')
REPORT = 'data/improvement_shadow/latest.json'
PROSPECTIVE = 'src/bbtahmin/prospective.py'


def prediction_modules(raw):
    """Read PREDICTION_MODULES from prospective.py source without importing the package."""
    if raw is None:
        return set()
    for node in ast.parse(raw.decode('utf8')).body:
        if isinstance(node, ast.Assign) and any(getattr(t, 'id', None) == 'PREDICTION_MODULES' for t in node.targets):
            return set(ast.literal_eval(node.value))
    raise ValueError('PREDICTION_MODULES not found')


def _show(ref, path, root):
    """Bytes of path at ref, or None when the file does not exist there."""
    result = subprocess.run(['git', '-C', str(root), 'show', f'{ref}:{path}'], capture_output=True)
    return result.stdout if result.returncode == 0 else None


def _read(ref, path, root):
    if ref is None:
        target = Path(root) / path
        return target.read_bytes() if target.exists() else None
    return _show(ref, path, root)


def _blob(ref, path, root):
    """Git blob id of path at ref, or of the working-tree file after Git's line-ending filters.

    Comparing blob ids keeps a CRLF checkout (core.autocrlf on Windows) from reading as a change.
    """
    if ref is None:
        if not (Path(root) / path).exists():
            return None
        command = ['git', '-C', str(root), 'hash-object', '--path', path, path]
    else:
        command = ['git', '-C', str(root), 'rev-parse', '--verify', '--quiet', f'{ref}:{path}']
    result = subprocess.run(command, capture_output=True, text=True)
    return result.stdout.strip() if result.returncode == 0 else None


def pins(raw):
    """Numeric package versions pinned in a hash lock file."""
    text = (raw or b'').decode('utf8')
    return {name: (re.search(rf'^{re.escape(name)}==([^\s\\]+)', text, re.M) or [None, None])[1]
            for name in PACKAGES}


def epoch_changes(base, root=Path('.'), head=None):
    """List the experiment identity inputs that differ between base and head (None: working tree)."""
    changes = []
    # Both sides' reviewed lists: a module added to or dropped from the scope counts as a change.
    names = prediction_modules(_read(base, PROSPECTIVE, root)) | prediction_modules(_read(head, PROSPECTIVE, root))
    modules = sorted(f'src/bbtahmin/{name}' for name in names)
    changed = [m for m in modules if _blob(base, m, root) != _blob(head, m, root)]
    if changed:
        changes.append(dict(kind='prediction_code', files=changed))
    for kind, path in (('cycle_script', CYCLE_SCRIPT), ('pipeline_registry', REGISTRY)):
        if _blob(base, path, root) != _blob(head, path, root):
            changes.append(dict(kind=kind, files=[path]))
    before, after = pins(_read(base, LOCK, root)), pins(_read(head, LOCK, root))
    moved = {name: [before[name], after[name]] for name in PACKAGES if before[name] != after[name]}
    if moved:
        changes.append(dict(kind='numeric_packages', packages=moved))
    return changes


def active_experiment(root=Path('.')):
    path = Path(root) / REPORT
    if not path.exists():
        return None
    report = json.loads(path.read_text(encoding='utf8'))
    for item in report.get('experiments', []):
        if item.get('active_experiment'):
            return dict(experiment_id=item['experiment_id'], settled_games=item['settled_games'],
                        pending=item['pending'], checked_at_utc=report.get('checked_at_utc'))
    return None


def markdown(changes, active):
    if not changes:
        return '### Paired experiment\n\nThis change keeps the running paired experiment epoch.\n'
    lines = ['### Paired experiment', '',
             '**Merging this change starts a new paired experiment epoch.** Settled pairs are not pooled across epochs.', '']
    labels = dict(prediction_code='Prediction source', cycle_script='Shadow cycle script',
                  pipeline_registry='Frozen pipeline registry', numeric_packages='Numeric package pins')
    for change in changes:
        if change['kind'] == 'numeric_packages':
            detail = ', '.join(f'{n} {a} → {b}' for n, (a, b) in change['packages'].items())
        else:
            detail = ', '.join(f'`{f}`' for f in change['files'])
        lines.append(f'- {labels[change["kind"]]}: {detail}')
    if active:
        lines += ['', f'The current epoch `{active["experiment_id"][:12]}` has {active["settled_games"]} settled '
                      f'and {active["pending"]} pending pairs (report checked {active["checked_at_utc"]}).']
    return '\n'.join(lines) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('base', help='Git revision to compare against, for example the merge base')
    parser.add_argument('--head', help='Git revision to compare (default: working tree)')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    changes = epoch_changes(args.base, root, args.head)
    print(markdown(changes, active_experiment(root)))
    if changes:
        print('::warning title=Paired experiment::Merging this change starts a new paired experiment epoch.')


if __name__ == '__main__':
    main()
