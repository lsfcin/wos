# T0: transparent CONTEXT.md injection (D1 on PostToolUse:Read + D2 on cold write), dedup, and 5-harness delivery.
import json
import os
import subprocess
import sys
import uuid
from concurrent.futures import ThreadPoolExecutor

import pytest

from conftest import WORKSPACE_ROOT
from hook_input import mark_lod_pending
from platform_law import interpreter
from test_context_chain_scope import context_chain_scope  # noqa: F401 — registers fixture

sys.path.insert(0, str(WORKSPACE_ROOT / 'core/hooks/read'))
from chain import format_context_inject  # noqa: E402
from code_lod import write_code_lod  # noqa: E402
from md_lod import write_lod_file  # noqa: E402

TARGET = WORKSPACE_ROOT / 'core/hooks/entropy/dashboard/entropy_report.py'
SIBLING = WORKSPACE_ROOT / 'core/hooks/entropy/dashboard/entropy-dashboard.py'
NEAREST = TARGET.with_name('CONTEXT.md')
LONG_MD = WORKSPACE_ROOT / 'core/hooks/SPECS.md'
TAG = '[WOS context — core/hooks/entropy/dashboard/CONTEXT.md'


def _run_hook(rel: str, payload: dict, extra_env: dict | None = None) -> subprocess.CompletedProcess:
	return subprocess.run(
		[interpreter(), str(WORKSPACE_ROOT / 'core/hooks' / rel)],
		input=json.dumps(payload), capture_output=True, text=True, encoding='utf-8',
		env={**os.environ, **(extra_env or {})}, cwd=str(WORKSPACE_ROOT), check=False,
	)


def _additional(proc: subprocess.CompletedProcess) -> str:
	return json.loads(proc.stdout).get('hookSpecificOutput', {}).get('additionalContext', '') if proc.stdout.strip() else ''


def test_d1_read_injects_once_guards_batch_and_unlocks_next_turn(context_chain_scope):
	context_chain_scope('nearest')
	sid = f'test-{uuid.uuid4()}'
	first = _run_hook('read/context-tracker.py', {'session_id': sid, 'tool_name': 'Read', 'tool_input': {'file_path': str(TARGET)}})
	assert first.returncode == 0 and TAG in _additional(first)

	# Second Read in same subtree must NOT duplicate CONTEXT.md.
	second = _run_hook('read/context-tracker.py', {'session_id': sid, 'tool_name': 'Read', 'tool_input': {'file_path': str(SIBLING)}})
	assert second.returncode == 0 and _additional(second) == ''

	# Same-batch Edit (within grace window) stays blocked without duplicating the body.
	edit = {'session_id': sid, 'tool_name': 'Edit', 'tool_input': {'file_path': str(TARGET), 'old_string': 'a', 'new_string': 'b'}}
	same_batch = _run_hook('read/context-gate.py', edit)
	assert same_batch.returncode == 2 and 'already delivered above' in same_batch.stderr and '[WOS context —' not in same_batch.stderr

	# Next-turn Edit passes cleanly with zero retry.
	assert _run_hook('read/context-gate.py', edit, extra_env={'WOS_CONTEXT_INJECT_GRACE': '0'}).returncode == 0


def test_d1_parallel_reads_emit_context_exactly_once(context_chain_scope):
	context_chain_scope('nearest')
	sid = f'test-{uuid.uuid4()}'
	targets = [TARGET, SIBLING] * 6
	with ThreadPoolExecutor(max_workers=len(targets)) as pool:
		outputs = list(pool.map(lambda p: _additional(_run_hook('read/context-tracker.py', {
			'session_id': sid, 'tool_name': 'Read', 'tool_input': {'file_path': str(p)},
		})), targets))
	assert len([o for o in outputs if o]) == 1


def test_d1_parallel_explicit_context_read_suppresses_duplicate(context_chain_scope):
	context_chain_scope('nearest')
	sid = f'test-{uuid.uuid4()}'
	assert _run_hook('read/context-gate.py', {'session_id': sid, 'tool_name': 'Read', 'tool_input': {'file_path': str(NEAREST)}}).returncode == 0
	post = _run_hook('read/context-tracker.py', {'session_id': sid, 'tool_name': 'Read', 'tool_input': {'file_path': str(TARGET)}})
	assert post.returncode == 0 and _additional(post) == ''


