# T1 delegate produce: Artifact contracts restrict writes and publish checked changes after retries or escalation.
import datetime
import hashlib
import pathlib
import subprocess

import pytest

import delegation
import produce
import sandbox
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

def _produce(root, caller, contract=CONTRACT):
    return produce.produced(contract, works={'test'}, roles={'-': ''},
                            rows=[{'worker': 'a'}, {'worker': 'b'}], caller=caller, root=root)

def test_sandbox_copies_uncommitted_edits_and_lists_modified_created_and_deleted_paths(root):
    (root / 'base.txt').write_text('local edit\n', encoding='utf-8', newline='\n')
    (root / 'deleted.txt').write_text('delete this\n', encoding='utf-8', newline='\n')
    copy = sandbox.make(root)
    try:
        assert (copy / 'base.txt').read_text(encoding='utf-8') == 'local edit\n'
        assert sandbox.changed(copy) == []
        (copy / 'base.txt').write_text('worker edit\n', encoding='utf-8', newline='\n')
        (copy / 'created.txt').write_text('new file\n', encoding='utf-8', newline='\n')
        (copy / 'deleted.txt').unlink()
        assert sandbox.changed(copy) == ['base.txt', 'created.txt', 'deleted.txt']
    finally:
        sandbox.drop(copy)

def test_sandbox_bring_copies_with_a_short_hash_and_applies_deletions(root):
    copy = sandbox.make(root)
    content = b'artifact bytes\n'
    try:
        (copy / 'artifact.txt').write_bytes(content)
        (copy / 'base.txt').unlink()
        brought = dict(sandbox.bring(copy, root, ['artifact.txt', 'base.txt']))
    finally:
        sandbox.drop(copy)
    assert (root / 'artifact.txt').read_bytes() == content
    assert not (root / 'base.txt').exists()
    assert brought == {'artifact.txt': hashlib.sha256(content).hexdigest()[:12], 'base.txt': 'deleted'}

def test_produced_publishes_the_checked_file_and_reports_without_its_contents(root):
    content = 'file contents that should stay on disk\n'

    def caller(worker, prompt, role, *, cwd, write, judge):
        assert (worker, role, write) == ('a', '-', True)
        assert judge(REPLY) == '-'
        (pathlib.Path(cwd) / 'artifact.txt').write_text(content, encoding='utf-8', newline='\n')
        return workers.Result(worker, 'm', 'ok', REPLY, 0.1)

    status, report = _produce(root, caller)
    assert status == 'ok'
    assert (root / 'artifact.txt').read_text(encoding='utf-8') == content
    assert '\nwrote artifact.txt ' in report
    assert '\ncheck passed: test -f artifact.txt\n' in report
    assert content.strip() not in report

def test_produced_retries_with_the_outside_path_and_publishes_only_the_allowed_file(root):
    calls = []

    def caller(worker, prompt, role, *, cwd, write, judge):
        calls.append((worker, prompt))
        stray = pathlib.Path(cwd) / 'stray.txt'
        artifact = pathlib.Path(cwd) / 'artifact.txt'
        if len(calls) == 1:
            stray.write_text('outside the contract\n', encoding='utf-8', newline='\n')
            artifact.write_text('first try\n', encoding='utf-8', newline='\n')
        else:
            assert not (root / 'stray.txt').exists()
            stray.unlink(missing_ok=True)
            artifact.write_text('second try\n', encoding='utf-8', newline='\n')
        return workers.Result(worker, 'm', 'ok', REPLY, 0.1)

    status, report = _produce(root, caller)
    assert status == 'ok'
    assert [worker for worker, _ in calls] == ['a', 'a']
    assert 'stray.txt' in delegation.sections(calls[1][1])['Last Failure']
    assert 'a: ok on try 2' in report
    assert (root / 'artifact.txt').read_text(encoding='utf-8') == 'second try\n'
    assert not (root / 'stray.txt').exists()

def test_produced_escalates_after_quota_and_reports_both_routes(root):
    def caller(worker, prompt, role, *, cwd, write, judge):
        if worker == 'a':
            return workers.Result(worker, 'm', 'quota', 'quota reached', 0.1)
        (pathlib.Path(cwd) / 'artifact.txt').write_text('from b\n', encoding='utf-8', newline='\n')
        return workers.Result(worker, 'm', 'ok', REPLY, 0.1)

    status, report = _produce(root, caller)
    assert status == 'ok'
    assert (root / 'artifact.txt').read_text(encoding='utf-8') == 'from b\n'
    assert '\nroute: a: quota → b: ok on try 1\n' in report

