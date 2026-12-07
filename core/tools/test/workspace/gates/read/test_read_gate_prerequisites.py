# T0: a blocking read gate names every prerequisite of the read, not the one it happens to own.
import json
import subprocess
import sys
import uuid
from pathlib import Path

import pytest

from conftest import WORKSPACE_ROOT
from test_context_chain_scope import full_context_chain  # noqa: F401 — registers the fixture

sys.path.insert(0, str(WORKSPACE_ROOT / 'core/hooks/read'))
from chain import blocking_interface, context_chain, interface_state  # noqa: E402

CONTEXT_GATE = WORKSPACE_ROOT / 'core/hooks/read/context-gate.py'
PRE_READ = WORKSPACE_ROOT / 'core/hooks/read/pre-read.py'


@pytest.fixture
def subject_file() -> Path:
	"""A real source file with a CONTEXT.md chain >= 2."""
	for source in sorted((WORKSPACE_ROOT / 'core/hooks').rglob('*.py')):
		if source.name != '__init__.py' and len(context_chain(source)) >= 2:
			return source
	pytest.skip('no source file in core/hooks/ currently carries a chain >= 2')


def _run(gate: Path, target: Path, session: str, tool: str = 'Read') -> subprocess.CompletedProcess:
	tool_input = {'file_path': str(target)}
	if tool != 'Read':
		tool_input |= {'old_string': 'a', 'new_string': 'b'}
	payload = json.dumps({'session_id': session, 'cwd': str(WORKSPACE_ROOT),
	                      'tool_name': tool, 'tool_input': tool_input})
	argv = ['sh', str(WORKSPACE_ROOT / 'core/run'), f'hooks/read/{gate.name}']
	return subprocess.run(argv, input=payload, capture_output=True, text=True,
	                      check=False, encoding='utf-8', errors='replace')


def _named(result: subprocess.CompletedProcess, candidates: list[Path]) -> set[str]:
	return {p.name for p in candidates if p.name in result.stderr}


@pytest.mark.usefixtures('full_context_chain')
def test_both_read_gates_name_the_same_complete_set(subject_file: Path) -> None:
	subject = subject_file
	session = f'test-{uuid.uuid4()}'
	expected = context_chain(subject) + [blocking_interface(subject)]

	from_chain_gate = _run(CONTEXT_GATE, subject, session)
	from_stub_gate = _run(PRE_READ, subject, session)

	assert from_chain_gate.returncode == 2 and from_stub_gate.returncode == 2
	assert _named(from_chain_gate, expected) == {p.name for p in expected}
	assert _named(from_stub_gate, expected) == {p.name for p in expected}


@pytest.mark.usefixtures('full_context_chain')
def test_a_satisfied_read_costs_no_further_round_trip(subject_file: Path) -> None:
	subject = subject_file
	session = f'test-{uuid.uuid4()}'
	tracker = WORKSPACE_ROOT / 'core/hooks/read/context-tracker.py'
	for prerequisite in context_chain(subject) + [blocking_interface(subject)]:
		_run(tracker, prerequisite, session)

	assert _run(CONTEXT_GATE, subject, session).returncode == 0
	assert _run(PRE_READ, subject, session).returncode == 0


@pytest.mark.usefixtures('full_context_chain')
def test_a_stub_is_demanded_of_a_read_and_of_nothing_else(subject_file: Path) -> None:
	subject = subject_file
	result = _run(CONTEXT_GATE, subject, f'test-{uuid.uuid4()}', tool='Edit')
	assert result.returncode == 2
	assert blocking_interface(subject).name not in result.stderr


@pytest.mark.parametrize('filename,expected_state', [
	('subject.py', 'current'),
	('subject.ts', 'current'),
	('subject.js', 'current'),
	('subject.dart', 'current'),
	('subject.tex', 'current'),
	('subject.csv', 'current'),
	('subject.tsv', 'current'),
	('__init__.py', 'none'),
	('index.ts', 'none'),
	('notes.md', 'none'),
])
def test_the_state_a_gate_acts_on_is_the_state_the_chain_reports(filename, expected_state, tmp_path, monkeypatch) -> None:
	source = tmp_path / filename
	bodies = {
		'.py': 'def f():\n    return 1\n',
		'.ts': 'export function f(): number { return 1; }\n',
		'.js': 'export function f() { return 1; }\n',
		'.dart': 'int f() => 1;\n',
		'.tex': '\\section{Intro}\nHello world.\n',
		'.csv': 'a,b\n1,2\n',
		'.tsv': 'a\tb\n1\t2\n',
	}
	source.write_text(bodies.get(source.suffix, '# notes\n'), encoding='utf-8', newline='\n')
	assert interface_state(source)[0] == expected_state

	result = _run(PRE_READ, source, f'test-{uuid.uuid4()}')
	assert result.returncode == 0
	if expected_state == 'current':
		ui = json.loads(result.stdout)['hookSpecificOutput']['updatedInput']
		rewritten = Path(ui['file_path'])
		assert rewritten.parent.name == 'wos-lod' and rewritten.is_file()
		monkeypatch.setenv('WOS_NO_READ_REWRITE', '1')
		blocked = _run(PRE_READ, source, f'test-{uuid.uuid4()}')
		assert blocked.returncode == 2
		assert 'READ INTERFACE FIRST' in blocked.stderr