@pytest.mark.parametrize('mode', ['wos_lod_code', 'wos_lod_md', 'lod_pending'])
def test_d1_works_on_lod_rewritten_reads(context_chain_scope, mode):
	context_chain_scope('nearest')
	sid = f'test-{uuid.uuid4()}'
	if mode == 'wos_lod_code':
		read_path, expected = write_code_lod(TARGET), TAG
	elif mode == 'wos_lod_md':
		read_path, expected = write_lod_file(LONG_MD), '[WOS context — core/hooks/CONTEXT.md'
	else:
		mark_lod_pending(sid, str(TARGET))
		read_path, expected = TARGET, TAG
	r = _run_hook('read/context-tracker.py', {'session_id': sid, 'tool_name': 'Read', 'tool_input': {'file_path': str(read_path)}})
	assert r.returncode == 0 and expected in _additional(r)


def test_d1_skips_subagents_and_respects_precompact_wipe(context_chain_scope):
	context_chain_scope('nearest')
	sid = f'test-{uuid.uuid4()}'
	assert _additional(_run_hook('read/context-tracker.py', {
		'session_id': sid, 'agent_id': 'worker-1', 'tool_name': 'Read', 'tool_input': {'file_path': str(TARGET)},
	})) == ''
	assert TAG in _additional(_run_hook('read/context-tracker.py', {'session_id': sid, 'tool_name': 'Read', 'tool_input': {'file_path': str(TARGET)}}))
	assert _run_hook('session/precompact-wipe.py', {'session_id': sid}).returncode == 0
	assert TAG in _additional(_run_hook('read/context-tracker.py', {'session_id': sid, 'tool_name': 'Read', 'tool_input': {'file_path': str(TARGET)}}))


def test_d2_cold_write_delivers_once_guards_batch_and_unlocks_retry(context_chain_scope):
	context_chain_scope('nearest')
	sid = f'test-{uuid.uuid4()}'
	edit = {'session_id': sid, 'tool_name': 'Edit', 'tool_input': {'file_path': str(TARGET), 'old_string': 'a', 'new_string': 'b'}}
	first = _run_hook('read/context-gate.py', edit)
	assert first.returncode == 2 and 'CONTEXT.md delivered below' in first.stderr and TAG in first.stderr

	sib = _run_hook('read/context-gate.py', {'session_id': sid, 'tool_name': 'Edit', 'tool_input': {'file_path': str(SIBLING), 'old_string': 'a', 'new_string': 'b'}})
	assert sib.returncode == 2 and 'already delivered above' in sib.stderr and '[WOS context —' not in sib.stderr
	assert _run_hook('read/context-gate.py', edit, extra_env={'WOS_CONTEXT_INJECT_GRACE': '0'}).returncode == 0


def test_context_injection_omits_even_small_routing_tables(tmp_path):
	ctx = tmp_path / 'CONTEXT.md'
	head = '# Dir\n> Curated rules.'
	routing = '<!-- routing:start -->\n## Routing\n| File |\n| --- |\n| target.py |\n'
	ctx.write_text(f'{head}\n\n{routing}<!-- routing:end -->\n', encoding='utf-8', newline='\n')
	assert format_context_inject(ctx).splitlines()[1:] == [
		*head.splitlines(), '', f'_(routing omitted — Read `{ctx}` from line 4 if needed)_',
	]
	assert routing in ctx.read_text(encoding='utf-8')
	ctx.write_text(head, encoding='utf-8', newline='\n')
	assert format_context_inject(ctx).endswith('\n' + head)


