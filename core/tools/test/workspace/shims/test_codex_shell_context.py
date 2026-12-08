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
