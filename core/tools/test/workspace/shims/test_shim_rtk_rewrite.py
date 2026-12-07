# T0: cross-harness RTK command rewriting across Antigravity, opencode, and Copilot shims.
import json
import os
import subprocess
import uuid

import pytest

from conftest import WORKSPACE_ROOT
from platform_law import interpreter
from test_bash_compact_rewrite import rtk_path  # noqa: F401 — pytest fixture


@pytest.fixture
def rtk_env(rtk_path, tmp_path):
	return {**os.environ, 'PATH': rtk_path, 'RTK_COMPACT_DIR': str(tmp_path)}


def test_antigravity_overwrite_and_net_gain_filter(rtk_env):
	shim = WORKSPACE_ROOT / 'core/hooks/antigravity/antigravity_policy.py'
	sid = str(uuid.uuid4())
	res = subprocess.run([interpreter(), str(shim), 'PreToolUse'],
	                     input=json.dumps({'conversationId': sid, 'toolCall': {
	                         'name': 'run_command', 'args': {'CommandLine': 'git diff HEAD~1'}}}),
	                     capture_output=True, text=True, cwd=str(WORKSPACE_ROOT), env=rtk_env, encoding='utf-8')
	assert res.returncode == 0
	assert json.loads(res.stdout).get('overwrite') == {'CommandLine': 'rtk git diff HEAD~1'}

	short = subprocess.run([interpreter(), str(shim), 'PreToolUse'],
	                       input=json.dumps({'conversationId': sid, 'toolCall': {
	                           'name': 'run_command', 'args': {'CommandLine': 'git status'}}}),
	                       capture_output=True, text=True, cwd=str(WORKSPACE_ROOT), env=rtk_env, encoding='utf-8')
	assert 'overwrite' not in json.loads(short.stdout)


def test_copilot_pre_tool_emits_modified_args(rtk_env):
	shim = WORKSPACE_ROOT / 'core/hooks/copilot/copilot-pre-tool.py'
	res = subprocess.run([interpreter(), str(shim)],
	                     input=json.dumps({'cwd': str(WORKSPACE_ROOT), 'tool_name': 'bash',
	                                       'tool_input': {'command': 'git diff', 'description': 'd'}}),
	                     capture_output=True, text=True, cwd=str(WORKSPACE_ROOT), env=rtk_env, encoding='utf-8')
	assert res.returncode == 0
	out = json.loads(res.stdout)
	assert out.get('modifiedArgs') == {'command': 'rtk git diff', 'description': 'd'}


def test_opencode_before_rewrites_command_and_cmd(rtk_env):
	plugin = (WORKSPACE_ROOT / '.opencode/plugins/workspace-policy.js').as_uri()
	js = ('const m = await import(process.argv[1]); const h = await m.WorkspacePolicy({client: {}});'
	      'const out1 = {args: {command: "git log -n 5"}};'
	      'await h["tool.execute.before"]({tool: "bash"}, out1);'
	      'const out2 = {args: {cmd: "git commit -m x"}};'
	      'await h["tool.execute.before"]({tool: "bash"}, out2);'
	      'console.log(JSON.stringify({c1: out1.args.command, c2: out2.args.cmd}));')
	res = subprocess.run(['node', '--input-type=module', '-e', js, plugin],
	                     capture_output=True, text=True, cwd=str(WORKSPACE_ROOT), env=rtk_env, encoding='utf-8')
	assert res.returncode == 0, res.stderr
	assert json.loads(res.stdout) == {'c1': 'rtk git log -n 5', 'c2': 'git commit -m x'}