def test_antigravity_spool_defers_seen_until_pre_invocation(context_chain_scope):
	context_chain_scope('nearest')
	sid, shim = f'test-{uuid.uuid4()}', WORKSPACE_ROOT / 'core/hooks/antigravity/antigravity_policy.py'
	env = {**os.environ, 'WOS_FEATURES_OFF': 'branch-lock'}

	def run_agy(event: str, payload: dict) -> dict:
		r = subprocess.run([interpreter(), str(shim), event], input=json.dumps(payload),
		                   capture_output=True, text=True, encoding='utf-8', env=env, cwd=str(WORKSPACE_ROOT), check=True)
		return json.loads(r.stdout)

	assert run_agy('PostToolUse', {'conversationId': sid, 'toolCall': {'name': 'read_file', 'args': {'Path': str(TARGET)}}}) == {}
	# Sibling edit BEFORE PreInvocation still blocks (model hasn't received spool yet).
	pre_before = run_agy('PreToolUse', {'conversationId': sid, 'toolCall': {'name': 'edit_file', 'args': {'Path': str(TARGET), 'Target': 'a', 'Replacement': 'b'}}})
	assert pre_before['decision'] == 'deny' and 'CONTEXT GATE' in pre_before.get('reason', '')

	inv1 = run_agy('PreInvocation', {'conversationId': sid, 'invocationNum': 2})
	assert TAG in '\n'.join(s.get('ephemeralMessage', '') for s in inv1.get('injectSteps', []))
	inv2 = run_agy('PreInvocation', {'conversationId': sid, 'invocationNum': 3})
	assert '[WOS context —' not in '\n'.join(s.get('ephemeralMessage', '') for s in inv2.get('injectSteps', []))
	assert run_agy('PreToolUse', {'conversationId': sid, 'toolCall': {'name': 'edit_file', 'args': {'Path': str(TARGET), 'Target': 'a', 'Replacement': 'b'}}})['decision'] == 'allow'


def test_copilot_and_codex_post_tool_deliver_d1_context(context_chain_scope):
	context_chain_scope('nearest')
	cop = subprocess.run(
		[interpreter(), str(WORKSPACE_ROOT / 'core/hooks/copilot/copilot-post-tool.py')],
		input=json.dumps({'cwd': str(WORKSPACE_ROOT), 'tool_name': 'read_file', 'tool_input': {'file_path': str(TARGET)}}),
		capture_output=True, text=True, encoding='utf-8',
		env={**os.environ, 'COPILOT_SESSION_ID': f'test-{uuid.uuid4()}'}, cwd=str(WORKSPACE_ROOT), check=True,
	)
	assert TAG in json.loads(cop.stdout)['hookSpecificOutput']['additionalContext']

	cdx = subprocess.run(
		[interpreter(), str(WORKSPACE_ROOT / 'core/hooks/codex/policy.py')],
		input=json.dumps({'hook_event_name': 'PostToolUse', 'session_id': f'test-{uuid.uuid4()}',
		                  'cwd': str(WORKSPACE_ROOT), 'tool_name': 'Read', 'tool_input': {'file_path': str(TARGET)}}),
		capture_output=True, text=True, encoding='utf-8', cwd=str(WORKSPACE_ROOT), check=True,
	)
	assert TAG in json.loads(cdx.stdout)['hookSpecificOutput']['additionalContext']


def test_context_inject_off_restores_classic_block(context_chain_scope, tmp_path):
	context_chain_scope('nearest')
	prof = tmp_path / 'profile.txt'
	rows = [r for r in prof.read_text(encoding='utf-8').splitlines() if not r.startswith('setting\tcontext-inject\t')]
	prof.write_text('\n'.join(rows + ['setting\tcontext-inject\toff']) + '\n', encoding='utf-8', newline='\n')
	sid = f'test-{uuid.uuid4()}'
	assert _additional(_run_hook('read/context-tracker.py', {'session_id': sid, 'tool_name': 'Read', 'tool_input': {'file_path': str(TARGET)}})) == ''
	blk = _run_hook('read/context-gate.py', {'session_id': sid, 'tool_name': 'Edit', 'tool_input': {'file_path': str(TARGET), 'old_string': 'a', 'new_string': 'b'}})
	assert blk.returncode == 2 and '[WOS context —' not in blk.stderr and 'Read in 1 batch' in blk.stderr


