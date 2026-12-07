# T0 the context-chain scope gates writes at the closest CONTEXT.md and preserves full reads.
import json
import os
import subprocess
import uuid
from functools import partial
from pathlib import Path

import pytest

from conftest import WORKSPACE_ROOT

RELATIVE = 'core/hooks/entropy/dashboard/entropy_report.py'
TARGET = WORKSPACE_ROOT / RELATIVE
NEAREST = TARGET.with_name('CONTEXT.md')
PARENT = NEAREST.parent.parent / 'CONTEXT.md'
NEW_FILE = f'{NEAREST.parent.relative_to(WORKSPACE_ROOT).as_posix()}/new report.txt'
COPY_SOURCE = 'core/hooks/file_law.py'


def _select_scope(tmp_path, monkeypatch, scope, inject=None):
    """Run child hooks against a private profile so scope pins also work in parallel."""
    profile = tmp_path / 'profile.txt'
    rows = (WORKSPACE_ROOT / 'core/profile.txt').read_text(encoding='utf-8').splitlines()
    rows = [row for row in rows if not row.startswith(('setting\tcontext-chain-scope\t', 'setting\tcontext-inject\t'))]
    if scope is not None:
        rows.append(f'setting\tcontext-chain-scope\t{scope}')
    # Classic blocking full-chain tests expect exit-2 Read gates; D3 full injection is tested separately.
    eff_inject = inject if inject is not None else ('on' if scope == 'nearest' else 'off')
    rows.append(f'setting\tcontext-inject\t{eff_inject}')
    profile.write_text('\n'.join(rows) + '\n', encoding='utf-8', newline='\n')

    (tmp_path / 'sitecustomize.py').write_text(
        'import sys\nfrom pathlib import Path\n'
        f'sys.path.insert(0, {str(WORKSPACE_ROOT / "core/hooks")!r})\n'
        'import feature_law\n'
        f'feature_law.PROFILE_FILE = Path({str(profile)!r})\n'
        f'feature_law.LOCAL_PROFILE_FILE = Path({str(tmp_path / "absent.txt")!r})\n',
        encoding='utf-8', newline='\n')
    monkeypatch.setenv('PYTHONPATH', str(tmp_path), prepend=os.pathsep)


@pytest.fixture
def context_chain_scope(tmp_path, monkeypatch):
    return partial(_select_scope, tmp_path, monkeypatch)


@pytest.fixture
def full_context_chain(tmp_path, monkeypatch):
    _select_scope(tmp_path, monkeypatch, 'full')


@pytest.fixture
def session():
    return f'test-{uuid.uuid4()}'


def _run(hook, tool, tool_input, session):
    payload = json.dumps({'tool_name': tool, 'tool_input': tool_input,
                          'session_id': session, 'cwd': str(WORKSPACE_ROOT)})
    return subprocess.run(['sh', str(WORKSPACE_ROOT / 'core/run'), f'hooks/read/{hook}.py'],
                          input=payload, capture_output=True, text=True, encoding='utf-8')


def _read(context, session):
    result = _run('context-tracker', 'Read', {'file_path': str(context)}, session)
    assert result.returncode == 0, result.stderr


def _required(result):
    out = []
    for line in result.stderr.splitlines()[1:]:
        if line.strip() == '---':
            break
        out.append(line.strip())
    return out


@pytest.mark.parametrize('tool,tool_input', [
    ('Read', {'file_path': str(TARGET)}),
    ('Grep', {'path': str(TARGET), 'pattern': 'x'}),
    ('Bash', {'command': f"grep '>' {RELATIVE} | head"}),
    ('Bash', {'command': f"sed -e 's/x/y/' {RELATIVE}"}),
    ('Bash', {'command': f"git log -- {RELATIVE}"}),
    ('Bash', {'command': f"cat {RELATIVE} 2>&1"}),
    ('Bash', {'command': f"cat <<'EOF'\ntouch {RELATIVE}\nEOF"}),
])
def test_nearest_allows_reads(context_chain_scope, session, tool, tool_input):
    context_chain_scope('nearest')
    hook = 'bash-context-gate' if tool == 'Bash' else 'context-gate'
    result = _run(hook, tool, tool_input, session)
    assert (result.returncode, result.stderr) == (0, '')


