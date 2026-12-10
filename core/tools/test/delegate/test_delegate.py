# T1 delegate/ask: a spent quota or a broken call falls to the next model, the first verdict wins, none at all stops with every reason, and a debate never gives two roles to one vendor. Models faked.
import json

import pytest

import workers
from test_delegation import _rows, _tool

CODEX_LIMIT = "ERROR: You've hit your usage limit. Upgrade to Pro or try again at 4:31 PM."
AGY_QUOTA = 'Error: Individual quota reached. Resets in 73h6m3s.\nAGY_ERROR: {"status":"RESOURCE_EXHAUSTED"}'

@pytest.fixture(autouse=True)
def _admission_reads_no_machine(monkeypatch, tmp_path):
    import worker_guard
    monkeypatch.setattr(worker_guard, 'memory', lambda: None)
    monkeypatch.setattr(worker_guard, 'SLOTS', tmp_path / 'slots')

def _caller(answers: dict):
    asked = []

    def call(worker, prompt, role='-'):
        asked.append((worker, role))
        code, text = answers[worker]
        return workers.Result(worker, 'm', workers.classify(code, text), text, 0.1)
    call.asked = asked
    return call

def test_a_spent_quota_falls_to_the_next_model_and_names_the_one_that_answered():
    rows = _rows(('codex', 'openai'), ('argon', 'google'), ('deepseek', 'deepseek'))
    caller = _caller({'codex': (1, CODEX_LIMIT), 'argon': (0, AGY_QUOTA), 'deepseek': (0, 'Verdict: 9/10')})
    r, _, misses = _tool().ask('q', rows, caller)
    assert (r.worker, r.text) == ('deepseek', 'Verdict: 9/10')
    assert [m.split(':')[0] for m in misses] == ['codex', 'argon']
    assert all(': quota:' in m for m in misses)

def test_a_broken_call_is_unknown_or_missing_never_quota():
    assert workers.classify(127, 'codex not found') == 'missing'
    assert workers.classify(1, 'Unexpected server error') == 'unknown'
    assert workers.classify(124, 'timed out after 900 s') == 'timeout'

def test_no_model_answering_stops_with_every_reason():
    rows = _rows(('codex', 'openai'), ('flash', 'google'))
    with pytest.raises(SystemExit, match='(?s)codex: quota.*flash: unknown'):
        _tool().ask('q', rows, _caller({'codex': (1, CODEX_LIMIT), 'flash': (0, '')}))

def test_a_debate_gives_each_role_to_a_different_vendor():
    rows = _rows(('argon', 'google'), ('flash', 'google'), ('deepseek', 'deepseek'), ('codex', 'openai'))
    caller = _caller({w: (0, f'{w} says') for w in ('argon', 'flash', 'deepseek', 'codex')})
    who, text = _tool().debate('q', rows, caller)
    assert caller.asked == [('argon', 'advocate'), ('deepseek', 'opponent'), ('codex', 'mediator')]
    assert who == 'debate: google, deepseek, openai' and 'flash' not in text

def test_a_binary_off_path_is_found_where_the_vendor_installs_it(tmp_path, monkeypatch):
    exe = tmp_path / 'codex'
    exe.write_text('#!/bin/sh\n', encoding='utf-8', newline='\n')
    exe.chmod(0o755)
    monkeypatch.delenv('CODEX', raising=False)
    monkeypatch.setattr(workers.shutil, 'which', lambda name: None)
    monkeypatch.setitem(workers.PLACES, 'codex', ('CODEX', (str(exe),)))
    assert workers.find('codex') == str(exe)
    monkeypatch.setitem(workers.PLACES, 'codex', ('CODEX', (str(tmp_path / 'missing'),)))
    assert workers.find('codex') is None

def _shell_worker(tmp_path, monkeypatch, name, script):
    exe = tmp_path / name.lower()
    exe.write_text(f'#!/bin/sh\n{script}\nexit 0\n', encoding='utf-8', newline='\n')
    exe.chmod(0o755)
    monkeypatch.setenv(name, str(exe))

