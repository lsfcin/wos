# T1 regression b20261203-parallel-runs-not-escape: a commit, or another delegate run's bring(), while a worker runs is not that worker's sandbox escape; a real write outside the copy still is, and the copy is kept.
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
goal: write safely inside copy
work: test
role: '-'
write_paths: [mine.txt]
checks: [test -f mine.txt]
attempt: 1/1
return: artifact
---
'''
REPLY = 'status: ok\n## Answer\ndone\n## Assumptions\nnone\n## Unverified\nnone\n## Left untouched\nnone\n'
GIT = ['git', '-c', 'user.name=t', '-c', 'user.email=t@t', '-c', 'commit.gpgsign=false', '-c', 'core.hooksPath=/dev/null']


@pytest.fixture(autouse=True)
def _admission_reads_no_machine(monkeypatch, tmp_path):
    import worker_guard
    monkeypatch.setattr(worker_guard, 'memory', lambda: None)
    monkeypatch.setattr(worker_guard, 'SLOTS', tmp_path / 'slots')
    monkeypatch.setattr(produce, 'RUNS', tmp_path / 'delegations.tsv')


@pytest.fixture
def repo(tmp_path):
    r = tmp_path / 'repo'
    r.mkdir()
    subprocess.run(['git', 'init', '-q'], cwd=r, check=True)
    (r / 'base.txt').write_text('committed\n', encoding='utf-8', newline='\n')
    (r / 'dirty.txt').write_text('pre-existing\n', encoding='utf-8', newline='\n')
    subprocess.run(['git', 'add', 'base.txt'], cwd=r, check=True)
    subprocess.run([*GIT, 'commit', '-qm', 'base'], cwd=r, check=True)
    return r


def _run(repo, during):
    def caller(worker, prompt, role, *, cwd, write, judge):
        during()
        (pathlib.Path(cwd) / 'mine.txt').write_text('mine\n', encoding='utf-8', newline='\n')
        return workers.Result(worker, 'm', 'ok', REPLY, 0.1)
    return produce.produced(CONTRACT, works={'test'}, roles={'-': ''}, rows=[{'worker': 'w'}], caller=caller, root=repo)


def test_another_runs_bring_back_is_not_an_escape(repo):
    def other_run_lands():
        copy = sandbox.make(repo)
        (copy / 'theirs.txt').write_text('theirs\n', encoding='utf-8', newline='\n')
        (copy / 'base.txt').write_text('changed by the other run\n', encoding='utf-8', newline='\n')
        sandbox.bring(copy, repo, ['theirs.txt', 'base.txt'])
        sandbox.drop(copy)
    status, report = _run(repo, other_run_lands)
    assert status == 'ok', report
    assert (repo / 'mine.txt').read_text(encoding='utf-8') == 'mine\n'


def test_a_commit_while_the_worker_runs_is_not_an_escape(repo):
    def orchestrator_commits():
        subprocess.run(['git', 'add', 'dirty.txt'], cwd=repo, check=True)
        subprocess.run([*GIT, 'commit', '-qm', 'more'], cwd=repo, check=True)
    status, report = _run(repo, orchestrator_commits)
    assert status == 'ok', report


def test_a_write_outside_the_copy_is_still_an_escape_even_after_a_bring(repo):
    def other_run_then_escape():
        copy = sandbox.make(repo)
        (copy / 'theirs.txt').write_text('theirs\n', encoding='utf-8', newline='\n')
        sandbox.bring(copy, repo, ['theirs.txt'])
        sandbox.drop(copy)
        (repo / 'theirs.txt').write_text('then overwritten by hand\n', encoding='utf-8', newline='\n')
        (repo / 'base.txt').write_text('escaped\n', encoding='utf-8', newline='\n')
    status, report = _run(repo, other_run_then_escape)
    assert status == 'fail'
    assert 'sandbox escape' in report and 'base.txt' in report and 'theirs.txt' in report
    kept = pathlib.Path(next(line for line in report.splitlines() if line.startswith('kept: ')).split()[1])
    assert (kept / 'mine.txt').read_text(encoding='utf-8') == 'mine\n'  # an escape never costs the work
    sandbox.drop(kept)
