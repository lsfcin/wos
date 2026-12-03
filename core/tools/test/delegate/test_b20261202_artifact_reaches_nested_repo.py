# T1 regression b20261202-artifact-nested-repo: an artifact whose write_paths sit in a nested repo is made, checked and brought back in that repo, and one contract never spans two repos.
import pathlib
import subprocess
import sys

import pytest

_TOOLS = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_TOOLS))
sys.path.insert(0, str(_TOOLS / 'delegate'))
import produce  # noqa: E402
import sandbox  # noqa: E402
import workers  # noqa: E402

CONTRACT = '''---
goal: write an artifact in the nested repo
work: test
role: '-'
read_paths: [nested/base.txt]
write_paths: [nested/out/]
checks: [test -f out/artifact.txt && test -f base.txt]
attempt: 1/1
return: artifact
---
'''
REPLY = 'status: ok\n## Answer\ndone\n## Assumptions\nnone\n## Unverified\nnone\n## Left untouched\nnone\n'


def _repo(path: pathlib.Path) -> pathlib.Path:
    path.mkdir(parents=True)
    subprocess.run(['git', 'init', '-q'], cwd=path, check=True)
    (path / 'base.txt').write_text(f'{path.name}\n', encoding='utf-8', newline='\n')
    subprocess.run(['git', 'add', 'base.txt'], cwd=path, check=True)
    subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', '-c', 'commit.gpgsign=false',
                    '-c', 'core.hooksPath=/dev/null', 'commit', '-qm', 'base'], cwd=path, check=True)
    return path


@pytest.fixture
def root(tmp_path, monkeypatch):
    import worker_guard
    monkeypatch.setattr(worker_guard, 'memory', lambda: None)
    monkeypatch.setattr(worker_guard, 'SLOTS', tmp_path / 'slots')
    monkeypatch.setattr(produce, 'RUNS', tmp_path / 'delegations.tsv')
    outer = _repo(tmp_path / 'outer')
    _repo(outer / 'nested')
    return outer


def test_owner_names_the_nested_repo_and_its_prefix(root):
    assert sandbox.owner(root, ['nested/out/', 'nested/new/file.txt']) == ((root / 'nested').resolve(), 'nested/')
    assert sandbox.owner(root, ['base.txt']) == (root.resolve(), '')


def test_owner_refuses_a_contract_that_writes_in_two_repos(root):
    with pytest.raises(ValueError, match='span 2 repos'):
        sandbox.owner(root, ['base.txt', 'nested/out/'])


def test_produced_runs_the_worker_and_checks_in_the_nested_copy_and_writes_back_there(root):
    seen = {}

    def caller(worker, prompt, role, *, cwd, write, judge):
        seen['prompt'] = prompt
        assert (pathlib.Path(cwd) / 'base.txt').read_text(encoding='utf-8') == 'nested\n'
        (pathlib.Path(cwd) / 'out').mkdir()
        (pathlib.Path(cwd) / 'out' / 'artifact.txt').write_text('made\n', encoding='utf-8', newline='\n')
        return workers.Result(worker, 'm', 'ok', REPLY, 0.1)

    status, report = produce.produced(CONTRACT, works={'test'}, roles={'-': ''}, rows=[{'worker': 'a'}],
                                      caller=caller, root=root)
    assert status == 'ok', report
    assert (root / 'nested' / 'out' / 'artifact.txt').read_text(encoding='utf-8') == 'made\n'
    assert '\nwrote nested/out/artifact.txt ' in report
    assert 'nested/out/' not in seen['prompt'].split('## Files')[-1]
