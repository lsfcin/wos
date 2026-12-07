# Regression for b20260924-rtk-commit-false-ok: never wrap `git commit` in rtk, and verify `git commit -q` fails non-zero on pre-commit refusal.
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import WORKSPACE_ROOT
from platform_law import interpreter
from test_bash_compact_rewrite import rtk_path  # noqa: F401 — pytest fixture

SHIM = WORKSPACE_ROOT / 'core/hooks/compact/bash-compact-rewrite.py'


def _rewrite(command: str, path: str) -> str | None:
	payload = {'session_id': 'b20260924', 'cwd': str(WORKSPACE_ROOT), 'tool_name': 'Bash',
	           'tool_input': {'command': command}}
	done = subprocess.run([interpreter(), str(SHIM)], input=json.dumps(payload),
	                      capture_output=True, text=True, env={**os.environ, 'PATH': path}, encoding='utf-8')
	assert done.returncode == 0, done.stderr
	return json.loads(done.stdout)['hookSpecificOutput']['updatedInput']['command'] if done.stdout.strip() else None


@pytest.mark.parametrize('command', [
	'git commit -m "fix"',
	'git commit -q -m "fix"',
	'git -C /tmp/repo commit -m "fix"',
	'GIT_AUTHOR_NAME=x git -c user.name=x commit -m "fix"',
	'cd /tmp && git commit -m "fix"',
	'git status && git commit -m "fix"',
	'cd /tmp\ngit commit -m "fix"',
	"git commit -m 'line1\nls prose'",
])
def test_git_commit_is_never_rewritten(command: str, rtk_path: str) -> None:
	assert _rewrite(command, rtk_path) is None


def test_multiline_rewrites_safe_lines_around_git_commit(rtk_path: str) -> None:
	assert _rewrite('cd /tmp\ngit status\ngit commit -m "ok"', rtk_path) == 'cd /tmp\nrtk git status\ngit commit -m "ok"'


def test_safe_git_commands_mentioning_commit_stay_rewritable(rtk_path: str) -> None:
	assert _rewrite('git log --grep="git commit"', rtk_path) == 'rtk git log --grep="git commit"'


def test_git_commit_quiet_reports_failure_when_pre_commit_refuses(tmp_path: Path) -> None:
	repo = tmp_path / 'repo'
	repo.mkdir()
	subprocess.run(['git', 'init', '-q', str(repo)], check=True)
	subprocess.run(['git', '-C', str(repo), 'config', 'user.email', 't@example.com'], check=True)
	subprocess.run(['git', '-C', str(repo), 'config', 'user.name', 'Test'], check=True)
	(repo / 'a.txt').write_text('one\n', encoding='utf-8', newline='\n')
	subprocess.run(['git', '-C', str(repo), 'add', 'a.txt'], check=True)
	subprocess.run(['git', '-C', str(repo), 'commit', '--no-verify', '-q', '-m', 'init'], check=True)
	head_before = subprocess.check_output(['git', '-C', str(repo), 'rev-parse', 'HEAD'],
	                                      text=True, encoding='utf-8').strip()

	hook = repo / '.git/hooks/pre-commit'
	hook.write_text('#!/bin/sh\necho "blocked" >&2\nexit 1\n', encoding='utf-8', newline='\n')
	hook.chmod(0o755)
	(repo / 'a.txt').write_text('two\n', encoding='utf-8', newline='\n')
	subprocess.run(['git', '-C', str(repo), 'add', 'a.txt'], check=True)
	res = subprocess.run(['git', '-C', str(repo), '-c', f'core.hooksPath={repo / ".git/hooks"}',
	                      'commit', '-q', '-m', 'bad'],
	                     capture_output=True, text=True, encoding='utf-8')
	head_after = subprocess.check_output(['git', '-C', str(repo), 'rev-parse', 'HEAD'],
	                                     text=True, encoding='utf-8').strip()
	assert res.returncode != 0
	assert head_after == head_before