def test_a_worker_whose_id_the_harness_stopped_offering_is_not_live(tmp_path, monkeypatch):
    _shell_worker(tmp_path, monkeypatch, 'OPENCODE', '[ "$1" = models ] && printf "opencode/kept-free\\nother/x\\n"')
    row = lambda i: {'harness': 'opencode', 'id': i}  # noqa: E731
    offers = {}
    assert workers.live(row('opencode/kept-free'), offers) == 'ok'
    assert workers.live(row('opencode/gone-free'), offers) == 'opencode/gone-free no longer offered'
    assert offers == {'opencode': {'opencode/kept-free', 'other/x'}}
    _shell_worker(tmp_path, monkeypatch, 'CODEX', '')
    monkeypatch.setenv('CODEX_HOME', str(tmp_path / 'no-home'))
    assert workers.live({'harness': 'codex', 'id': 'anything'}) == 'ok'

def test_codex_offers_the_union_of_its_binary_catalog_and_its_account_cache(tmp_path, monkeypatch):
    _shell_worker(tmp_path, monkeypatch, 'CODEX',
                  """[ "$1" = debug ] && printf '{"models":[{"slug":"built-in"}]}\\nWARN noise\\n'""")
    (tmp_path / 'models_cache.json').write_text('{"models":[{"slug":"sent","visibility":"hide"}]}',
                                                encoding='utf-8', newline='\n')
    monkeypatch.setenv('CODEX_HOME', str(tmp_path))
    assert workers.offered('codex') == {'built-in', 'sent'}
    assert workers.live({'harness': 'codex', 'id': 'gone'}) == 'gone no longer offered'

def test_every_declared_worker_has_a_model_id_and_the_chain_is_ordered():
    assert all(r['id'] and r['id'] != '-' for r in workers.catalog())
    positions = [int(r['chain']) for r in workers.chain()]
    assert positions == sorted(positions) and len(set(positions)) == len(positions)

def test_a_timeout_kills_the_whole_process_group():
    code, text = workers.run(['sh', '-c', 'sleep 30 & sleep 30'], timeout=1)
    assert code == 124 and 'timed out' in text

def _log(tmp_path, monkeypatch, rows):
    log = tmp_path / 'workers.tsv'
    log.write_text(''.join('\t'.join(r) + '\n' for r in rows), encoding='utf-8', newline='\n')
    monkeypatch.setattr(workers, 'LOG', log)
    return log

def test_a_deadline_is_three_p90s_of_the_ok_calls_bounded_and_the_ceiling_under_five(tmp_path, monkeypatch):
    ok = lambda w, s: ['2026-11-20T10:00', w, 'm', '-', 'ok', str(s), '']  # noqa: E731
    _log(tmp_path, monkeypatch, [ok('fast', 10)] * 9 + [ok('fast', 20)] + [ok('slow', 400)] * 6
         + [ok('few', 5)] * 4 + [['2026-11-20T10:00', 'fast', 'm', '-', 'timeout', '900', 'x', 'timeout']])
    assert workers.deadline('fast') == 120          # 3 × p90 = 3 × ~20 < floor
    assert workers.deadline('slow') == 900          # 3 × 400 > ceiling
    assert workers.deadline('few') == 900           # under 5 ok calls: the ceiling
    assert workers.deadline('never') == 900

def test_a_deadline_counts_only_the_calls_in_the_same_role(tmp_path, monkeypatch):
    ok = lambda role, s: ['2026-11-20T10:00', 'codex', 'm', role, 'ok', str(s), '']  # noqa: E731
    _log(tmp_path, monkeypatch, [ok('critic', 30)] * 10 + [ok('coder', 280)] * 5)
    assert workers.deadline('codex', 'critic') == 120   # short verdicts keep a short deadline
    assert workers.deadline('codex', 'coder') == 840    # a draft is never cut by a verdict's p90
    assert workers.deadline('codex', 'gatherer') == 900

def test_the_deadline_reaches_every_adapter(monkeypatch):
    seen = []
    monkeypatch.setattr(workers, 'run', lambda cmd, cwd=None, timeout=0: seen.append(timeout) or (0, 'x' * 500))
    for adapter in workers.ADAPTERS.values():
        adapter('/bin/true', 'm', 'q', '/tmp', 7)
    assert seen == [7] * len(workers.ADAPTERS)

