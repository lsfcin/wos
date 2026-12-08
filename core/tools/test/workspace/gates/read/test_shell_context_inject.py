# T0: PostToolUse shell reads deliver the same D3 context as direct reads.
import json
import uuid

import pytest

from conftest import WORKSPACE_ROOT
from test_context_chain_scope import context_chain_scope  # noqa: F401 — registers fixture
from test_transparent_context_inject import NEAREST, TAG, TARGET, _additional, _run_hook

REL = TARGET.relative_to(WORKSPACE_ROOT).as_posix()
OTHER = 'core/hooks/routing/hoist.py'
OTHER_CTX = 'core/hooks/routing/CONTEXT.md'


def _post(command, env=None, **payload):
	return _run_hook('dispatch.py', {
		'session_id': f'test-{uuid.uuid4()}', 'hook_event_name': 'PostToolUse',
		'tool_name': 'Bash', 'tool_input': {'command': command}, **payload,
	}, env)


@pytest.mark.parametrize('command', [
	f'cat {REL}',
	f"sed -n '1,20p' {REL}",
	f'python3 -c "open({REL!r}).read()"',
	f'cd {NEAREST.parent.relative_to(WORKSPACE_ROOT).as_posix()} && python3 -c "open({TARGET.name!r}).read()"',
])
def test_post_shell_injects_context_for_readers(context_chain_scope, command):
	context_chain_scope('nearest')
	proc = _post(command)
	assert proc.returncode == 0 and TAG in _additional(proc), proc.stderr


@pytest.mark.parametrize('command', [
	f'pytest {REL}', f'python3 -m pytest {REL}', f'git log -- {REL}', f'rtk git log -- {REL}',
	f'cp {REL} /tmp/read-test.py', f'cat > {REL}', f'cat # {REL}', f"echo ';' cat {REL}",
	f'python3 -c "open({REL!r}, mode=\'w\').write(\'text\')"',
	f'python3 -c "from pathlib import Path; Path({REL!r}).write_text(\'text\')"',
	'cat core/CONTEXT.md', 'cat .agents/skills/inbox/SKILL.md', 'cat .git/config',
])
def test_post_shell_skips_non_reads_and_exempt_paths(context_chain_scope, command):
	context_chain_scope('nearest')
	proc = _post(command)
	assert proc.returncode == 0 and _additional(proc) == '', proc.stderr


def test_post_shell_skips_subagents(context_chain_scope):
	context_chain_scope('nearest')
	assert _additional(_post(f'cat {REL}', agent_id='worker')) == ''


def test_post_shell_respects_tracking_switch(context_chain_scope):
	context_chain_scope('nearest')
	assert _additional(_post(f'cat {REL}', {'WOS_FEATURES_OFF': 'subtree-read-tracking'})) == ''


def test_failed_shell_does_not_inject(context_chain_scope):
	context_chain_scope('nearest')
	assert _additional(_post(f'cat {REL}', hook_event_name='PostToolUseFailure')) == ''


def test_post_shell_batches_distinct_contexts_and_logs_delivery(context_chain_scope, tmp_path):
	context_chain_scope('nearest')
	sid, log = f'test-{uuid.uuid4()}', tmp_path / 'ctx.jsonl'
	proc = _post(f'cat {OTHER}; sed -n 1p {REL} {REL}; git log -- core/hooks/read/chain.py', {
		'WOS_CTX_LOG': str(log), 'WOS_CTX_LOG_SESSION': sid, 'WOS_CTX_LOG_ALLOW_PYTEST': '1',
	}, session_id=sid)
	body = _additional(proc)
	assert proc.returncode == 0 and body.count(TAG) == 1
	assert body.count('[WOS context —') == 2 and OTHER_CTX in body
	paths = [NEAREST.relative_to(WORKSPACE_ROOT).as_posix(), OTHER_CTX]
	assert [json.loads(line) for line in log.read_text(encoding='utf-8').splitlines()] == [{
		'session_id': sid, 'source': 'shell', 'paths': paths,
		'count': 2, 'bytes': len(body.encode('utf-8')),
	}]
	assert _additional(_post(f'cat {REL} {OTHER}', session_id=sid)) == ''
