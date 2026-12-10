# T1 delegate contract: frontmatter parsing, read-only v0 guards, bounded context, and return cutting.
import importlib.machinery
import importlib.util

import pytest

import delegation
import workers

GOOD = '''---
goal: "Find what breaks: a colon in a command must survive"
work: review
role: critic
read_paths: [a.md]
write_paths: []
checks: []
attempt: 1/2
return: answer
---
## Context
The proposal is in a.md.
'''

def test_a_contract_reads_as_its_frontmatter_and_sections():
    c = delegation.parse(GOOD)
    assert c['goal'].endswith('a colon in a command must survive') and c['attempt'] == (1, 2)
    assert c['budget_tokens'] == 75_000
    assert c['sections'] == {'Context': 'The proposal is in a.md.'}

def test_a_file_without_frontmatter_is_not_a_contract():
    assert delegation.is_contract('Review this plan: ...') is False and delegation.is_contract(GOOD) is True

@pytest.mark.parametrize('change, error', [
    (('write_paths: []', 'write_paths: [x.py]'), 'read-only'),
    (('checks: []', 'checks: [pytest -q]'), 'checks'),
    (('return: answer', 'return: patch'), 'answer'),
    *[(('return: answer', f'return: answer\nbudget_tokens: {value}'), 'budget_tokens')
      for value in ('999', '1000.5', 'true', '"2000"', 'null')],
    (('work: review', 'work: dance'), 'work'),
    (('role: critic', 'role: poet'), 'role'),
    (('attempt: 1/2', 'attempt: 2/2'), 'Last Failure'),
    (('attempt: 1/2', 'attempt: 3/2'), 'attempt'),
])
def test_v0_refuses_what_a_read_only_answer_cannot_keep(change, error):
    with pytest.raises(ValueError, match=error):
        delegation.validate(delegation.parse(GOOD.replace(*change)), works={'review'}, roles={'critic'})

def test_a_retry_carries_its_last_failure():
    c = delegation.parse(GOOD.replace('attempt: 1/2', 'attempt: 2/2') + '## Last Failure\nstatus: fail — no verdict\n')
    delegation.validate(c, works={'review'}, roles={'critic'})
    assert 'no verdict' in delegation.prompt(c, '', [])

def test_context_is_inlined_under_its_budget_and_pointed_at_above_it(tmp_path):
    (tmp_path / 'small.md').write_text('tiny', encoding='utf-8', newline='\n')
    (tmp_path / 'big.md').write_text('x' * 500, encoding='utf-8', newline='\n')
    inline, by_path = delegation.bundle(['small.md', 'big.md'], tmp_path, budget=100)
    assert '### small.md\ntiny' in inline and by_path == ['big.md']
    with pytest.raises(ValueError, match='missing.md'):
        delegation.bundle(['missing.md'], tmp_path, budget=100)

def test_the_stable_prefix_comes_first_and_the_task_last():
    p = delegation.prompt(delegation.parse(GOOD), '### a.md\nbody', ['big.md'])
    assert p.startswith(delegation.RETURN_FORMAT) and p.index(delegation.RETURN_FORMAT[-20:]) < p.index('a colon in a command')
    assert p.index('a colon in a command') < p.index('### a.md') and 'big.md' in p

def test_a_return_is_read_and_a_non_empty_list_asks_for_review():
    r = delegation.read('status: ok\n## Answer\nfine\n## Assumptions\n- the tests pass\n## Unverified\nnone\n## Left untouched\n- none\n')
    assert (r['status'], r['check'], r['review']) == ('ok', '-', True)
    assert delegation.read('status: ok\n## Answer\nfine\n## Assumptions\nnone\n## Unverified\nnone\n## Left untouched\nnone\n')['review'] is False

def test_a_return_without_a_status_or_its_lists_is_bad_format():
    assert delegation.read('Looks good to me.')['check'] == 'bad-format'
    assert delegation.read('status: maybe\n## Answer\nx')['check'] == 'bad-format'
    assert delegation.read('status: blocked\n## Answer\nx\n## Questions\n- which branch?')['check'] == 'bad-format'

