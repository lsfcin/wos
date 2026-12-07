# b20260831-silent-stub-gate regression — no supported language silently bypasses interface-first reads.
import json
import subprocess
import uuid
from pathlib import Path

import pytest

from conftest import WORKSPACE_ROOT

GATE = 'hooks/read/pre-read.py'


def _session(name: str) -> str:
    return f'{name}-{uuid.uuid4().hex[:12]}'


def _read(path, session: str) -> subprocess.CompletedProcess:
    payload = json.dumps({'session_id': session, 'tool_input': {'file_path': str(path)}})
    return subprocess.run(['sh', str(WORKSPACE_ROOT / 'core/run'), GATE], input=payload,
                          capture_output=True, text=True, check=False,
                          encoding='utf-8', errors='replace')


@pytest.mark.parametrize('filename,body,needle', [
    ('mod.py', 'def f(x):\n    return x\n', 'def f(x): ...'),
    ('mod.ts', 'export const f = (x: number): number => x;\n', 'export const f ='),
    ('mod.js', 'export function f(x) { return x; }\n', 'export function f(x)'),
    ('mod.dart', 'int f(int x) => x;\n', 'int f(int x)'),
    ('mod.tex', '\\section{Intro}\nText.\n', '# Intro'),
    ('mod.csv', 'a,b\n1,2\n', '1 rows × 2 cols'),
    ('mod.tsv', 'a\tb\n1\t2\n', '1 rows × 2 cols'),
])
def test_every_supported_language_rewrites_on_demand_without_disk_stubs(filename, body, needle, tmp_path, monkeypatch):
    source = tmp_path / filename
    source.write_text(body, encoding='utf-8', newline='\n')

    session = _session('lod')
    result = _read(source, session)
    assert result.returncode == 0
    rewritten = Path(json.loads(result.stdout)['hookSpecificOutput']['updatedInput']['file_path'])
    assert rewritten.parent.name == 'wos-lod' and needle in rewritten.read_text(encoding='utf-8')
    assert _read(source, session).returncode == 0

    monkeypatch.setenv('WOS_NO_READ_REWRITE', '1')
    blocked = _read(source, _session('lod-fallback'))
    assert blocked.returncode == 2 and 'READ INTERFACE FIRST' in blocked.stderr


def test_empty_or_non_lod_and_facades_stay_silent(tmp_path):
    empty_js = tmp_path / 'empty.js'
    empty_js.write_text('MODALS.edit = `<dialog></dialog>`;\n', encoding='utf-8', newline='\n')
    assert _read(empty_js, _session('empty')).returncode == 0

    for name in ('notes.md', '__init__.py', 'index.ts'):
        p = tmp_path / name
        p.write_text('# content\n', encoding='utf-8', newline='\n')
        res = _read(p, _session('silent'))
        assert res.returncode == 0 and res.stdout == ''
