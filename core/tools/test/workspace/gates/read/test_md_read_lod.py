# T0: deterministic Markdown LOD outline, transparent Read rewrite, and 4-shim Read routing.
import json
import os
import subprocess
import sys
import uuid
from pathlib import Path

import pytest

from conftest import WORKSPACE_ROOT
from platform_law import interpreter

sys.path.insert(0, str(WORKSPACE_ROOT / 'core/hooks/read'))
import md_lod  # noqa: E402

GATE = 'hooks/read/md-read-lod.py'
DISPATCH = WORKSPACE_ROOT / 'core/hooks/dispatch.py'


def _session(prefix: str = 'lod') -> str:
    return f'{prefix}-{uuid.uuid4().hex[:10]}'


def _run_gate(payload: dict, env: dict | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        ['sh', str(WORKSPACE_ROOT / 'core/run'), GATE],
        input=json.dumps(payload), capture_output=True, text=True,
        check=False, encoding='utf-8', env=env,
    )


def _env(tmp_path: Path, **extra: str) -> dict[str, str]:
    return {**os.environ, 'WOS_SESSION_STATE': str(tmp_path / 'state'), **extra}


def test_build_lod_ignores_fenced_headings_and_subdivides_flat_shapes(tmp_path: Path) -> None:
    doc = tmp_path / 'sample.md'
    lines = [
        '---',
        'title: Front Title',
        'description: Front Desc',
        '---',
        '# Sample Doc',
        '> Short summary line.',
        '```python',
        '# NOT A HEADING',
        '## ALSO NOT A HEADING',
        '```',
        '## Open',
    ]
    lines += [f'- **Item {i}** — detail for item {i}.' for i in range(1, 95)]
    lines.append('## Pages')
    for p in range(1, 21):
        lines.append(f'<!-- page {p} -->')
        lines.extend([f'Page {p} prose line {k}.' for k in range(5)])
    doc.write_text('\n'.join(lines) + '\n', encoding='utf-8', newline='\n')

    out = md_lod.build_lod(doc)
    lines_out = out.splitlines()
    assert lines_out[0].startswith('# meta: title: Front Title')
    assert lines_out[-2].startswith('# LOD: summary of')
    assert lines_out[-1].startswith('Next:')
    assert 'NOT A HEADING' not in out
    assert '## Open' in out
    assert 'items:' in out
    assert 'pages 1–' in out


def test_build_lod_handles_1_3mb_markdown_compactly(tmp_path: Path) -> None:
    huge = tmp_path / 'huge.md'
    chunk = '\n'.join(['## Section', '<!-- page 1 -->'] + ['Word ' * 16 for _ in range(40)])
    huge.write_text((chunk + '\n') * 550, encoding='utf-8', newline='\n')
    assert huge.stat().st_size > 1_300_000

    out = md_lod.build_lod(huge)
    assert '>50 KB' in out
    assert len(out.splitlines()) < 100


def test_build_lod_notes_wide_lines(tmp_path: Path) -> None:
    wide = tmp_path / 'wide.md'
    wide.write_text('# Wide\n' + ('x' * 7000) + '\n', encoding='utf-8', newline='\n')
    assert 'max line is 7000 chars' in md_lod.build_lod(wide)