def test_the_cut_keeps_every_fixed_field_and_points_at_the_full_answer():
    text = 'status: ok\n## Answer\n' + 'word ' * 4000 + '\n## Assumptions\n- one\n## Unverified\nnone\n## Left untouched\nnone\n'
    out = delegation.cut(text, limit=1500, full='outputs/delegate/x.md')
    assert len(out) <= 1500 * delegation.CHARS_PER_TOKEN
    assert out.startswith('status: ok') and '- one' in out and '## Left untouched' in out and 'outputs/delegate/x.md' in out
    assert delegation.cut('status: ok\nshort', limit=1500, full='f') == 'status: ok\nshort'

@pytest.mark.parametrize('limit', [16, 32, 1500])
def test_cut_caps_the_full_reply_when_assumptions_alone_overflow(limit):
    text = 'status: ok\n## Answer\nshort\n## Assumptions\n' + 'x' * 10000 + '\n## Left untouched\nnone'
    out = delegation.cut(text, limit=limit, full='full.md')
    assert len(out) <= limit * delegation.CHARS_PER_TOKEN
    assert out.startswith('status: ok') and out.endswith('none')
    assert out.count('\n[… cut — the full answer: full.md]\n') == 1

def test_a_subheading_inside_the_answer_stays_in_the_answer_and_is_cut_with_it():
    # argon's review of this file, 2026-11-26: any `## ` line used to end the Answer.
    text = 'status: ok\n## Answer\nintro\n## Finding 1\n' + 'word ' * 4000 + '\n## Assumptions\nnone\n## Unverified\nnone\n## Left untouched\nnone\n'
    assert 'Finding 1' in delegation.sections(text)['Answer']
    assert len(delegation.cut(text, limit=1500, full='f')) <= 1500 * delegation.CHARS_PER_TOKEN

def test_a_blocked_return_counts_its_questions_not_its_search_notes():
    lists = '## Assumptions\nnone\n## Unverified\nnone\n## Left untouched\nnone\n'
    ok = 'status: blocked\n## Answer\nx\n## Questions\nSearched core/ and git log.\n- Which branch?\n- Which repo?\n' + lists
    assert delegation.read(ok)['check'] == '-'
    assert delegation.read(ok.replace('- Which branch?\n- Which repo?\n', ''))['check'] == 'bad-format'

def test_a_status_in_bold_or_capitals_and_none_in_its_variants_read_as_meant():
    r = delegation.read('**Status:** OK\n## Answer\nx\n## Assumptions\n- none.\n## Unverified\n* (none)\n## Left untouched\nN/A\n')
    assert (r['status'], r['check'], r['review']) == ('ok', '-', False)
    assert delegation.read('status: ok\n## Answer\n\n## Assumptions\nnone\n## Unverified\nnone\n## Left untouched\nnone\n')['check'] == 'bad-format'

def test_write_forbids_blocking_on_missing_sandbox_services_and_prompt_includes_deadline():
    assert 'Do NOT return status: blocked' in delegation.WRITE
    assert 'loopback' in delegation.WRITE and 'browser' in delegation.WRITE and '## Unverified' in delegation.WRITE
    c = delegation.parse(GOOD)
    assert 'deadline:' not in delegation.prompt(c, '', [])
    assert 'budget: ~75000 tokens' in delegation.prompt(c, '', [])
    c = delegation.parse(GOOD.replace('return: answer', 'return: answer\nbudget_tokens: 1000'))
    delegation.validate(c, {'review'}, {'critic'})
    with_deadline = delegation.prompt(c, '', [], timeout=300)
    assert 'budget: ~1000 tokens' in with_deadline and 'Return status: split early' in with_deadline
    assert 'work: review  (attempt 1 of 2)\ndeadline: 300s\n' in with_deadline

def test_outside_accepts_exact_paths_and_directory_prefixes():
    paths = ['artifact.txt', 'dir/x', 'dirx/y', 'artifact.txt.bak']
    assert delegation.outside(paths, ['artifact.txt', 'dir/']) == ['dirx/y', 'artifact.txt.bak']

def test_validate_requires_checks_for_artifacts_and_refuses_writes_for_answers():
    artifact = delegation.parse(GOOD.replace('return: answer', 'return: artifact')
                                .replace('write_paths: []', 'write_paths: [artifact.txt]')
                                .replace('checks: []', 'checks: [test -f artifact.txt]'))
    with pytest.raises(ValueError, match='artifact needs write_paths and checks'):
        delegation.validate({**artifact, 'checks': []}, {'review'}, {'critic'})
    with pytest.raises(ValueError, match='answer is read-only'):
        delegation.validate({**artifact, 'return': 'answer', 'checks': []}, {'review'}, {'critic'})
    delegation.validate(artifact, {'review'}, {'critic'})