@pytest.mark.parametrize('fail_status', [False, True])
def test_produced_escalates_repeated_failure_and_keeps_the_root_unchanged(root, fail_status):
    previous = '2026-11-26T00:00\ttest\tok\ta: ok on try 1\t0\t1\tprevious run'
    produce.RUNS.write_text(previous + '\n', encoding='utf-8', newline='\n')
    asked = []

    def caller(worker, prompt, role, *, cwd, write, judge):
        asked.append(worker)
        (pathlib.Path(cwd) / 'artifact.txt').write_text('unverified artifact\n', encoding='utf-8', newline='\n')
        reply = REPLY.replace('status: ok', 'status: fail') if fail_status else REPLY
        return workers.Result(worker, 'm', 'ok', reply, 0.1)

    contract = CONTRACT if fail_status else CONTRACT.replace('test -f artifact.txt', 'test -f missing.txt')
    status, report = _produce(root, caller, contract)
    assert status == 'fail'
    assert asked == ['a', 'a', 'b']
    reason = 'worker returned status: fail' if fail_status else 'check failed (exit 1): test -f missing.txt'
    assert delegation.sections(report)['Last Failure'] == reason
    assert subprocess.check_output(['git', 'status', '--porcelain', '--untracked-files=all'], cwd=root) == b''
    kept_copy = pathlib.Path(next(x for x in report.splitlines() if x.startswith('kept: ')).split()[1])
    assert (kept_copy / 'artifact.txt').read_text(encoding='utf-8') == 'unverified artifact\n'  # b's near miss stays readable
    sandbox.drop(kept_copy)
    kept, added = produce.RUNS.read_text(encoding='utf-8').splitlines()
    assert kept == previous
    assert len(added.split('\t')) == 7 and added.split('\t')[1:3] == ['test', 'fail']

def test_produced_passes_worker_deadline_to_prompt(root, monkeypatch):
    monkeypatch.setattr(workers, 'deadline', lambda w, role='-': 420)
    seen = []
    def caller(worker, prompt, role, *, cwd, write, judge):
        seen.append(prompt)
        (pathlib.Path(cwd) / 'artifact.txt').write_text('ok\n', encoding='utf-8', newline='\n')
        return workers.Result(worker, 'm', 'ok', REPLY, 0.1)
    assert _produce(root, caller)[0] == 'ok' and '\ndeadline: 420s\n' in seen[0]

@pytest.mark.parametrize('harness, keys', [
    ('claude', ('CLAUDE_CODE_SESSION_ID', 'CLAUDE_SESSION_ID')),
    ('codex', ('CODEX_THREAD_ID', 'CODEX_SESSION_ID')),
    ('opencode', ('OPENCODE_MODEL', 'OPENCODE_SESSION_ID')),
    ('agy', ('AGY_SESSION_ID', 'ANTIGRAVITY_SESSION_ID')),
])
def test_caller_harness_detects_session_markers_and_prefers_override(harness, keys):
    for key in keys:
        assert produce.caller_harness({key: 'active'}) == harness
        assert produce.caller_harness({key: 'active', 'WOS_CALLER_HARNESS': 'ollama'}) == 'ollama'
    assert produce.caller_harness({}) == ''

def test_ladder_skips_extreme_cost_and_prioritizes_free_then_diversity(monkeypatch):
    def row(worker, harness, vendor, cost='subscription', trap='', job='coder'):
        return dict(worker=worker, harness=harness, vendor=vendor, cost=cost, trap=trap, job=job,
                    tools='tools', depleted='-')

    rows = [row('costly', 'codex', 'openai', 'free', 'EXTREME COST'), row('same-harness', 'codex', 'openai'),
            row('same-vendor', 'agy', 'openai'), row('other-vendor', 'agy', 'google', job='critic-fast'),
            row('claude', 'claude', 'anthropic'), row('free', 'opencode', 'openai', 'free')]
    monkeypatch.setenv('WOS_CALLER_HARNESS', 'codex')
    monkeypatch.setattr(workers, 'catalog', lambda: rows)
    monkeypatch.setattr(workers, 'cooling', lambda _: '')
    assert [r['worker'] for r in produce.ladder()] == ['free', 'other-vendor', 'claude', 'same-harness']
    rows.remove(rows[3])
    assert [r['worker'] for r in produce.ladder()] == ['free', 'claude', 'same-vendor', 'same-harness']

@pytest.mark.parametrize('status, section', [('blocked', 'Questions'), ('split', 'Subtasks')])
def test_report_caps_questions_and_subtasks_and_keeps_seven_log_columns(tmp_path, status, section):
    log = tmp_path / 'delegations.tsv'
    c = {'work': 'test', 'goal': 'one\ttwo\nthree'}
    answer = f'## {section}\n' + 'x' * 1200 + 'over the limit'
    result, report = produce.report(c, status, [], answer, [], [], datetime.datetime.now(), log=log)
    assert result == status and report.splitlines()[-1] == 'x' * 1200
    row, = log.read_text(encoding='utf-8').splitlines()
    assert len(row.split('\t')) == 7 and row.split('\t')[-1] == 'one two three'
