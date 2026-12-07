# T0: unified 2-level rich interface LOD across all 6 families, cache hit, PostToolUse guard, scoreboard, and prune.
import json
import os
import subprocess
import sys
import uuid
from pathlib import Path

from conftest import WORKSPACE_ROOT
from platform_law import interpreter

sys.path.insert(0, str(WORKSPACE_ROOT / 'core/hooks/read'))
import code_lod  # noqa: E402

DISPATCH = WORKSPACE_ROOT / 'core/hooks/dispatch.py'
PRE_READ = 'hooks/read/pre-read.py'
MD_GATE = 'hooks/read/md-read-lod.py'
TRACKER = 'hooks/read/context-tracker.py'
PRUNE = 'hooks/session/session-prune.py'


def _sid(prefix: str = 'clod') -> str:
    return f'{prefix}-{uuid.uuid4().hex[:10]}'


def _run(rel: str, payload: dict, env: dict[str, str]) -> subprocess.CompletedProcess:
    return subprocess.run(
        ['sh', str(WORKSPACE_ROOT / 'core/run'), rel],
        input=json.dumps(payload), capture_output=True, text=True,
        check=False, encoding='utf-8', env=env,
    )


def _env(tmp_path: Path, **extra: str) -> dict[str, str]:
    return {
        **os.environ,
        'WOS_SESSION_STATE': str(tmp_path / 'state'),
        'WOS_LOD_LOG': str(tmp_path / 'lod-events.tsv'),
        'WOS_SCOREBOARD': str(tmp_path / 'scoreboard.tsv'),
        **extra,
    }


def test_python_rich_interface_flow_degradation_and_cache_hit(tmp_path: Path, monkeypatch) -> None:
    env = _env(tmp_path)
    sid = _sid('py')
    src = tmp_path / 'sample.py'
    src.write_text(
        '# Sample module header.\nimport json\nLIMIT = 42\n\n'
        '# Helper comment above def.\ndef compute(x: int) -> int:\n    return x * 2\n',
        encoding='utf-8', newline='\n',
    )
    r1 = _run(PRE_READ, {'session_id': sid, 'tool_input': {'file_path': str(src)}}, env)
    assert r1.returncode == 0
    iface_fp = Path(json.loads(r1.stdout)['hookSpecificOutput']['updatedInput']['file_path'])
    txt = iface_fp.read_text(encoding='utf-8')
    assert '# Sample module header.' in txt and '# imports: json' in txt
    assert 'LIMIT = 42  # L3' in txt and '# L6-7 — Helper comment above def.' in txt
    assert txt.splitlines()[-2].startswith('# LOD: interface of ')

    assert _run(PRE_READ, {'session_id': sid, 'tool_input': {'file_path': str(src), 'offset': 5, 'limit': 3}}, env).returncode == 0
    assert _run(PRE_READ, {'session_id': sid, 'tool_input': {'file_path': str(src)}}, env).returncode == 0
    levels = [row.split('\t')[3] for row in (tmp_path / 'lod-events.tsv').read_text(encoding='utf-8').splitlines()]
    assert levels == ['interface', 'slice', 'full']

    # Adaptive degradation: >35 symbols omits per-symbol comments/docstrings.
    many = tmp_path / 'many.py'
    many.write_text('\n'.join(f'def f{i}():\n    """Doc {i}."""\n    pass' for i in range(40)),
                    encoding='utf-8', newline='\n')
    monkeypatch.setenv('WOS_SESSION_STATE', str(tmp_path / 'state'))
    many_lod = code_lod.write_code_lod(many).read_text(encoding='utf-8')
    assert 'def f0(): ...' in many_lod and 'Doc 0.' not in many_lod

    # True cache hit: write_code_lod must NOT call build_py_rich again when cache file exists.
    code_lod.write_code_lod(src)
    monkeypatch.setattr(code_lod, 'build_py_rich', lambda *_a, **_kw: (_ for _ in ()).throw(AssertionError('reparsed')))
    assert code_lod.write_code_lod(src) == iface_fp