def test_a_hung_worker_ends_at_its_deadline(tmp_path, monkeypatch):
    _log(tmp_path, monkeypatch, [])
    monkeypatch.setattr(workers, 'catalog', lambda: [{'worker': 'hung', 'harness': 'fake', 'id': 'm'}])
    monkeypatch.setattr(workers, 'find', lambda h: '/bin/sh')
    monkeypatch.setattr(workers, 'deadline', lambda w, role='-': 1)
    monkeypatch.setitem(workers.ADAPTERS, 'fake',
                        lambda exe, model, prompt, cwd, timeout, write=False: workers.run([exe, '-c', 'sleep 30'], timeout=timeout))
    r = workers.call('hung', 'q')
    assert r.status == 'timeout' and r.seconds < 10

def test_a_debate_keeps_the_answers_it_got_and_names_the_role_that_was_missing():
    rows = _rows(('argon', 'google'), ('deepseek', 'deepseek'))
    caller = _caller({'argon': (0, 'argon says'), 'deepseek': (124, 'timed out after 900 s')})
    who, text = _tool().debate('q', rows, caller)
    assert 'argon says' in text and 'missing: opponent, mediator' in who
    assert 'deepseek: timeout' in text

def test_every_log_line_carries_a_check_derived_from_its_status_and_old_lines_still_count(tmp_path, monkeypatch):
    legacy = ['2026-11-20T10:00', 'a', 'm', '-', 'ok', '3.0', '']
    log = _log(tmp_path, monkeypatch, [legacy, legacy + ['-']])
    for status in ('ok', 'timeout', 'quota', 'unknown'):
        workers.record(workers.Result('a', 'm', status, 'x' * 500 if status == 'ok' else 'why', 1.0))
    lines = [l.split('\t') for l in log.read_text(encoding='utf-8').splitlines()]
    assert [line[7:] for line in lines[2:]] == [[check, '-', '-'] for check in ('-', 'timeout', 'infra', 'infra')]
    assert workers.tally()['a'][0] == 6
    workers.record(workers.Result('a', 'm', 'ok', '', 1.0))
    workers.record(workers.Result('a', 'm', 'ok', 'free text', 1.0), check='bad-format')
    assert [l.split('\t')[7] for l in log.read_text(encoding='utf-8').splitlines()[-2:]] == ['empty', 'bad-format']
    assert workers.cooling('a', '2026-11-20T10:05') == ''

@pytest.fixture
def fake_worker(tmp_path, monkeypatch):
    log = _log(tmp_path, monkeypatch, [])
    monkeypatch.setattr(workers, 'find', lambda _: '/bin/fake')

    def use(harness, run):
        monkeypatch.setattr(workers, 'catalog', lambda: [{'worker': 'a', 'harness': harness, 'id': 'm'}])
        monkeypatch.setattr(workers, 'run', run)
        return log
    return use

@pytest.mark.parametrize('harness', ['opencode', 'ollama'])
def test_only_external_calls_block_and_log_outbound_secrets(fake_worker, harness):
    def run(*args, **kwargs):
        assert harness == 'ollama', 'the outbound worker was started'
        return 0, 'local answer'

    log = fake_worker(harness, run)
    secret = 'sk-' + 'x' * 24
    result = workers.call('a', secret)
    assert result.status == ('ok' if harness == 'ollama' else 'secret-blocked')
    row = log.read_text(encoding='utf-8').rstrip('\n').split('\t')
    assert row[4] == result.status and row[-2:] == ['-', '-']
    assert secret not in result.text and secret not in row[6]
    if harness != 'ollama':
        assert result.seconds == 0.0 and 'OpenAI key' in result.text

def test_opencode_usage_is_summed_and_logged(fake_worker):
    events = [
        {'type': 'step_finish', 'part': {'tokens': {'input': 5, 'output': 2, 'cache': {'read': 11, 'write': 3}}}},
        {'type': 'usage', 'usage': {'input_tokens': 1.0, 'output_tokens': 'n/a', 'cached_tokens': 2, 'cache_write': True}},
        {'type': 'step_finish', 'tokens': {'input': 0, 'output': 4, 'cache_read': 1}},
        {'type': 'text', 'part': {'text': 'done'}},
    ]
    stream = '\n'.join(['banner', 'null', *(json.dumps(event) for event in events)])
    log = fake_worker('opencode', lambda *a, **kw: (0, stream))
    result = workers.call('a', 'safe prompt')
    assert (result.status, result.text, result.tokens, result.cached_tokens) == ('ok', 'done', 29, 14)
    assert log.read_text(encoding='utf-8').splitlines()[0].split('\t')[-2:] == ['29', '14']
