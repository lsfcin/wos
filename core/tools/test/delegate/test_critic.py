# T1 delegate critic: cross-vendor pre-bring() review, rejection retry, tamper detection, and fail-closed verdicts.
import pathlib, subprocess
import pytest
import delegation, produce, sandbox, workers
from produce_helpers import CONTRACT, REPLY, _stub_guard, critic_routes, root  # noqa: F401

def test_critic_rows_filters_ineligible_workers_and_prioritizes_free_then_critic_jobs(monkeypatch):
    def row(worker, vendor='other', **options):
        return {'worker': worker, 'vendor': vendor, 'cost': 'subscription', 'job': 'coder', **options}

    rows = [row('same', 'author', cost='free'), row('unknown', '', cost='free'),
            row('costly', trap='EXTREME COST', cost='free'), row('depleted', depleted='2026-12-12'),
            row('cooling', cost='free'), row('claude', harness='claude', job='critic-high'),
            row('paid-coder'), row('paid-critic', job='critic-fast'), row('free-coder', cost='free'),
            row('free-critic', cost='free', job='critic-high')]
    monkeypatch.setattr(workers, 'cooling', lambda w: w == 'cooling')
    author = {'vendor': 'author'}
    assert [r['worker'] for r in produce.critic_rows(author, rows)] == [
        'free-critic', 'free-coder', 'paid-critic', 'paid-coder', 'claude']


@pytest.mark.parametrize('heading', [*delegation.LISTS, None])
def test_critic_passes_in_the_copy_before_bring(root, monkeypatch, critic_routes, heading):
    author, _ = critic_routes
    contract = CONTRACT if heading else CONTRACT.replace('attempt:', 'critic: always\nattempt:')
    answer = REPLY.replace(f'## {heading}\nnone', f'## {heading}\n- Check this') if heading else REPLY
    events = []
    bring = sandbox.bring

    def record_bring(copy, repo, paths):
        assert events == ['a', 'reviewer']
        events.append('bring')
        return bring(copy, repo, paths)

    def caller(worker, prompt, role, *, cwd, write, judge=None):
        copy = pathlib.Path(cwd)
        assert copy != root and not (root / 'artifact.txt').exists()
        events.append(worker)
        if worker == 'a':
            assert write and role == '-'
            (copy / 'artifact.txt').write_text('worker content\n', encoding='utf-8', newline='\n')
            return workers.Result(worker, 'm', 'ok', answer, 0.1)
        assert not write and role == 'critic'
        assert prompt.startswith('Review prefix\n\n')
        assert all(s in prompt for s in ('write an artifact', '## Write paths\nartifact.txt',
                                         '## Checks\ntest -f artifact.txt', '## Answer\ndone',
                                         '+++ b/artifact.txt\n+worker content'))
        for k in delegation.LISTS:
            assert (f'## {k}\n- Check this' in prompt) == (k == heading)
        assert (copy / 'artifact.txt').read_text(encoding='utf-8') == 'worker content\n'
        return workers.Result(worker, 'm', 'ok', '\n**Verdict: `PASS`**\nNo findings.', 0.1)

    monkeypatch.setattr(sandbox, 'bring', record_bring)
    status, report = produce.produced(contract, {'test'}, {'-': '', 'critic': 'Review prefix'},
                                      rows=[author], caller=caller, root=root)
    assert status == 'ok' and 'critic reviewer: pass' in report
    assert events == ['a', 'reviewer', 'bring']
    assert (root / 'artifact.txt').read_text(encoding='utf-8') == 'worker content\n'


def test_critic_rejection_preserves_dirty_artifact_and_retries_with_findings(root, monkeypatch, critic_routes):
    author, critic = critic_routes
    artifact = root / 'artifact.txt'
    artifact.write_text('pre-existing uncommitted edit\n', encoding='utf-8', newline='\n')
    contract = CONTRACT.replace('attempt:', 'critic: true\nattempt:')
    before, events = sandbox.snapshot(root), []
    bring = sandbox.bring

    def record_bring(copy, repo, paths):
        assert sandbox.snapshot(root) == before
        assert events == ['a', 'unavailable', 'reviewer', 'a', 'unavailable', 'reviewer']
        events.append('bring')
        return bring(copy, repo, paths)

    def caller(worker, prompt, role, *, cwd, write, judge=None):
        assert sandbox.snapshot(root) == before
        events.append(worker)
        if worker == 'a':
            n = events.count('a')
            if n == 2:
                assert '\n## Last Failure\ncritic (reviewer) rejected: Missing detail.\n' in prompt
            (pathlib.Path(cwd) / 'artifact.txt').write_text(f'attempt {n}\n', encoding='utf-8', newline='\n')
            return workers.Result(worker, 'm', 'ok', REPLY, 0.1)
        if worker == 'unavailable':
            return workers.Result(worker, 'm', 'quota', '', 0.1)
        assert not write and role == 'critic'
        text = ('verdict: fail\nMissing detail.' if events.count('reviewer') == 1 else 'verdict: pass')
        return workers.Result(worker, 'm', 'ok', text, 0.1)

    monkeypatch.setattr(sandbox, 'bring', record_bring)
    status, report = produce.produced(contract, {'test'}, {'-': ''}, rows=[author], caller=caller, root=root,
                                      critic_candidates=[critic, {**critic, 'worker': 'unavailable', 'cost': 'free'}])
    assert status == 'ok' and events[-1] == 'bring'
    assert all(s in report for s in ('critic unavailable: quota', 'critic (reviewer) rejected: Missing detail.',
                                     'critic reviewer: pass', 'a: ok on try 2'))
    assert artifact.read_text(encoding='utf-8') == 'attempt 2\n'