def test_md_read_lod_rewrite_bounded_escape_hatch_and_cap(tmp_path: Path) -> None:
    env = _env(tmp_path)
    sid = _session()

    small = tmp_path / 'small.md'
    small.write_text('# Small\njust two lines.\n', encoding='utf-8', newline='\n')
    assert _run_gate({'session_id': sid, 'tool_input': {'file_path': str(small)}}, env).stdout == ''

    ctx = tmp_path / 'CONTEXT.md'
    ctx.write_text('# Ctx\n' + ('line\n' * 180), encoding='utf-8', newline='\n')
    assert _run_gate({'session_id': sid, 'tool_input': {'file_path': str(ctx)}}, env).stdout == ''

    med = tmp_path / 'medium.md'
    med.write_text('# Med\n' + '\n'.join(f'## Sec {i}\nBody line {i}.' for i in range(90)),
                   encoding='utf-8', newline='\n')

    # Bounded reads always pass through untouched.
    for extra in ({'offset': 10, 'limit': 20}, {'StartLine': 10, 'EndLine': 25}):
        res = _run_gate({'session_id': sid, 'tool_input': {'file_path': str(med), **extra}}, env)
        assert (res.returncode, res.stdout, res.stderr) == (0, '', '')

    # 1st unbounded read rewrites to scratch LOD file; 2nd (<=50 KB) allows full read.
    first = _run_gate({'session_id': sid, 'tool_input': {'file_path': str(med)}}, env)
    assert first.returncode == 0
    lod_fp = Path(json.loads(first.stdout)['hookSpecificOutput']['updatedInput']['file_path'])
    assert lod_fp.is_file() and lod_fp.parent.name == 'wos-lod'
    assert not lod_fp.is_relative_to(WORKSPACE_ROOT / 'core/hooks')
    second = _run_gate({'session_id': sid, 'tool_input': {'file_path': str(med)}}, env)
    assert (second.returncode, second.stdout, second.stderr) == (0, '', '')

    # >50 KB: 1st rewrites, 2nd unbounded blocks on exit 2.
    big = tmp_path / 'big.md'
    big.write_text('# Big\n' + ('0123456789abcdef' * 5 + '\n') * 700, encoding='utf-8', newline='\n')
    assert big.stat().st_size > md_lod.HARD_CAP_BYTES
    b1 = _run_gate({'session_id': sid, 'tool_input': {'file_path': str(big)}}, env)
    assert b1.returncode == 0 and 'updatedInput' in b1.stdout
    b2 = _run_gate({'session_id': sid, 'tool_input': {'file_path': str(big)}}, env)
    assert b2.returncode == 2 and '>50 KB' in b2.stderr

    # Subagent, feature-off, and WOS_NO_READ_REWRITE=1 fallback.
    sub = _run_gate({'session_id': sid, 'agent_id': 'a1', 'tool_input': {'file_path': str(big)}}, env)
    assert (sub.returncode, sub.stdout) == (0, '')
    off = _run_gate({'session_id': _session(), 'tool_input': {'file_path': str(big)}},
                    _env(tmp_path, WOS_FEATURES_OFF='md-surgical-reads'))
    assert (off.returncode, off.stdout) == (0, '')
    fb = _run_gate({'session_id': _session(), 'tool_input': {'file_path': str(med)}},
                   _env(tmp_path, WOS_NO_READ_REWRITE='1'))
    assert fb.returncode == 2 and 'READ OUTLINE FIRST' in fb.stderr


