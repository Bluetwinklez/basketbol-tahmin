"""Scenarios for .github/scripts/verify-data-commit.sh, the publish gate for data commits."""
import os
import shutil
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / '.github' / 'scripts' / 'verify-data-commit.sh'
pytestmark = pytest.mark.skipif(os.name == 'nt' or not shutil.which('bash') or not shutil.which('git'),
                                reason='needs POSIX bash, git and symlinks')

ENV = dict(os.environ, GIT_AUTHOR_NAME='t', GIT_AUTHOR_EMAIL='t@example.invalid',
           GIT_COMMITTER_NAME='t', GIT_COMMITTER_EMAIL='t@example.invalid', GIT_CONFIG_GLOBAL=os.devnull)


def git(repo, *args):
    return subprocess.run(['git', *args], cwd=repo, env=ENV, check=True, capture_output=True, text=True).stdout.strip()


def write(repo, rel, text='x\n'):
    path = repo / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf8')


@pytest.fixture
def repo(tmp_path):
    git(tmp_path, 'init', '-q')
    write(tmp_path, 'src/app.py')
    write(tmp_path, 'data/football_ledger/forecasts/a.json', '{"p": 0.5}\n')
    write(tmp_path, 'data/football_ledger/archive_manifests/a.json', '{}\n')
    write(tmp_path, 'data/improvement_shadow/experiments/abc/forecasts/f.json', '{"p": 0.4}\n')
    write(tmp_path, 'data/improvement_shadow/experiments/abc/protocol.json', '{}\n')
    write(tmp_path, 'data/basketball_ledger/check_1.json', '{}\n')
    write(tmp_path, 'data/football_stack_shadow/forecasts/a.json', '{"p": 0.5}\n')
    write(tmp_path, 'data/football_stack_shadow/primary_read.json', '{}\n')
    write(tmp_path, 'data/football_stack_shadow/latest.json', '{}\n')
    write(tmp_path, 'data/market_comparison/basketball/primary_read.json', '{}\n')
    write(tmp_path, 'data/nba_day_before/forecasts/a.json', '{"p": 0.5}\n')
    write(tmp_path, 'data/nba_day_before/primary_read.json', '{}\n')
    write(tmp_path, 'data/nba_day_before/latest.json', '{}\n')
    write(tmp_path, 'data/schedules/NBA.json', '{}\n')
    write(tmp_path, 'data/target_pick_looks/a.json', '{}\n')
    git(tmp_path, 'add', '-A')
    git(tmp_path, 'commit', '-qm', 'base')
    return tmp_path


def change(repo, profile='sports'):
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'change', '--allow-empty')
    return subprocess.run(['bash', str(SCRIPT), profile, 'HEAD~1', 'HEAD'], cwd=repo, env=ENV,
                          capture_output=True, text=True)


def test_new_forecasts_and_ordinary_data_updates_pass(repo):
    write(repo, 'data/football_ledger/forecasts/b.json')
    write(repo, 'data/football_ledger/archive_manifests/b.json')
    write(repo, 'data/improvement_shadow/experiments/abc/forecasts/g.json')
    write(repo, 'data/basketball_ledger/check_2.json')
    write(repo, 'data/football_stack_shadow/forecasts/b.json')
    write(repo, 'data/football_stack_shadow/latest.json', '{"new": 1}\n')
    write(repo, 'data/football_stack_shadow/latest.md')
    write(repo, 'data/nba_day_before/forecasts/b.json')
    write(repo, 'data/nba_day_before/latest.json', '{"new": 1}\n')
    write(repo, 'data/schedules/NBA.json', '{"new": 1}\n')
    result = change(repo)
    assert result.returncode == 0, result.stdout


@pytest.mark.parametrize('rel', [
    'data/football_ledger/forecasts/a.json',
    'data/football_ledger/archive_manifests/a.json',
    'data/improvement_shadow/experiments/abc/forecasts/f.json',
    'data/improvement_shadow/experiments/abc/protocol.json',
    'data/basketball_ledger/check_1.json',
    'data/football_stack_shadow/forecasts/a.json',
    'data/target_pick_looks/a.json',
    'data/football_stack_shadow/primary_read.json',
    'data/market_comparison/basketball/primary_read.json',
    'data/nba_day_before/forecasts/a.json',
    'data/nba_day_before/primary_read.json',
])
def test_frozen_records_cannot_be_edited_or_deleted(repo, rel):
    write(repo, rel, '{"p": 0.99}\n')
    assert 'append-only' in change(repo).stdout
    (repo / rel).unlink()
    assert 'append-only' in change(repo).stdout