def test_d3_full_scope_delivers_each_head_once(context_chain_scope):
	context_chain_scope('full', inject='on')
	sid = f'test-{uuid.uuid4()}'
	# PreToolUse Read passes transparently even in full+D3 mode
	assert _run_hook('read/context-gate.py', {'session_id': sid, 'tool_name': 'Read', 'tool_input': {'file_path': str(TARGET)}}).returncode == 0
	# PostToolUse delivers heads root-down, including the closest context.
	inj1 = _additional(_run_hook('read/context-tracker.py', {'session_id': sid, 'tool_name': 'Read', 'tool_input': {'file_path': str(TARGET)}}))
	assert '[WOS context — core/CONTEXT.md (ancestor head; loaded)]' in inj1 and TAG in inj1
	assert '_(routing omitted — Read `core/CONTEXT.md` from line ' in inj1
	assert '## Routing' not in inj1 and '<!-- routing:start -->' not in inj1
	assert inj1.index('core/CONTEXT.md') < inj1.index('core/hooks/entropy/dashboard/CONTEXT.md')
	# Reading a sibling subtree delivers ONLY the unseen leaf, not shared ancestors
	other = WORKSPACE_ROOT / 'core/hooks/routing/hoist.py'
	inj2 = _additional(_run_hook('read/context-tracker.py', {'session_id': sid, 'tool_name': 'Read', 'tool_input': {'file_path': str(other)}}))
	assert '[WOS context — core/hooks/routing/CONTEXT.md (loaded;' in inj2
	assert '[WOS context — core/CONTEXT.md' not in inj2
	assert '[WOS context — core/hooks/CONTEXT.md' not in inj2
	# Visiting a former ancestor directly adds nothing.
	payload = {'session_id': sid, 'tool_name': 'Read',
	           'tool_input': {'file_path': str(WORKSPACE_ROOT / 'core/hooks/file_law.py')}}
	assert _additional(_run_hook('read/context-tracker.py', payload)) == ''


def test_d1_skips_untracked_skill_mirror_context(context_chain_scope):
	context_chain_scope('full', inject='on')
	sid = f'test-{uuid.uuid4()}'
	mirror_skill = WORKSPACE_ROOT / '.agents/skills/inbox/SKILL.md'
	out = _additional(_run_hook('read/context-tracker.py', {'session_id': sid, 'tool_name': 'Read', 'tool_input': {'file_path': str(mirror_skill)}}))
	assert out == ''


def test_d2_full_scope_cold_write_embeds_full_chain(context_chain_scope):
	context_chain_scope('full', inject='on')
	sid = f'test-{uuid.uuid4()}'
	blk = _run_hook('read/context-gate.py', {'session_id': sid, 'tool_name': 'Edit', 'tool_input': {'file_path': str(TARGET), 'old_string': 'a', 'new_string': 'b'}})
	assert blk.returncode == 2 and '[WOS context — core/CONTEXT.md' in blk.stderr and TAG in blk.stderr
	ok = _run_hook('read/context-gate.py', {'session_id': sid, 'tool_name': 'Edit', 'tool_input': {'file_path': str(TARGET), 'old_string': 'a', 'new_string': 'b'}}, {'WOS_CONTEXT_INJECT_GRACE': '0'})
	assert ok.returncode == 0


@pytest.mark.parametrize('allowed,session_matches', [(False, True), (True, False), (True, True)])
def test_context_log_guards_and_fields(context_chain_scope, tmp_path, allowed, session_matches):
	context_chain_scope('nearest')
	sid, log = f'test-{uuid.uuid4()}', tmp_path / 'ctx.jsonl'
	proc = _run_hook('read/context-tracker.py', {
		'session_id': sid, 'tool_name': 'Read', 'tool_input': {'file_path': str(TARGET)},
	}, {'WOS_CTX_LOG': str(log), 'PYTEST_CURRENT_TEST': 'context logger regression',
	    'WOS_CTX_LOG_ALLOW_PYTEST': str(int(allowed)),
	    'WOS_CTX_LOG_SESSION': sid if session_matches else 'another-session'})
	body = _additional(proc)
	assert proc.returncode == 0 and TAG in body
	if allowed and session_matches:
		assert [json.loads(line) for line in log.read_text(encoding='utf-8').splitlines()] == [{
			'session_id': sid, 'source': 'read', 'paths': [NEAREST.relative_to(WORKSPACE_ROOT).as_posix()],
			'count': 1, 'bytes': len(body.encode('utf-8')),
		}]
	else:
		assert not log.exists()


def test_nearest_head_is_also_claimed_as_ancestor(context_chain_scope):
	context_chain_scope('full', inject='on')
	payload = {'session_id': f'test-{uuid.uuid4()}', 'tool_name': 'Read'}
	payload['tool_input'] = {'file_path': str(WORKSPACE_ROOT / 'core/hooks/file_law.py')}
	first = _additional(_run_hook('read/context-tracker.py', payload))
	assert '[WOS context — core/hooks/CONTEXT.md (loaded;' in first
	payload['tool_input'] = {'file_path': str(TARGET)}
	second = _additional(_run_hook('read/context-tracker.py', payload))
	assert TAG in second and '[WOS context — core/hooks/CONTEXT.md' not in second
