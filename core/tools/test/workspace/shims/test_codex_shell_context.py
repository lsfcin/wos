# Codex pipelines and command lists reach the facade tracker and D3 shell tracker.
import json
import uuid

import pytest

from conftest import WORKSPACE_ROOT
from hook_input import load_facades
from test_codex_shim import module, run_hook


@pytest.mark.parametrize('command', [
    'cat module/__init__.py | head -n 20',
    'cd module && cat __init__.py 2>/dev/null',
    'cat module/__init__.py && cat module/helper.py',
    'cat module/__init__.py; cat module/helper.py',
])
def test_codex_compound_shell_tracks_facade_and_delivers_d3(tmp_path, command, monkeypatch):
    module = tmp_path / 'module'
    module.mkdir()
    facade = module / '__init__.py'
    for path in (facade, module / 'CONTEXT.md', module / 'helper.py'):
        path.write_text('# Test\n', encoding='utf-8', newline='\n')
    log = tmp_path / 'ctx.jsonl'
    sid = f'codex-d3-{uuid.uuid4().hex[:12]}'
    monkeypatch.setenv('WOS_CTX_LOG', str(log))
    monkeypatch.setenv('WOS_CTX_LOG_ALLOW_PYTEST', '1')
    monkeypatch.setenv('WOS_CTX_LOG_SESSION', sid)
    payload = {'hook_event_name': 'PostToolUse', 'tool_name': 'exec_command',
               'tool_input': {'cmd': command}, 'tool_response': {'exit_code': 0}, 'session_id': sid}
    table = WORKSPACE_ROOT / 'core/hooks/gates.txt'
    result = run_hook(payload, tmp_path, table)
    assert result.returncode == 0, result.stderr
    body = json.loads(result.stdout)['hookSpecificOutput']['additionalContext']
    assert body.count('[WOS context — module/CONTEXT.md') == 1
    assert str(facade) in load_facades(sid)
    rows = [json.loads(line) for line in log.read_text(encoding='utf-8').splitlines()]
    assert [(row['source'], row['paths']) for row in rows] == [('shell', ['module/CONTEXT.md'])]


def test_codex_pre_tool_leaves_piped_cat_intact(tmp_path):
    source = tmp_path / 'module.py'
    source.write_text('# Module\nvalue = 42\n', encoding='utf-8', newline='\n')
    table = tmp_path / 'gates.txt'
    table.write_text('pre\tread\t20\tread/pre-read.py\tblocks\tinterface-first-reads\n',
                     encoding='utf-8', newline='\n')
    result = run_hook({'tool_name': 'exec_command', 'tool_input': {'command': 'cat module.py | head -n 20'}},
                      tmp_path, table)
    assert result.returncode == 0 and not result.stdout, result.stderr


def test_cd_in_pipeline_does_not_change_cwd_for_cat(tmp_path):
    (tmp_path / 'module').mkdir()
    source = tmp_path / 'source.py'
    source.write_text('# Source\n', encoding='utf-8', newline='\n')
    assert module('policy').shell_reads('cd module | cat source.py', str(tmp_path)) == [
        {'file_path': str(source)},
    ]


@pytest.mark.parametrize('command', [
    'rg Test module/helper.py',
    'grep Test module/helper.py',
    'python3 -c "print(open(\'module/helper.py\').read())"',
    'cat -n module/helper.py',
    'cat module/helper.py | head -n 5',
])
def test_codex_bare_stdout_non_cat_reads_inject_context_and_unlock_patch(tmp_path, command):
    mod = tmp_path / 'module'
    mod.mkdir()
    (mod / 'CONTEXT.md').write_text('# Module\n> Rules\n', encoding='utf-8', newline='\n')
    (mod / 'helper.py').write_text('# Test\nx = 1\n', encoding='utf-8', newline='\n')
    sid = f'codex-bare-{uuid.uuid4().hex[:12]}'
    table = WORKSPACE_ROOT / 'core/hooks/gates.txt'
    post = run_hook({
        'hook_event_name': 'PostToolUse', 'tool_name': 'Bash',
        'tool_input': {'command': command}, 'tool_response': '# Test\n', 'session_id': sid,
    }, tmp_path, table)
    assert post.returncode == 0, post.stderr
    body = json.loads(post.stdout)['hookSpecificOutput']['additionalContext']
    assert '[WOS context — module/CONTEXT.md' in body
    import sys
    sys.path.insert(0, str(WORKSPACE_ROOT / 'core/hooks/read'))
    from context_inject import clear_inject_grace
    clear_inject_grace(sid, mod / 'CONTEXT.md')
    patch = '*** Begin Patch\n*** Update File: module/helper.py\n@@\n # Test\n-x = 1\n+x = 2\n*** End Patch\n'
    pre = run_hook({
        'hook_event_name': 'PreToolUse', 'tool_name': 'apply_patch',
        'tool_input': {'command': patch}, 'session_id': sid,
    }, tmp_path, table)
    assert pre.returncode == 0, pre.stderr


def test_codex_bare_stdout_head_context_does_not_unlock_and_errors_do_not_inject(tmp_path):
    mod = tmp_path / 'module'
    mod.mkdir()
    (mod / 'CONTEXT.md').write_text('# Module\n> Rules\n', encoding='utf-8', newline='\n')
    (mod / 'helper.py').write_text('# Test\n', encoding='utf-8', newline='\n')
    table = WORKSPACE_ROOT / 'core/hooks/gates.txt'
    sid_head = f'codex-head-{uuid.uuid4().hex[:12]}'
    res = run_hook({
        'hook_event_name': 'PostToolUse', 'tool_name': 'Bash',
        'tool_input': {'command': 'head module/CONTEXT.md'}, 'tool_response': '# Module\n', 'session_id': sid_head,
    }, tmp_path, table)
    assert res.returncode == 0 and not res.stdout
    sid_err = f'codex-err-{uuid.uuid4().hex[:12]}'
    err = run_hook({
        'hook_event_name': 'PostToolUse', 'tool_name': 'Bash',
        'tool_input': {'command': 'rg Test module/helper.py'},
        'tool_response': 'Process exited with code 1\n', 'session_id': sid_err,
    }, tmp_path, table)
    assert err.returncode == 0 and not err.stdout


def test_codex_user_prompt_submit_stamps_turn(tmp_path):
    from platform_law import session_state
    sid = f'codex-turn-{uuid.uuid4().hex[:12]}'
    table = WORKSPACE_ROOT / 'core/hooks/gates.txt'
    res = run_hook({'hook_event_name': 'UserPromptSubmit', 'prompt': 'hi', 'session_id': sid}, tmp_path, table)
    assert res.returncode == 0, res.stderr
    stamp = session_state(f'turn_{sid}')
    assert stamp.is_file() and stamp.read_text(encoding='utf-8').strip().isdigit()
    stamp.unlink(missing_ok=True)