def test_js_ts_dart_and_tex_on_demand_rich_interfaces(tmp_path: Path) -> None:
    env = _env(tmp_path)
    ts = tmp_path / 'mod.ts'
    ts.write_text(
        '// TS header.\nimport { x } from "./dep";\nexport const URL = `http://${x}`;\n'
        'interface Box { w: number;\n h: number; }\n'
        'export function run(a: number, { opt } = {}): number {\n  const local = a + 1;\n  return local;\n}\n'
        '// Compute double.\nexport const dbl = (n: number): number => n * 2;\n',
        encoding='utf-8', newline='\n',
    )
    r_ts = _run(PRE_READ, {'session_id': _sid('ts'), 'tool_input': {'file_path': str(ts)}}, env)
    ts_txt = Path(json.loads(r_ts.stdout)['hookSpecificOutput']['updatedInput']['file_path']).read_text(encoding='utf-8')
    assert '// TS header.' in ts_txt and 'export const URL = `http://${x}`;' in ts_txt
    assert 'interface Box { w: number; h: number; }' in ts_txt
    assert 'export function run(a: number, { opt } = {}): number' in ts_txt and 'const local' not in ts_txt
    assert 'Compute double.' in ts_txt and '// LOD: interface of ' in ts_txt

    dart = tmp_path / 'widget.dart'
    dart.write_text(
        '// Dart screen.\nimport "package:flutter/material.dart";\nclass _ScreenState {\n'
        '  const _ScreenState({\n    required this.count,\n  });\n'
        '  final int count;\n  /// Build UI.\n  @override\n  void build(\n    int ctx\n  ) {\n  }\n}\n',
        encoding='utf-8', newline='\n',
    )
    r_dart = _run(PRE_READ, {'session_id': _sid('dart'), 'tool_input': {'file_path': str(dart)}}, env)
    dart_txt = Path(json.loads(r_dart.stdout)['hookSpecificOutput']['updatedInput']['file_path']).read_text(encoding='utf-8')
    assert 'class _ScreenState' in dart_txt and 'const _ScreenState({ required this.count, })' in dart_txt
    assert '@override void build( int ctx )' in dart_txt
    assert 'Build UI.' in dart_txt and '// LOD: interface of ' in dart_txt

    tex = tmp_path / 'paper.tex'
    tex.write_text('% Main paper.\n\\title{Test Title}\n\\section{Intro}\nFirst sentence here.\n',
                   encoding='utf-8', newline='\n')
    r_tex = _run(PRE_READ, {'session_id': _sid('tex'), 'tool_input': {'file_path': str(tex)}}, env)
    tex_txt = Path(json.loads(r_tex.stdout)['hookSpecificOutput']['updatedInput']['file_path']).read_text(encoding='utf-8')
    assert '% title: Test Title' in tex_txt and '# Intro — First sentence here.' in tex_txt
    assert '% LOD: interface of ' in tex_txt

    flat_tex = tmp_path / 'flat.tex'
    flat_tex.write_text('% Header.\nPlain latex line.\n', encoding='utf-8', newline='\n')
    r_flat = _run(PRE_READ, {'session_id': _sid('ftex'), 'tool_input': {'file_path': str(flat_tex)}}, env)
    assert 'L1-2' in Path(json.loads(r_flat.stdout)['hookSpecificOutput']['updatedInput']['file_path']).read_text(encoding='utf-8')


def test_tabular_streaming_twin_and_50kb_cap(tmp_path: Path) -> None:
    env = _env(tmp_path)
    sid = _sid('tsv')
    tsv = tmp_path / 'data.tsv'
    tsv.write_text('name\tscore\nana\t10\nbob\t20\ncarol\t30\ndave\t40\n', encoding='utf-8', newline='\n')
    (tmp_path / 'data.tsvif').write_text('description: Student scores table.\n', encoding='utf-8', newline='\n')
    r1 = _run(PRE_READ, {'session_id': sid, 'tool_input': {'file_path': str(tsv)}}, env)
    tsv_txt = Path(json.loads(r1.stdout)['hookSpecificOutput']['updatedInput']['file_path']).read_text(encoding='utf-8')
    assert '4 rows × 2 cols' in tsv_txt and 'Student scores table.' in tsv_txt and '# tail:' in tsv_txt

    big = tmp_path / 'big.csv'
    big.write_text('id,val\n' + '\n'.join(f'{i},row_{i}_padding_text' for i in range(3000)) + '\n',
                   encoding='utf-8', newline='\n')
    assert big.stat().st_size > code_lod.HARD_CAP_BYTES
    bsid = _sid('bigcsv')
    b1 = _run(PRE_READ, {'session_id': bsid, 'tool_input': {'file_path': str(big)}}, env)
    assert b1.returncode == 0 and '>50 KB' in Path(json.loads(b1.stdout)['hookSpecificOutput']['updatedInput']['file_path']).read_text(encoding='utf-8')
    b2 = _run(PRE_READ, {'session_id': bsid, 'tool_input': {'file_path': str(big)}}, env)
    assert b2.returncode == 2 and '>50 KB' in b2.stderr
    assert _run(PRE_READ, {'session_id': bsid, 'tool_input': {'file_path': str(big), 'offset': 1, 'limit': 5}}, env).returncode == 0