def test_failure_names_the_outside_path_and_exit_code_within_its_limit():
    outside = ['stray.txt']
    command = 'test -f artifact.txt'
    evidence = delegation.failure(outside, [(command, 7, 'missing')], outside, limit=160)
    assert 'stray.txt' in evidence
    assert 'exit 7' in evidence
    assert len(evidence) <= 160
    long_evidence = delegation.failure(outside, [(command, 7, 'x' * 200)], outside, limit=80)
    assert len(long_evidence) <= 80


ANSWER_CONTRACT = '---\ngoal: say whether the plan holds\nwork: review\nrole: critic\nread_paths: [{path}]\nreturn: answer\n---\n## Context\nA plan.\n'
FORMATTED = ('status: ok\n## Answer\n' + 'It holds. ' * 1000 + '\n## Assumptions\n- the tests pass\n'
             '## Unverified\nnone\n## Left untouched\nnone\n')

def _tool():
    path = workers.ROOT / 'core/tools/delegate/ask'
    loader = importlib.machinery.SourceFileLoader('panel_ask', str(path))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader('panel_ask', loader))
    loader.exec_module(module)
    return module

def _rows(*pairs):
    return [{'worker': w, 'vendor': v} for w, v in pairs]

def _judging(answer):
    """A fake workers.call that, like the real one, runs the judge on an ok answer."""
    seen = []

    def call(worker, prompt, role='-', judge=None):
        seen.append((worker, role, prompt, judge(answer) if judge else ''))
        return workers.Result(worker, 'm', 'ok', answer, 0.1)
    call.seen = seen
    return call

def test_a_contract_goes_to_the_worker_framed_and_comes_back_cut_with_the_full_answer_kept(tmp_path, monkeypatch):
    (tmp_path / 'plan.md').write_text('step one', encoding='utf-8', newline='\n')
    caller, out = _judging(FORMATTED), tmp_path / 'full.md'
    who, text, full = _tool().delegated(ANSWER_CONTRACT.format(path='plan.md'), _rows(('argon', 'google')), str(out), caller, tmp_path)
    worker, role, prompt, check = caller.seen[0]
    assert (worker, role, check) == ('argon', 'critic', '-')
    assert prompt.startswith(_tool().ROLES['critic']) and '### plan.md\nstep one' in prompt
    assert full == out and out.read_text(encoding='utf-8') == FORMATTED + '\n'
    assert 'review needed' in text and '- the tests pass' in text and str(out) in text and len(text) < len(FORMATTED)

def test_a_free_text_answer_to_a_contract_is_logged_bad_format(tmp_path, monkeypatch):
    (tmp_path / 'plan.md').write_text('x', encoding='utf-8', newline='\n')
    caller = _judging('Looks fine to me. ' * 40)
    _, text, _ = _tool().delegated(ANSWER_CONTRACT.format(path='plan.md'), _rows(('argon', 'google')), str(tmp_path / 'o.md'), caller, tmp_path)
    assert caller.seen[0][3] == 'bad-format' and 'check bad-format' in text

def test_context_over_budget_goes_only_to_a_worker_that_reads_files_else_blocked(tmp_path, monkeypatch):
    (tmp_path / 'big.md').write_text('x' * 20000, encoding='utf-8', newline='\n')
    rows = [{'worker': 'ollama', 'vendor': 'meta', 'tools': 'text'}, {'worker': 'codex', 'vendor': 'openai', 'tools': 'tools'}]
    caller = _judging(FORMATTED)
    _tool().delegated(ANSWER_CONTRACT.format(path='big.md'), rows, str(tmp_path / 'o.md'), caller, tmp_path)
    assert [s[0] for s in caller.seen] == ['codex'] and 'big.md' in caller.seen[0][2] and 'x' * 100 not in caller.seen[0][2]
    with pytest.raises(SystemExit, match='status: blocked'):
        _tool().delegated(ANSWER_CONTRACT.format(path='big.md'), rows[:1], str(tmp_path / 'o.md'), caller, tmp_path)
