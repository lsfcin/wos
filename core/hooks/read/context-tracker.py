#!/usr/bin/env python3
# PostToolUse: Read and Bash — record CONTEXT.md, SPEC.md, interface, and PDF-twin reads (ROADMAP-verify.md W1).
#
# Consumed by context-gate.py, bash-context-gate.py, spec-read-gate.py, pre-read.py, and pdf-gate.py.
import ast
import json
import os
import re
import shlex
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
import feature_law  # noqa: E402
import read_matrix  # noqa: E402
from chain import (  # noqa: E402
	EXEMPT_NAMES,
	SKIP_PARTS,
	claim_inject,
	clear_inject_grace,
	context_chain,
	format_context_inject,
	has_inject_claim,
	is_mirror_path,
	paths_in,
)
from code_lod import source_from_lod  # noqa: E402
from hook_input import (  # noqa: E402
	_mark,
	capability,
	command_only,
	consume_lod_pending,
	is_subagent,
	load_seen,
	mark_iface_seen,
	mark_seen,
	normalise,
	parse_stdin,
)
from platform_law import WORKSPACE_ROOT  # noqa: E402

IFACE_SUFFIXES = ('.d.ts', '.pyi', '.dart.api', '.texif', '.csvif', '.tsvif')


def _is_twin(path: Path) -> bool:
	"""A PDF's twin is its interface: reading it unlocks the PDF for pdf-gate.py. The shape test
	runs first so the Read of any other .md never imports pdf_meta (and yaml with it)."""
	if path.suffix != '.md' or path.parent.name != path.stem:
		return False
	sys.path.insert(0, str(WORKSPACE_ROOT / 'core/tools/pdf'))
	import pdf_meta
	return pdf_meta.source_of(path) is not None


SHELL_READERS = {
	'cat', 'head', 'tail', 'sed', 'nl', 'awk', 'grep', 'rg', 'bat', 'less', 'more',
	'python', 'python3', 'node', 'jq', 'wc', 'cut', 'sort', 'uniq',
}
SHELL_PREFIXES = {'command', 'env', 'rtk', 'proxy', 'then', 'else', 'do', 'if', '!'}
SHELL_QUOTED = r"""'[^']*'|"(?:\\.|[^"\\])*"|\\."""
SHELL_WORD = rf"""(?:{SHELL_QUOTED}|[^\s;&|<>()'"\\])+"""
SHELL_SYNTAX = re.compile(
	rf"""(?P<redirect>(?:(?<![^\s;&|()])\d+)?(?:&>>?|[<>][<>]?-?)[ \t]*(?:&\d+|{SHELL_WORD}))"""
	rf"""|{SHELL_QUOTED}|(?P<comment>(?<![^\s;&|()])\#[^\n]*)|(?P<sep>&&|\|\||[;&|()\n])""",
)


def _shell_segments(command: str):
	"""Split at unquoted operators and discard redirection operands."""
	start, parts = 0, []
	for match in SHELL_SYNTAX.finditer(command):
		if not match.lastgroup:
			continue
		parts.append(command[start:match.start()])
		start = match.end()
		if match.lastgroup == 'sep':
			yield ' '.join(parts), match.group()
			parts.clear()
	yield ' '.join([*parts, command[start:]]), ''


def _python_literals(code: str) -> list[str]:
	"""Collect inline path candidates, excluding literal filenames opened for writing."""
	try:
		nodes = list(ast.walk(ast.parse(code)))
	except (SyntaxError, ValueError):
		return []
	writes = set()
	for node in nodes:
		if not isinstance(node, ast.Call) or not node.args:
			continue
		if isinstance(node.func, ast.Name) and node.func.id == 'open':
			mode = next((kw.value for kw in node.keywords if kw.arg == 'mode'), None)
			if mode is None and len(node.args) > 1:
				mode = node.args[1]
			if isinstance(mode, ast.Constant) and isinstance(mode.value, str) and any(ch in mode.value for ch in 'wax'):
				writes.add(node.args[0])
		elif (isinstance(node.func, ast.Attribute) and node.func.attr in ('write_text', 'write_bytes')
				and isinstance(node.func.value, ast.Call) and node.func.value.args):
			writes.add(node.func.value.args[0])
	return [node.value for node in nodes
	        if isinstance(node, ast.Constant) and isinstance(node.value, str) and node not in writes]


