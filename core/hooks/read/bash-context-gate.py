#!/usr/bin/env python3
# PreToolUse: Bash — require the nearest CONTEXT.md for writes, or the full chain in full scope.
# Known residual hole: writes inside an interpreter (e.g. python -c "open(path, 'w')") escape.
import re
import shlex
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import feature_law  # noqa: E402
from chain import (
	EXEMPT_NAMES,
	SKIP_PARTS,
	context_chain,
	emit_block_with_context,
	inject_pending_in_batch,
	paths_in,
)
from hook_input import capability, command_only, is_subagent, load_seen, normalise, parse_stdin
from platform_law import WORKSPACE_ROOT  # noqa: E402

# Keep quoted operators inside words and separate redirections from the command's arguments.
SHELL_TOKEN = re.compile(r"""
	(?P<comment>\#[^\n]*)
	| (?P<continuation>\\\n)
	| (?P<redirect>&>>?|\d*(?:>>|>[|&]?|<<<|<<-?|<[&>]?))
	| (?P<separator>[\n;|&()])
	| (?P<word>(?:'[^']*'|"(?:\\.|[^"\\])*"|\\[^\n]|[^\s'"\\;|&<>()])+)
""", re.S | re.X)
ASSIGNMENT = re.compile(r'[A-Za-z_]\w*=')
COMMAND_PREFIXES = {'command', 'env', 'sudo', 'rtk', 'proxy', 'if', 'then', 'elif', 'else',
                    'while', 'until', 'do', '{', '!'}
WRITERS = {'sed', 'tee', 'mv', 'cp', 'rm', 'touch', 'truncate', 'ln'}
VALUE_OPTIONS = {
	'sed': {'e', 'f', 'l', '--expression', '--file', '--line-length'},
	'touch': {'d', 'r', 't', '--date', '--reference', '--time'},
	'truncate': {'r', 's', '--reference', '--size'},
	**dict.fromkeys(('cp', 'mv', 'ln'), {'S', 't', '--suffix', '--target-directory'}),
}


def _write_operands(words: list[str]) -> list[str]:
	start = 0
	while start < len(words) and (ASSIGNMENT.match(words[start])
	                             or words[start] in COMMAND_PREFIXES):
		start += 1
	if start == len(words) or (name := Path(words[start]).name) not in WRITERS:
		return []

	value_options = VALUE_OPTIONS.get(name, set())
	options: dict[str, str] = {}
	operands: list[str] = []
	args = iter(words[start + 1:])
	for arg in args:
		if arg == '--':
			operands.extend(filter(None, args))
			break
		if arg.startswith('--'):
			option, sep, value = arg.partition('=')
			options[option] = next(args, '') if option in value_options and not sep else value
		elif arg.startswith('-') and len(arg) > 1:
			for index, option in enumerate(arg[1:], 2):
				if option in value_options:
					options[option] = arg[index:] or next(args, '')
					break
				options[option] = ''
				if name == 'sed' and option == 'i':  # The rest is a backup suffix.
					break
		elif arg:
			operands.append(arg)

	if options.keys() & {'--help', '--version'}:
		return []
	if name == 'sed':
		if not options.keys() & {'i', '--in-place'}:
			return []
		return operands if options.keys() & {'e', 'f', '--expression', '--file'} else operands[1:]
	if name in ('cp', 'mv', 'ln'):
		directory = options.get('--target-directory', options.get('t', ''))
		if directory:
			return [*operands, directory] if name == 'mv' else [directory]
		if name == 'ln' and len(operands) == 1:
			return [Path(operands[0]).name]
		if name != 'mv':
			return operands[-1:]
	return operands


def _write_targets(command: str, cwd: str) -> set[Path]:
	"""Collect static write targets, including files that the command will create."""
	words: list[str] = []
	targets: list[tuple[Path, str]] = []
	folder = Path(cwd)
	subshells: list[Path] = []
	heredocs: list[tuple[str, str]] = []
	redirect = ''
	position = 0
	while token := SHELL_TOKEN.search(command, position):
		position = token.end()
		if token.lastgroup == 'separator':
			targets.extend((folder, word) for word in _write_operands(words))
			if (len(words) == 2 and words[0] == 'cd' and not any(ch in words[1] for ch in '$`')
					and (folder / words[1]).is_dir()):
				folder /= words[1]
			words.clear()
			redirect = ''
			separator = token.group()
			if separator == '(':
				subshells.append(folder)
			elif separator == ')' and subshells:
				folder = subshells.pop()
			elif separator == '\n':
				for operator, delimiter in heredocs:
					indent = r'\t*' if operator == '<<-' else ''
					end = re.compile(rf'^{indent}{re.escape(delimiter)}(?:\n|$)', re.M)
					match = end.search(command, position)
					position = match.end() if match else len(command)
				heredocs.clear()
		elif token.lastgroup == 'redirect':
			redirect = token.group().lstrip('0123456789')
		elif token.lastgroup == 'word':
			try:
				word, = shlex.split(token.group())
			except ValueError:
				word = token.group().strip('\'"')
			if redirect in ('<<', '<<-'):
				heredocs.append((redirect, word))
			elif word and redirect.startswith(('>', '&>')):
				if redirect != '>&' or (not word.isdecimal() and word != '-'):
					targets.append((folder, word))
			elif not redirect:
				words.append(word)
			redirect = ''
	targets.extend((folder, word) for word in _write_operands(words))

	paths = set()
	for folder, word in targets:
		if any(ch in word for ch in '$`'):
			continue
		try:
			path = (folder / word).resolve()
		except (OSError, RuntimeError, ValueError):
			continue
		if (path.is_relative_to(WORKSPACE_ROOT) and path.name not in EXEMPT_NAMES
				and not SKIP_PARTS.intersection(path.parts)):
			paths.add(path)
	return paths


def main() -> int:
	# The other half of context-chain; see the note in context-gate.py.
	if not feature_law.is_enabled('context-chain'):
		return 0
	raw, tool, tool_input, session_id, cwd = parse_stdin()
	# By capability, never by name: a harness may expose a second shell (PowerShell on Windows),
	# and this gate is the workspace's premise. See hook_input.capability.
	if capability(tool, tool_input) != 'shell':
		return 0
	if is_subagent(raw):
		return 0
	command = str(tool_input.get('command', ''))
	if not command:
		return 0
	nearest = feature_law.setting('context-chain-scope', 'full') == 'nearest'
	inject_enabled = feature_law.setting('context-inject', 'on') != 'off'
	if nearest or inject_enabled:
		paths = _write_targets(command, cwd)
		if not paths:
			return 0
		seen = load_seen(session_id)
	else:
		seen = load_seen(session_id)
		paths = paths_in(command_only(command), cwd, files_only=True)
	unseen: list[Path] = []
	seen_keys: set[str] = set()
	for path in paths:
		chain = context_chain(path, nearest=nearest)
		if not nearest and inject_enabled:
			chain = list(reversed(chain))
		for ctx in chain:
			key = normalise(str(ctx))
			if key in seen_keys:
				continue
			if key not in seen or (inject_enabled and inject_pending_in_batch(session_id, ctx)):
				seen_keys.add(key)
				unseen.append(ctx)
	if not unseen:
		return 0
	unseen.sort(key=str)
	emit_block_with_context('⛔ CONTEXT GATE (Bash) — Read in 1 batch, then retry:', unseen, session_id,
	                        nearest=nearest, inject_enabled=inject_enabled)
	return 2


sys.exit(main())