def test_moving_code_into_data_is_seen_as_a_deletion(repo):
    git(repo, 'mv', 'src/app.py', 'data/app.py')
    result = change(repo)
    assert result.returncode == 1
    assert 'src/app.py: outside the data allowlist (D)' in result.stdout


def test_symlinks_executables_and_attributes_are_refused(repo):
    (repo / 'data/football_ledger/forecasts/link.json').symlink_to('../../schedules/NBA.json')
    assert 'not a regular file' in change(repo).stdout
    git(repo, 'reset', '-q', '--hard', 'HEAD~1')
    write(repo, 'data/run.sh')
    (repo / 'data/run.sh').chmod(0o755)
    assert 'not a regular file' in change(repo).stdout
    git(repo, 'reset', '-q', '--hard', 'HEAD~1')
    write(repo, 'data/.gitattributes', '* eol=crlf\n')
    assert 'attribute' in change(repo).stdout


def test_observation_profile_is_narrower(repo):
    write(repo, 'data/observations/o.json')
    write(repo, 'data/observations/football_odds/iddaa_1.json')
    assert change(repo, 'observations').returncode == 0
    write(repo, 'data/schedules/NBA.json', '{"x": 2}\n')
    assert 'outside the data allowlist' in change(repo, 'observations').stdout


def test_pull_request_profile_checks_data_only_and_escapes_paths(repo):
    write(repo, 'src/app.py', 'changed\n')
    write(repo, 'data/odd\nname.json')
    assert change(repo, 'any').returncode == 0
    (repo / 'data/odd\nname.json').unlink()
    write(repo, 'data/football_ledger/forecasts/a\n::warning::x.json')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'add odd forecast')
    (repo / 'data/football_ledger/forecasts/a\n::warning::x.json').unlink()
    result = change(repo, 'any')
    assert result.returncode == 1
    assert '\n::warning::' not in result.stdout


def test_argentina_profile_allows_only_its_own_paths(repo):
    write(repo, 'data/competitions/ARG_LNB_2026.json')
    write(repo, 'docs/kanit/argentina_models/report.md')
    write(repo, 'data/argentina_ledger/forecasts/x.json')
    assert change(repo, 'argentina').returncode == 0
    write(repo, 'data/schedules/NBA.json', '{"x": 3}\n')
    assert 'outside the data allowlist' in change(repo, 'argentina').stdout


@pytest.mark.parametrize('rel', [
    'data/improvement_shadow/checks/2026-12-01T00-00-00.json',
    'docs/kanit/prospective/2026-10-23.json',
    'docs/kanit/daily_runtime/forecasts/abc.json',
    'docs/kanit/daily_runtime/check_20261023T113631838217Z.json',
    'docs/kanit/cba/prospective/2026-10-22T1243Z.json',
])
def test_frozen_records_outside_data_are_append_only_in_pull_requests(repo, rel):
    write(repo, rel, '{"p": 0.5}\n')
    assert change(repo, 'any').returncode == 0
    write(repo, rel, '{"p": 0.99}\n')
    result = change(repo, 'any')
    assert result.returncode == 1 and 'append-only (M)' in result.stdout
    (repo / rel).unlink()
    assert 'append-only (D)' in change(repo, 'any').stdout


def test_unreadable_range_fails_instead_of_passing_empty(repo):
    result = subprocess.run(['bash', str(SCRIPT), 'sports', 'HEAD', '0' * 40], cwd=repo, env=ENV,
                            capture_output=True, text=True)
    assert result.returncode != 0
    assert 'OK' not in result.stdout


@pytest.mark.parametrize('rel', ['data/refresh/known_missing.json', 'data/improvement_policy/current.json'])
def test_curated_policy_files_change_only_through_pull_requests(repo, rel):
    write(repo, rel, '[]\n')
    write(repo, 'data/refresh/20261207T000000Z.json', '{}\n')
    result = change(repo, 'sports')
    assert result.returncode == 1 and 'human-curated policy file' in result.stdout
    assert 'data/refresh/20261207T000000Z.json' not in result.stdout
    write(repo, rel, '[1]\n')
    assert change(repo, 'any').returncode == 0


def test_runtime_notes_beside_frozen_records_stay_editable(repo):
    write(repo, 'docs/kanit/daily_runtime/latest.md', 'a\n')
    write(repo, 'docs/kanit/daily_runtime/check_1.json', '{}\n')
    assert change(repo, 'any').returncode == 0
    write(repo, 'docs/kanit/daily_runtime/latest.md', 'b\n')
    write(repo, 'docs/kanit/daily_runtime/check_2.json', '{}\n')
    assert change(repo, 'any').returncode == 0
