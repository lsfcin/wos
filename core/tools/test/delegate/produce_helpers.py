# Shared fixtures and helpers for artifact-mode delegate tests (`test_produce.py`, `test_critic*.py`).
import subprocess

import pytest

import produce
import workers

CONTRACT = '\n'.join(['---', 'goal: write an artifact', 'work: test', "role: '-'",
                      'write_paths: [artifact.txt]', 'checks: [test -f artifact.txt]',
                      'attempt: 1/2', 'return: artifact', '---', ''])
REPLY = ('status: ok\n## Answer\ndone\n## Assumptions\nnone\n'
         '## Unverified\nnone\n## Left untouched\nnone\n')


@pytest.fixture(autouse=True)
def _stub_guard(monkeypatch, tmp_path):
    import worker_guard as wg
    monkeypatch.setattr(wg, 'SLOTS', tmp_path / 'slots')
    monkeypatch.setattr(wg, 'memory', lambda: None)


@pytest.fixture
def root(tmp_path, monkeypatch):
    monkeypatch.setattr(produce, 'RUNS', tmp_path / 'delegations.tsv')
    repo = tmp_path / 'repo'
    repo.mkdir()
    subprocess.run(['git', 'init', '-q'], cwd=repo, check=True)
    (repo / 'base.txt').write_text('committed\n', encoding='utf-8', newline='\n')
    subprocess.run(['git', 'add', 'base.txt'], cwd=repo, check=True)
    subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t',
                    '-c', 'commit.gpgsign=false', '-c', 'core.hooksPath=/dev/null',
                    'commit', '-qm', 'base'], cwd=repo, check=True)
    return repo


def run_produce(root, caller, contract=CONTRACT):
    return produce.produced(contract, works={'test'}, roles={'-': ''},
                            rows=[{'worker': 'a'}, {'worker': 'b'}], caller=caller, root=root)


@pytest.fixture
def critic_routes(monkeypatch):
    author = {'worker': 'a', 'vendor': 'author'}
    critic = {'worker': 'reviewer', 'vendor': 'other', 'job': 'critic-fast'}
    monkeypatch.setattr(workers, 'catalog', lambda: [author, critic])
    monkeypatch.setattr(workers, 'cooling', lambda _: '')
    return author, critic