def _shell_targets(command: str, cwd: str) -> set[Path]:
	found: set[Path] = set()
	for segment, separator in _shell_segments(command_only(command)):
		try:
			words = shlex.split(segment)
		except ValueError:
			continue
		rtk_read = words[:2] == ['rtk', 'read']
		while words and (words[0] in SHELL_PREFIXES or re.match(r'^[A-Za-z_]\w*=', words[0])):
			words.pop(0)
		if not words:
			continue
		command_name, *args = words
		name = Path(command_name).name
		if name == 'cd' and separator in ('&&', ';', '\n') and len(args) == 1:
			directory = Path(cwd) / args[0]
			if directory.is_dir():
				cwd = str(directory)
		if name not in SHELL_READERS and not rtk_read:
			continue
		if name in ('python', 'python3') and args[:2] == ['-m', 'pytest']:
			continue
		if name == 'sed' and any(arg.startswith(('-i', '--in-place')) for arg in args):
			continue
		if name in ('python', 'python3') and len(args) >= 2 and args[0] == '-c':
			args = _python_literals(args[1]) + args[2:]
		else:
			found.update(paths_in(segment, cwd, files_only=True))
		if name == 'node' and len(args) >= 2 and args[0] == '-e':
			args += [literal for _, literal in re.findall(r'''(['"])([^'"\n]+)\1''', args[1])]
		# Handle plain names and quoted paths with spaces, which paths_in tokenizes.
		for arg in args:
			if not arg or arg.startswith('-') or any(ch in arg for ch in '$`'):
				continue
			try:
				candidate = Path(cwd) / arg
				if candidate.is_file():
					found.add(candidate.resolve())
			except (OSError, RuntimeError, ValueError):
				continue
	return found


def _maybe_inject_context(session_id: str, sources: list[Path], raw_payload: dict, source_kind: str) -> None:
	if not sources or is_subagent(raw_payload) or not feature_law.is_enabled('context-chain'):
		return
	if feature_law.setting('context-inject', 'on') == 'off':
		return
	nearest = feature_law.setting('context-chain-scope', 'full') == 'nearest'
	seen = load_seen(session_id)
	defer = os.environ.get('WOS_DEFER_INJECT_SEEN') == '1'
	chunks, injected_rel_paths = [], []
	for target in sources:
		if not target.is_relative_to(WORKSPACE_ROOT):
			continue
		if (target.name in EXEMPT_NAMES or target.parent.name == 'wos-lod'
				or SKIP_PARTS.intersection(target.parts) or is_mirror_path(target)):
			continue
		chain = list(reversed(context_chain(target, nearest=nearest)))
		for idx, ctx in enumerate(chain):
			norm = normalise(str(ctx))
			if norm in seen or has_inject_claim(session_id, ctx):
				continue
			body = format_context_inject(ctx, head_only=idx < len(chain) - 1)
			if not claim_inject(session_id, ctx):
				continue
			seen.add(norm)
			if defer:
				_mark(session_id, 'agy_post_seen', norm)
			else:
				mark_seen(session_id, norm)
			if body:
				chunks.append(body)
				injected_rel_paths.append(ctx.relative_to(WORKSPACE_ROOT).as_posix())
	if chunks:
		body = '\n\n'.join(chunks)
		_log_inject(session_id, source_kind, injected_rel_paths, body)
		print(json.dumps({'hookSpecificOutput': {
			'hookEventName': 'PostToolUse', 'additionalContext': body,
		}}, ensure_ascii=False))


def _log_inject(session_id: str, source_kind: str, paths: list[str], body: str) -> None:
	log_path = os.environ.get('WOS_CTX_LOG')
	if not log_path or os.environ.get('WOS_CTX_LOG_SESSION', session_id) != session_id:
		return
	if os.environ.get('PYTEST_CURRENT_TEST') and os.environ.get('WOS_CTX_LOG_ALLOW_PYTEST') != '1':
		return
	entry = {'session_id': session_id, 'source': source_kind, 'paths': paths,
	         'count': len(paths), 'bytes': len(body.encode('utf-8'))}
	try:
		with open(log_path, 'a', encoding='utf-8', newline='\n') as fh:
			fh.write(json.dumps(entry) + '\n')
	except OSError:
		pass


def _read_target(session_id: str, raw: str, tracking: bool) -> Path | None:
	if not raw:
		return None
	path = Path(normalise(raw))
	if consume_lod_pending(session_id, str(path)):
		return path if tracking else None
	if path.parent.name == 'wos-lod':
		if tracking and (info := source_from_lod(path)):
			if info[0] == 'interface':
				mark_iface_seen(session_id, normalise(str(info[1])))
			return Path(normalise(str(info[1])))
		return None
	# Read measurement has its own feature switch.
	if path.is_relative_to(WORKSPACE_ROOT):
		read_matrix.record(str(path))
	if not tracking:
		return None
	name = Path(raw).name
	if name == 'CONTEXT.md' or name.startswith('SPEC'):
		mark_seen(session_id, str(path))
		if name == 'CONTEXT.md':
			clear_inject_grace(session_id, path)
			return None
	elif raw.endswith(IFACE_SUFFIXES) or _is_twin(Path(raw)):
		mark_iface_seen(session_id, str(path))
	return path


def main() -> int:
	# The dispatcher wiring test observes this consultation even for empty payloads.
	tracking = feature_law.is_enabled('subtree-read-tracking')
	raw, tool, data, session_id, cwd = parse_stdin()
	action = capability(tool, data)
	if action == 'read':
		if target := _read_target(session_id, str(data.get('file_path', '')), tracking):
			_maybe_inject_context(session_id, [target], raw, action)
	elif action == 'shell' and tracking and not is_subagent(raw):
		if (raw.get('hook_event_name') or raw.get('hookEventName')) == 'PostToolUseFailure':
			return 0
		if command := str(data.get('command', '')).strip():
			_maybe_inject_context(session_id, sorted(_shell_targets(command, cwd)), raw, action)
	return 0


sys.exit(main())