@pytest.mark.parametrize('keyword, classified_as, separator', [
    ('unauthorized', 'no-login', '\n'),
    ('rate limit', 'quota', ' - '),
])
def test_explicit_critic_failure_takes_priority_over_worker_classification(root, monkeypatch, critic_routes,
                                                                         keyword, classified_as, separator):
    author, critic = critic_routes
    contract = CONTRACT.replace('attempt: 1/2', 'critic: always\nattempt: 1/1')
    monkeypatch.setattr(sandbox, 'bring', lambda *args: pytest.fail('bring called after rejection'))
    finding = f'Handle {keyword} correctly.'

    def caller(worker, prompt, role, *, cwd, write, judge=None):
        if worker == 'a':
            (pathlib.Path(cwd) / 'artifact.txt').touch()
            return workers.Result(worker, 'm', 'ok', REPLY, 0.1)
        assert worker == 'reviewer', 'a rejection must stop the critic ladder'
        reply = f'**Verdict: `FAIL`**{separator}{finding}'
        status = workers.classify(0, reply)
        assert status == classified_as
        return workers.Result(worker, 'm', status, reply, 0.1)

    status, report = produce.produced(contract, {'test'}, {'-': ''}, rows=[author], caller=caller, root=root,
                                      critic_candidates=[critic, {**critic, 'worker': 'fallback'}])
    assert status == 'fail' and not (root / 'artifact.txt').exists()
    assert delegation.sections(report)['Last Failure'] == f'critic (reviewer) rejected: {finding}'


@pytest.mark.parametrize('mutation, reasons', [
    ('content', ['modified the copy: artifact.txt']),
    ('mode', ['modified the copy: artifact.txt']),
    ('paths', ['modified the copy: stray.txt']),
    ('git', ['could not verify the copy']),
    ('escape', ['sandbox escape: changed the real tree: base.txt']),
    ('escape-dirty', ['sandbox escape: changed the real tree: café.txt']),
    ('both', ['sandbox escape: changed the real tree: base.txt', 'modified the copy: artifact.txt']),
])
def test_critic_changes_stop_publication_and_retries(root, monkeypatch, critic_routes, mutation, reasons):
    author, critic = critic_routes
    contract = CONTRACT.replace('attempt:', 'critic: always\nattempt:')
    monkeypatch.setattr(sandbox, 'bring', lambda *args: pytest.fail('bring called after critic changed files'))
    events = []
    if mutation == 'escape-dirty':
        (root / 'café.txt').write_text('pre-existing edit\n', encoding='utf-8', newline='\n')

    def caller(worker, prompt, role, *, cwd, write, judge=None):
        events.append(worker)
        copy = pathlib.Path(cwd)
        if worker == 'a':
            (copy / 'artifact.txt').write_text('checked content\n', encoding='utf-8', newline='\n')
            return workers.Result(worker, 'm', 'ok', REPLY, 0.1)
        assert worker == 'reviewer'
        if mutation in ('content', 'both'):
            (copy / 'artifact.txt').write_text('unreviewed content\n', encoding='utf-8', newline='\n')
        if mutation == 'mode':
            (copy / 'artifact.txt').chmod(0o400)
        if mutation == 'paths':
            (copy / 'stray.txt').touch()
        if mutation == 'git':
            (copy / '.git').rename(copy / 'renamed-git')
        if mutation in ('escape', 'both'):
            (root / 'base.txt').write_text('critic escape\n', encoding='utf-8', newline='\n')
        if mutation == 'escape-dirty':
            (root / 'café.txt').write_text('critic escape\n', encoding='utf-8', newline='\n')
        if mutation == 'both':
            return workers.Result(worker, 'm', 'timeout', '', 0.1)
        return workers.Result(worker, 'm', 'ok', 'verdict: pass', 0.1)

    status, report = produce.produced(contract, {'test'}, {'-': ''},
                                      rows=[author, {**author, 'worker': 'next-author'}], caller=caller, root=root,
                                      critic_candidates=[critic, {**critic, 'worker': 'fallback'}])
    assert status == 'fail' and not (root / 'artifact.txt').exists()
    assert events == ['a', 'reviewer']
    failure = delegation.sections(report)['Last Failure']
    assert failure.startswith('critic (reviewer) ') and all(reason in failure for reason in reasons)
