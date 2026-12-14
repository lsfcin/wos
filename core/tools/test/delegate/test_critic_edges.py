# T1 delegate critic edges: diff truncation visibility, fail-closed outages, explicit auto-skip, and contract validation.
import pathlib
import pytest
import delegation, produce, sandbox, workers
from produce_helpers import CONTRACT, REPLY, _stub_guard, critic_routes, root  # noqa: F401

@pytest.mark.parametrize('large_untracked', [False, True])
def test_critic_prompt_keeps_untracked_tail_visible_when_the_diff_exceeds_the_limit(root, critic_routes,
                                                                                  large_untracked):
    author, _ = critic_routes
    contract = (CONTRACT.replace('write_paths: [artifact.txt]', 'write_paths: [base.txt, z-artifact.txt]')
                .replace('test -f artifact.txt', 'test -f z-artifact.txt')
                .replace('attempt:', 'critic: always\nattempt:'))

    def caller(worker, prompt, role, *, cwd, write, judge=None):
        if worker == 'a':
            copy = pathlib.Path(cwd)
            (copy / 'base.txt').write_text('long tracked line\n' * (1 if large_untracked else 1000),
                                           encoding='utf-8', newline='\n')
            (copy / 'z-artifact.txt').write_text('untracked evidence\n' * (1000 if large_untracked else 1),
                                                 encoding='utf-8', newline='\n')
            return workers.Result(worker, 'm', 'ok', REPLY, 0.1)
        assert worker == 'reviewer'
        diff = prompt.split('## Diff\n', 1)[1]
        assert diff.startswith('Changed files (2): ["base.txt", "z-artifact.txt"]\n')
        assert '+++ b/z-artifact.txt\n+untracked evidence\n' in diff
        assert '+long tracked line\n' in diff
        truncated = 'z-artifact.txt' if large_untracked else 'base.txt'
        assert diff.splitlines()[-1] == f'[… diff truncated. Incomplete or omitted patches: ["{truncated}"]]'
        assert len(diff) <= 12000
        return workers.Result(worker, 'm', 'ok', 'verdict: pass', 0.1)

    status, _ = produce.produced(contract, {'test'}, {'-': ''}, rows=[author], caller=caller, root=root)
    assert status == 'ok'


@pytest.mark.parametrize('critics, reply, failure', [
    (True, 'No issues.', 'critic (reviewer) rejected: No issues.'),
    (True, 'verdict: looks fine', 'critic (reviewer) rejected: critic did not return verdict: pass'),
    (True, 'verdict: pass\nverdict: fail\nA defect.', 'critic (reviewer) rejected: A defect.'),
    (True, None, 'critic unavailable (reviewer: timeout)'),
    (False, None, 'critic unavailable (no cross-vendor critic available)'),
])
def test_required_critic_fails_closed(root, monkeypatch, critic_routes, critics, reply, failure):
    author, critic = critic_routes
    if not critics:
        monkeypatch.setattr(workers, 'catalog', lambda: [author])
    contract = CONTRACT.replace('attempt: 1/2', 'critic: always\nattempt: 1/1')
    monkeypatch.setattr(sandbox, 'bring', lambda *args: pytest.fail('bring called without a pass'))

    def caller(worker, prompt, role, *, cwd, write, judge=None):
        if worker == 'a':
            (pathlib.Path(cwd) / 'artifact.txt').write_text('unpublished\n', encoding='utf-8', newline='\n')
            return workers.Result(worker, 'm', 'ok', REPLY, 0.1)
        assert critics and worker == critic['worker']
        return workers.Result(worker, 'm', 'timeout' if reply is None else 'ok', reply or '', 0.1)

    status, report = produce.produced(contract, {'test'}, {'-': ''}, rows=[author], caller=caller, root=root)
    assert status == 'fail' and not (root / 'artifact.txt').exists()
    kept = pathlib.Path(next(line.split()[1] for line in report.splitlines() if line.startswith('kept: ')))
    try:
        assert delegation.sections(report)['Last Failure'] == failure
        assert (kept / 'artifact.txt').is_file()
    finally:
        sandbox.drop(kept)