def test_dispatch_and_all_four_shims_propagate_read_rewrites_and_bounds(tmp_path: Path) -> None:
    env = _env(tmp_path)
    src = tmp_path / 'mod.py'
    src.write_text('def f(x: int) -> int:\n    return x\n', encoding='utf-8', newline='\n')

    # Dispatcher merges updatedInput + additionalContext.
    disp = subprocess.run(
        [interpreter(), str(DISPATCH)],
        input=json.dumps({'session_id': _session('disp'), 'cwd': str(tmp_path),
                          'tool_name': 'Read', 'tool_input': {'file_path': str(src)}}),
        capture_output=True, text=True, cwd=str(WORKSPACE_ROOT), env=env, encoding='utf-8',
    )
    assert disp.returncode == 0
    hso = json.loads(disp.stdout)['hookSpecificOutput']
    disp_fp = Path(hso['updatedInput']['file_path'])
    assert disp_fp.parent.name == 'wos-lod' and 'def f(x: int) -> int: ...' in disp_fp.read_text(encoding='utf-8')
    assert 'LOD: interface' in hso['additionalContext']

    # Antigravity: unbounded -> overwrite Path; bounded StartLine/EndLine -> no overwrite.
    agy = WORKSPACE_ROOT / 'core/hooks/antigravity/antigravity_policy.py'
    agy_rw = subprocess.run(
        [interpreter(), str(agy), 'PreToolUse'],
        input=json.dumps({'conversationId': _session('agy'), 'toolCall': {
            'name': 'read_file', 'args': {'Path': str(src)}}}),
        capture_output=True, text=True, cwd=str(WORKSPACE_ROOT), env=env, encoding='utf-8',
    )
    agy_fp = Path(json.loads(agy_rw.stdout).get('overwrite', {}).get('Path', ''))
    assert agy_fp.parent.name == 'wos-lod' and 'LOD: interface of' in agy_fp.read_text(encoding='utf-8')
    agy_bd = subprocess.run(
        [interpreter(), str(agy), 'PreToolUse'],
        input=json.dumps({'conversationId': _session('agyb'), 'toolCall': {
            'name': 'read_file', 'args': {'Path': str(src), 'StartLine': 1, 'EndLine': 2}}}),
        capture_output=True, text=True, cwd=str(WORKSPACE_ROOT), env=env, encoding='utf-8',
    )
    assert 'overwrite' not in json.loads(agy_bd.stdout)

    # Copilot: unbounded -> modifiedArgs; bounded -> no modifiedArgs.
    cop = WORKSPACE_ROOT / 'core/hooks/copilot/copilot-pre-tool.py'
    cop_rw = subprocess.run(
        [interpreter(), str(cop)],
        input=json.dumps({'cwd': str(tmp_path), 'tool_name': 'read',
                          'tool_input': {'filePath': str(src)}}),
        capture_output=True, text=True, cwd=str(WORKSPACE_ROOT), env=env, encoding='utf-8',
    )
    cop_fp = Path(json.loads(cop_rw.stdout).get('modifiedArgs', {}).get('filePath', ''))
    assert cop_fp.parent.name == 'wos-lod' and 'def f(x: int) -> int: ...' in cop_fp.read_text(encoding='utf-8')

    # OpenCode: unbounded read mutates args.filePath in place.
    plugin = (WORKSPACE_ROOT / '.opencode/plugins/workspace-policy.js').as_uri()
    js = ('const m = await import(process.argv[1]); const h = await m.WorkspacePolicy({client: {}});'
          'const out = {args: {filePath: process.argv[2]}};'
          'await h["tool.execute.before"]({tool: "read"}, out);'
          'console.log(JSON.stringify(out.args));')
    oc = subprocess.run(['node', '--input-type=module', '-e', js, plugin, str(src)],
                        capture_output=True, text=True, cwd=str(WORKSPACE_ROOT), env=env, encoding='utf-8')
    assert oc.returncode == 0, oc.stderr
    oc_fp = Path(json.loads(oc.stdout)['filePath'])
    assert oc_fp.parent.name == 'wos-lod' and 'def f(x: int) -> int: ...' in oc_fp.read_text(encoding='utf-8')

    # Codex: native Read rewrites updatedInput.file_path; shell `cat` rewrites updatedInput.command to LOD.
    codex = WORKSPACE_ROOT / 'core/hooks/codex/policy.py'
    cdx_rw = subprocess.run(
        [interpreter(), str(codex)],
        input=json.dumps({'session_id': _session('cdx'), 'cwd': str(tmp_path),
                          'hook_event_name': 'PreToolUse', 'tool_name': 'Read',
                          'tool_input': {'file_path': str(src)}}),
        capture_output=True, text=True, cwd=str(WORKSPACE_ROOT), env=env, encoding='utf-8',
    )
    cdx_fp = Path(json.loads(cdx_rw.stdout)['hookSpecificOutput']['updatedInput']['file_path'])
    assert cdx_fp.parent.name == 'wos-lod' and 'def f(x: int) -> int: ...' in cdx_fp.read_text(encoding='utf-8')
    cdx_cat = subprocess.run(
        [interpreter(), str(codex)],
        input=json.dumps({'session_id': _session('cdxcat'), 'cwd': str(tmp_path),
                          'hook_event_name': 'PreToolUse', 'tool_name': 'Bash',
                          'tool_input': {'command': f'cat {src}'}}),
        capture_output=True, text=True, cwd=str(WORKSPACE_ROOT), env=env, encoding='utf-8',
    )
    assert cdx_cat.returncode == 0 and cdx_cat.stderr == ''
    cdx_cmd = json.loads(cdx_cat.stdout)['hookSpecificOutput']['updatedInput']['command']
    assert 'wos-lod/' in cdx_cmd and cdx_cmd.startswith('cat ')


def test_md_lod_exempts_skills_and_mirrors(tmp_path):
    """Invoked skills (canonical core/skills/*.md or mirrored SKILL.md) bypass LOD to avoid double-read."""
    env = {'WOS_GATES_TABLE': str(WORKSPACE_ROOT / 'core/hooks/gates.txt')}
    for path in (
        WORKSPACE_ROOT / 'core/skills/inbox.md',
        WORKSPACE_ROOT / '.agents/skills/inbox/SKILL.md',
        tmp_path / 'custom/SKILL.md',
    ):
        if path.is_relative_to(tmp_path):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('# Skill\n\n' + 'step line\n' * 180, encoding='utf-8', newline='\n')
        if not path.is_file():
            continue
        res = subprocess.run(
            [interpreter(), str(WORKSPACE_ROOT / 'core/hooks/read/md-read-lod.py')],
            input=json.dumps({'session_id': _session('sk'), 'tool_name': 'Read',
                              'tool_input': {'file_path': str(path)}}),
            capture_output=True, text=True, cwd=str(WORKSPACE_ROOT), env={**os.environ, **env}, encoding='utf-8',
        )
        assert res.returncode == 0 and res.stdout.strip() == '', (path, res.stdout, res.stderr)