@pytest.mark.parametrize('tool,tool_input', [
    ('Edit', {'file_path': str(TARGET), 'old_string': 'a', 'new_string': 'b'}),
    ('Write', {'file_path': str(TARGET.parent / 'new' / 'file.txt'), 'content': 'a'}),
    ('NotebookEdit', {'notebook_path': str(TARGET.with_suffix('.ipynb')), 'new_source': 'b'}),
    ('Bash', {'command': f"sed -i 's/x/y/' {RELATIVE}"}),
    ('Bash', {'command': f"sed -i.bak 's/x/y/' {RELATIVE}"}),
    ('Bash', {'command': f"sed --in-place -e 's/x/y/' {RELATIVE}"}),
    ('Bash', {'command': f'''cat {COPY_SOURCE} > "{NEW_FILE}"'''}),
    ('Bash', {'command': f'''cat <<'EOF' >> "{NEW_FILE}"\ntext\nEOF'''}),
    ('Bash', {'command': f'''mv {RELATIVE} "{NEW_FILE}"'''}),
    ('Bash', {'command': f'''cp {COPY_SOURCE} "{NEW_FILE}"'''}),
    ('Bash', {'command': f'''cp -t {NEAREST.parent.relative_to(WORKSPACE_ROOT).as_posix()} {COPY_SOURCE}'''}),
    ('Bash', {'command': f'''mv --target-directory={NEAREST.parent.relative_to(WORKSPACE_ROOT).as_posix()} {RELATIVE}'''}),
    ('Bash', {'command': f'''ln -s {COPY_SOURCE} "{NEW_FILE}"'''}),
    ('Bash', {'command': f'''cat {COPY_SOURCE} | tee "{NEW_FILE}"'''}),
    ('Bash', {'command': f'''touch -r {COPY_SOURCE} "{NEW_FILE}"'''}),
    ('Bash', {'command': f'''truncate -s 0 "{NEW_FILE}"'''}),
    ('Bash', {'command': f'rm -- {RELATIVE}'}),
    ('Bash', {'command': f'if true; then rm -- \\\n{RELATIVE}; fi'}),
    ('Bash', {'command': f'cd {TARGET.parent.relative_to(WORKSPACE_ROOT).as_posix()} '
                         '&& touch new.txt'}),
])
def test_nearest_requires_only_the_closest_context(context_chain_scope, session, tool, tool_input):
    context_chain_scope('nearest')
    hook = 'bash-context-gate' if tool == 'Bash' else 'context-gate'
    blocked = _run(hook, tool, tool_input, session)
    assert blocked.returncode == 2, blocked.stderr
    assert _required(blocked) == [str(NEAREST)]

    _read(NEAREST, session)
    allowed = _run(hook, tool, tool_input, session)
    assert (allowed.returncode, allowed.stderr) == (0, '')


def test_nearest_does_not_substitute_a_context_already_read(context_chain_scope, session):
    context_chain_scope('nearest')
    _read(PARENT, session)
    result = _run('context-gate', 'Write', {'file_path': str(TARGET), 'content': 'a'}, session)
    assert result.returncode == 2, result.stderr
    assert _required(result) == [str(NEAREST)]


def test_move_requires_context_for_both_changed_paths(context_chain_scope, session):
    context_chain_scope('nearest')
    command = {'command': f'mv {COPY_SOURCE} "{NEW_FILE}"'}
    _read(NEAREST, session)
    result = _run('bash-context-gate', 'Bash', command, session)
    assert result.returncode == 2, result.stderr
    assert _required(result) == [str((WORKSPACE_ROOT / COPY_SOURCE).with_name('CONTEXT.md'))]


@pytest.mark.parametrize('scope', ['full', None])
def test_full_read_requires_the_entire_chain(context_chain_scope, monkeypatch, session, scope):
    context_chain_scope(scope)
    monkeypatch.setenv('WOS_FEATURES_OFF', 'interface-first-reads')
    read = {'file_path': str(TARGET)}
    bash = {'command': f'cat {RELATIVE}'}
    expected = [str(folder / 'CONTEXT.md') for folder in TARGET.parents
                if folder.is_relative_to(WORKSPACE_ROOT) and folder != WORKSPACE_ROOT
                and (folder / 'CONTEXT.md').is_file()]
    assert len(expected) > 1 and expected[0] == str(NEAREST)
    for index, context in enumerate(expected):
        blocked = _run('context-gate', 'Read', read, session)
        assert blocked.returncode == 2, blocked.stderr
        assert _required(blocked) == expected[index:]
        shell = _run('bash-context-gate', 'Bash', bash, session)
        assert shell.returncode == 2, shell.stderr
        assert _required(shell) == sorted(_required(blocked))
        _read(context, session)
    assert _run('context-gate', 'Read', read, session).returncode == 0
    assert _run('bash-context-gate', 'Bash', bash, session).returncode == 0


@pytest.mark.parametrize('scope', ['nearest', 'full'])
def test_disabled_feature_allows_writes(context_chain_scope, monkeypatch, session, scope):
    context_chain_scope(scope)
    monkeypatch.setenv('WOS_FEATURES_OFF', 'context-chain')
    assert _run('context-gate', 'Write', {'file_path': str(TARGET), 'content': 'a'},
                session).returncode == 0
    assert _run('bash-context-gate', 'Bash', {'command': f'touch {RELATIVE}'},
                session).returncode == 0


def test_pre_read_omits_context_chain_when_off_or_nearest(context_chain_scope, monkeypatch, session):
    """pre-read.py rewrites transparently when no CONTEXT.md chain is owed, and blocks with chain in full mode."""
    import sys
    sys.path.insert(0, str(WORKSPACE_ROOT / 'core/hooks/read'))
    from chain import blocking_interface
    read = {'file_path': str(TARGET)}
    iface = blocking_interface(TARGET)
    context_chain_scope('nearest')
    res_nearest = _run('pre-read', 'Read', read, session)
    assert res_nearest.returncode == 0
    rewritten = Path(json.loads(res_nearest.stdout)['hookSpecificOutput']['updatedInput']['file_path'])
    assert rewritten.parent.name == 'wos-lod' and 'def render' in rewritten.read_text(encoding='utf-8')
    monkeypatch.setenv('WOS_NO_READ_REWRITE', '1')
    for label, scope, off in [('fb', 'nearest', None), ('off', 'full', 'context-chain')]:
        context_chain_scope(scope)
        if off:
            monkeypatch.setenv('WOS_FEATURES_OFF', off)
        res = _run('pre-read', 'Read', read, f'{session}-{label}')
        assert res.returncode == 2
        assert [l for l in _required(res) if not l.startswith('(')] == [f'{iface} (interface)']
    monkeypatch.delenv('WOS_FEATURES_OFF', raising=False)
    res_full = _run('pre-read', 'Read', read, f'{session}-full')
    assert res_full.returncode == 2
    listed = _required(res_full)
    assert all(any(str(p) in l for l in listed) for p in (NEAREST, PARENT, iface))