@pytest.mark.parametrize('setting', ['never', 'false'])
def test_critic_never_skips_catalog_lookup(root, monkeypatch, setting):
    monkeypatch.setattr(workers, 'catalog', lambda: pytest.fail('unexpected critic catalog lookup'))
    author = {'worker': 'a', 'vendor': 'author'}
    contract = CONTRACT.replace('attempt:', f'critic: {setting}\nattempt:')

    def caller(worker, prompt, role, *, cwd, write, judge):
        assert worker == 'a' and write
        (pathlib.Path(cwd) / 'artifact.txt').touch()
        return workers.Result(worker, 'm', 'ok', REPLY.replace('## Assumptions\nnone', '## Assumptions\n- review'), 0.1)

    status, report = produce.produced(contract, {'test'}, {'-': ''}, rows=[author], caller=caller, root=root)
    assert status == 'ok' and 'critic' not in report


@pytest.mark.parametrize('author_vendor', [{}, {'vendor': 'author'}], ids=['unknown', 'same-vendor'])
def test_auto_reports_when_no_cross_vendor_critic_is_eligible(root, monkeypatch, critic_routes, author_vendor):
    author, critic = critic_routes
    author = {'worker': author['worker'], **author_vendor}
    candidates = [{**critic, 'vendor': 'author'}] if author_vendor else [critic]
    monkeypatch.setattr(workers, 'catalog', lambda: candidates)
    answer = REPLY.replace('## Assumptions\nnone', '## Assumptions\n- review')

    def caller(worker, prompt, role, *, cwd, write, judge):
        assert worker == 'a' and write
        (pathlib.Path(cwd) / 'artifact.txt').touch()
        return workers.Result(worker, 'm', 'ok', answer, 0.1)

    status, report = produce.produced(CONTRACT, {'test'}, {'-': ''}, rows=[author], caller=caller, root=root)
    assert status == 'ok'
    assert 'critic: skipped (no eligible cross-vendor critic)' in report
    assert (root / 'artifact.txt').is_file()


@pytest.mark.parametrize('mode', ['always', 'auto'])
def test_critic_outages_fail_closed_with_unavailability_evidence(root, monkeypatch, critic_routes, mode):
    author, critic = critic_routes
    contract = CONTRACT.replace('attempt:', f'critic: {mode}\nattempt:')
    answer = REPLY.replace('## Assumptions\nnone', '## Assumptions\n- review')
    outcomes = {'reviewer': 'no-login', 'quota-reviewer': 'quota', 'slow-reviewer': 'timeout'}
    critics = [{**critic, 'worker': worker} for worker in outcomes]
    events = []
    monkeypatch.setattr(sandbox, 'bring', lambda *args: pytest.fail('bring called during critic outage'))

    def caller(worker, prompt, role, *, cwd, write, judge=None):
        events.append(worker)
        if worker == 'a':
            (pathlib.Path(cwd) / 'artifact.txt').touch()
            return workers.Result(worker, 'm', 'ok', answer, 0.1)
        return workers.Result(worker, 'm', outcomes[worker], '', 0.1)

    status, report = produce.produced(contract, {'test'}, {'-': ''}, rows=[author], caller=caller, root=root,
                                      critic_candidates=critics)
    assert status == 'fail' and not (root / 'artifact.txt').exists()
    assert events == ['a', *outcomes]
    assert 'rejected' not in report
    assert delegation.sections(report)['Last Failure'] == (
        'critic unavailable (reviewer: no-login, quota-reviewer: quota, slow-reviewer: timeout)'
    )


def test_contract_validates_the_critic_mode():
    assert delegation.parse(CONTRACT)['critic'] == 'auto'
    assert delegation.parse(CONTRACT.replace('attempt:', 'critic: false\nattempt:'))['critic'] == 'never'
    assert delegation.parse(CONTRACT.replace('attempt:', 'critic: true\nattempt:'))['critic'] == 'always'
    invalid = delegation.parse(CONTRACT.replace('attempt:', 'critic: sometimes\nattempt:'))
    with pytest.raises(ValueError, match='critic must be auto, always or never'):
        delegation.validate(invalid, {'test'}, {'-'})


