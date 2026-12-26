import subprocess
from pathlib import Path

from scripts.experiment_epoch_notice import epoch_changes, markdown, pins

LOCK = 'numpy==2.2.6 \\\n    --hash=sha256:aa\npandas==2.2.3 \\\nscipy==1.18.1 \\\nscikit-learn==1.9.1 \\\n'


def git(root, *args):
    subprocess.run(['git', '-C', str(root), *args], check=True, capture_output=True)


def repo(tmp_path):
    from bbtahmin.prospective import PREDICTION_MODULES
    for name in PREDICTION_MODULES:
        path = tmp_path / 'src/bbtahmin' / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f'# {name}\n', encoding='utf8')
    (tmp_path / 'src/bbtahmin/prospective.py').write_text(
        'PREDICTION_MODULES = ' + repr(PREDICTION_MODULES) + '\n', encoding='utf8')
    (tmp_path / 'src/bbtahmin/__init__.py').write_text('', encoding='utf8')
    (tmp_path / 'scripts').mkdir()
    (tmp_path / 'scripts/run_shadow_cycle.py').write_text('# cycle\n', encoding='utf8')
    (tmp_path / 'requirements-lock.txt').write_text(LOCK, encoding='utf8')
    (tmp_path / 'README.md').write_text('docs\n', encoding='utf8')
    git(tmp_path, 'init', '-q')
    git(tmp_path, 'add', '.')
    git(tmp_path, '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm', 'base')
    return tmp_path


def test_pins_reads_hash_lock_versions():
    assert pins(LOCK.encode()) == {'numpy': '2.2.6', 'pandas': '2.2.3', 'scipy': '1.18.1', 'scikit-learn': '1.9.1'}


def test_unrelated_change_keeps_the_epoch(tmp_path):
    root = repo(tmp_path)
    (root / 'README.md').write_text('changed\n', encoding='utf8')
    (root / 'src/bbtahmin/app.py').write_text('# not a prediction module\n', encoding='utf8')
    assert epoch_changes('HEAD', root) == []
    assert 'keeps the running' in markdown([], None)


def test_prediction_cycle_and_package_changes_are_named(tmp_path):
    root = repo(tmp_path)
    (root / 'src/bbtahmin/elo.py').write_text('# changed\n', encoding='utf8')
    (root / 'scripts/run_shadow_cycle.py').write_text('# changed\n', encoding='utf8')
    (root / 'requirements-lock.txt').write_text(LOCK.replace('scipy==1.18.1', 'scipy==1.19.0'), encoding='utf8')
    changes = epoch_changes('HEAD', root)
    assert changes == [dict(kind='prediction_code', files=['src/bbtahmin/elo.py']),
                       dict(kind='cycle_script', files=['scripts/run_shadow_cycle.py']),
                       dict(kind='numeric_packages', packages={'scipy': ['1.18.1', '1.19.0']})]
    text = markdown(changes, dict(experiment_id='a' * 64, settled_games=40, pending=12, checked_at_utc='2026-12-19'))
    assert 'starts a new paired experiment epoch' in text and '40 settled' in text
