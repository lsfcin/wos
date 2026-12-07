# T1 regression b20261203-opencode-sandbox-escape: opencode receives --dir and OPENCODE_PERMISSION denying external writes, and produce() rejects any write into the real repo outside the copy.
import json
import pathlib
import subprocess
import sys

import pytest

_TOOLS = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_TOOLS))
sys.path.insert(0, str(_TOOLS / 'delegate'))
import produce  # noqa: E402
import workers  # noqa: E402

CONTRACT = '''---
goal: write safely inside copy
work: test
role: '-'
write_paths: [artifact.txt]
checks: [test -f artifact.txt]
attempt: 1/2
return: artifact
---
'''
REPLY = 'status: ok\n## Answer\ndone\n## Assumptions\nnone\n## Unverified\nnone\n## Left untouched\nnone\n'


@pytest.fixture(autouse=True)
def _admission_reads_no_machine(monkeypatch, tmp_path):
    import worker_guard
    monkeypatch.setattr(worker_guard, 'memory', lambda: None)
    monkeypatch.setattr(worker_guard, 'SLOTS', tmp_path / 'slots')


def test_opencode_adapter_pins_dir_and_denies_external_directory(monkeypatch):
    seen = []
    monkeypatch.setattr(workers, 'run', lambda cmd, cwd=None, timeout=0: seen.append((cmd, cwd, timeout)) or (0, '{"type":"text","part":{"text":"ok"}}\n'))
    workers._opencode('/bin/opencode', 'm', 'hi', '/var/tmp/copy', 30, write=True)
    cmd_w, cwd_w, _ = seen[-1]
    assert cwd_w == '/var/tmp/copy'
    assert '--dir' in cmd_w and cmd_w[cmd_w.index('--dir') + 1] == '/var/tmp/copy'
    assert '--auto' in cmd_w
    perm_w = json.loads(next(x.split('=', 1)[1] for x in cmd_w if x.startswith('OPENCODE_PERMISSION=')))
    assert perm_w == {'external_directory': 'deny'}

    workers._opencode('/bin/opencode', 'm', 'hi', '/var/tmp/ro', 30, write=False)
    cmd_r, _, _ = seen[-1]
    assert '--auto' not in cmd_r
    perm_r = json.loads(next(x.split('=', 1)[1] for x in cmd_r if x.startswith('OPENCODE_PERMISSION=')))
    assert perm_r == {'external_directory': 'deny', 'edit': 'deny'}


def test_produced_rejects_worker_that_writes_to_real_repo_outside_copy(tmp_path, monkeypatch):
    monkeypatch.setattr(produce, 'RUNS', tmp_path / 'delegations.tsv')
    repo = tmp_path / 'repo'
    repo.mkdir()
    subprocess.run(['git', 'init', '-q'], cwd=repo, check=True)
    (repo / 'base.txt').write_text('committed\n', encoding='utf-8', newline='\n')
    (repo / 'dirty.txt').write_text('pre-existing\n', encoding='utf-8', newline='\n')
    subprocess.run(['git', 'add', 'base.txt'], cwd=repo, check=True)
    subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t',
                    '-c', 'commit.gpgsign=false', '-c', 'core.hooksPath=/dev/null',
                    'commit', '-qm', 'base'], cwd=repo, check=True)

    def escaping_caller(worker, prompt, role, *, cwd, write, judge):
        (repo / 'artifact.txt').write_text('escaped into real repo\n', encoding='utf-8', newline='\n')
        return workers.Result(worker, 'm', 'ok', REPLY, 0.1)

    status, report = produce.produced(CONTRACT, works={'test'}, roles={'-': ''},
                                      rows=[{'worker': 'deepseek'}], caller=escaping_caller, root=repo)
    assert status == 'fail'
    assert 'sandbox escape' in report
    assert 'artifact.txt' in report
    assert (repo / 'dirty.txt').read_text(encoding='utf-8') == 'pre-existing\n'
