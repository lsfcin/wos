# b20261126-pre-read-exempts-subagents regression — pre-read.py exempts subagents (AD-13).
import json
import subprocess
import uuid
from pathlib import Path

from conftest import WORKSPACE_ROOT

GATE = 'hooks/read/pre-read.py'


def _session(name: str) -> str:
    return f'{name}-{uuid.uuid4().hex[:12]}'


def _read(path, session: str, **extra) -> subprocess.CompletedProcess:
    payload = json.dumps({'session_id': session, 'tool_input': {'file_path': str(path)}, **extra})
    return subprocess.run(['sh', str(WORKSPACE_ROOT / 'core/run'), GATE], input=payload,
                          capture_output=True, text=True, check=False,
                          encoding='utf-8', errors='replace')


def test_subagent_read_on_unread_source_is_exempt_while_main_session_rewrites(tmp_path, monkeypatch):
    source = tmp_path / 'stubbed.py'
    source.write_text('def f(x):\n    return x\n', encoding='utf-8', newline='\n')

    sub = _read(source, _session('subagent-read'), agent_id='subagent-1')
    assert sub.returncode == 0, f'subagent read must be exempt (AD-13):\n{sub.stderr!r}'
    assert sub.stdout == '' and sub.stderr == '', f'subagent read must emit no output:\n{sub.stdout!r}'

    main = _read(source, _session('main-read'))
    assert main.returncode == 0
    rewritten = Path(json.loads(main.stdout)['hookSpecificOutput']['updatedInput']['file_path'])
    assert rewritten.parent.name == 'wos-lod' and 'def f(x): ...' in rewritten.read_text(encoding='utf-8')

    monkeypatch.setenv('WOS_NO_READ_REWRITE', '1')
    blocked = _read(source, _session('main-read-fallback'))
    assert blocked.returncode == 2
    assert 'READ INTERFACE FIRST' in blocked.stderr