def test_post_tool_tracker_skips_rewritten_specs_until_full_read(tmp_path: Path) -> None:
    env = _env(tmp_path)
    sid = _sid('spec')
    spec = tmp_path / 'SPECS.md'
    spec.write_text('# Spec\n' + '\n'.join(f'## Sec {i}\nBody {i}.' for i in range(90)), encoding='utf-8', newline='\n')
    r1 = _run(MD_GATE, {'session_id': sid, 'tool_input': {'file_path': str(spec)}}, env)
    lod_fp = json.loads(r1.stdout)['hookSpecificOutput']['updatedInput']['file_path']
    _run(TRACKER, {'session_id': sid, 'tool_name': 'Read', 'tool_input': {'file_path': lod_fp}}, env)
    _run(TRACKER, {'session_id': sid, 'tool_name': 'Read', 'tool_input': {'file_path': str(spec)}}, env)
    ctx_dir = tmp_path / 'state' / f'claude_ctx_seen_{sid}'
    assert not ctx_dir.exists() or not any(ctx_dir.iterdir())
    assert (_run(MD_GATE, {'session_id': sid, 'tool_input': {'file_path': str(spec)}}, env).returncode) == 0
    _run(TRACKER, {'session_id': sid, 'tool_name': 'Read', 'tool_input': {'file_path': str(spec)}}, env)
    assert any(ctx_dir.iterdir())


def test_dispatch_records_found_on_rewrite_and_prune_cleans_lod(tmp_path: Path, monkeypatch) -> None:
    env = _env(tmp_path)
    src = tmp_path / 'app.py'
    src.write_text('def run() -> None:\n    pass\n', encoding='utf-8', newline='\n')
    doc = tmp_path / 'long.md'
    doc.write_text('# Doc\n' + '\n'.join(f'## S{i}\nLine {i}.' for i in range(90)), encoding='utf-8', newline='\n')
    for p in (src, doc):
        res = subprocess.run(
            [interpreter(), str(DISPATCH)],
            input=json.dumps({'session_id': _sid('sb'), 'cwd': str(tmp_path), 'tool_name': 'Read', 'tool_input': {'file_path': str(p)}}),
            capture_output=True, text=True, cwd=str(WORKSPACE_ROOT), env=env, encoding='utf-8',
        )
        assert res.returncode == 0
    sb = (tmp_path / 'scoreboard.tsv').read_text(encoding='utf-8')
    assert 'interface-first-reads\tfound' in sb and 'md-surgical-reads\tfound' in sb

    state = tmp_path / 'state'
    lod = state / 'tmp' / 'wos-lod'
    lod.mkdir(parents=True, exist_ok=True)
    old_lod, new_lod = lod / 'old.md', lod / 'new.md'
    old_lod.write_text('old', encoding='utf-8', newline='\n')
    new_lod.write_text('new', encoding='utf-8', newline='\n')
    old_seen, old_pend = state / 'claude_md_lod_seen_old', state / 'claude_lod_pending_old'
    old_seen.mkdir(parents=True, exist_ok=True)
    old_pend.mkdir(parents=True, exist_ok=True)
    for item in (old_lod, old_seen, old_pend):
        os.utime(item, (0, 0))
    monkeypatch.setenv('WOS_SESSION_STATE', str(state))
    assert _run(PRUNE, {}, {**env, 'WOS_SESSION_STATE': str(state)}).returncode == 0
    assert not old_lod.exists() and new_lod.exists()
    assert not old_seen.exists() and not old_pend.exists()
