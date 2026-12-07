#!/usr/bin/env python3
# PreToolUse: Edit|Write — block edits to a spec-locked module until its SPEC.md is Read this session.
#
# Reads `> spec:` in CONTEXT.md and `status: locked` in the referenced SPEC.md (code/ROADMAP-spec-drive.md).
#
# Gradual coverage: creating a new file in a code/ module with no spec prints a non-blocking reminder.
# Session-dedup via the context-tracker marker.
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import feature_law  # noqa: E402
from hook_input import capability, load_seen, parse_stdin
from platform_law import WORKSPACE_ROOT  # noqa: E402

CODE_ROOT = WORKSPACE_ROOT / 'code'
EXEMPT_NAMES = {'CONTEXT.md', 'AGENTS.md', 'CLAUDE.md', 'README.md'}
SKIP_PARTS = {'.git', 'node_modules', 'dist', '.codegraph', '__pycache__', '.vscode'}
SPEC_LINE_RE = re.compile(r'^>\s*spec:\s*(\S.*?)\s*$', re.MULTILINE)
STATUS_RE = re.compile(r'(?:^|\s)status:\s*(\w+)', re.MULTILINE)


def find_spec_module(target: Path):
	"""Nearest ancestor dir whose CONTEXT.md declares `> spec:`.
	Returns (module_dir, spec_path_or_None, status) or None. status ∈ {locked, draft, optout}."""
	start = target if target.is_dir() else target.parent
	current = start
	result = None
	while current != WORKSPACE_ROOT and current != current.parent:
		ctx = current / 'CONTEXT.md'
		if ctx.is_file():
			match = SPEC_LINE_RE.search(ctx.read_text(errors='ignore', encoding='utf-8'))
			if match:
				spec_val = match.group(1).strip()
				if spec_val.lower() == 'none':
					result = (current, None, 'optout')
				else:
					spec_path = (current / spec_val).resolve()
					status = 'draft'
					if spec_path.is_file():
						header = spec_path.read_text(errors='ignore', encoding='utf-8').split('\n## ', 1)[0]
						status_match = STATUS_RE.search(header)
						if status_match:
							status = status_match.group(1).lower()
					result = (current, spec_path, status)
				break
		current = current.parent
	return result


def block(module_dir: Path, spec_path: Path) -> int:
	print(f'⛔ SPEC GATE — Read {spec_path} before editing {module_dir}.', file=sys.stderr)
	return 2


def remind() -> None:
	print('ℹ️ SPEC REMINDER — no SPECS.md (copy code/_templates/SPECS-module.md + add `> spec: SPECS.md` in CONTEXT.md).',
	      file=sys.stderr)


def main() -> int:
	if not feature_law.is_enabled('spec-read-gate'):
		return 0  # switched off: a disabled gate does not block, and does not pretend it ran
	_, tool, tool_input, session_id, _ = parse_stdin()
	result = 0
	if capability(tool, tool_input) == 'write':
		raw = str(tool_input.get('file_path', ''))
		target = Path(raw) if raw else None
		if target is not None and target.is_absolute():
			try:
				target = target.resolve()
			except OSError:
				target = None
		else:
			target = None
		in_code = target is not None and target.is_relative_to(CODE_ROOT)
		gated = in_code and target.name not in EXEMPT_NAMES and not SKIP_PARTS.intersection(target.parts)
		if gated:
			found = find_spec_module(target)
			if found is None:
				if not target.exists():
					remind()  # a write to a path that is not there yet is a file being created
			else:
				module_dir, spec_path, status = found
				if status == 'optout':
					result = 0
				elif spec_path is None or not spec_path.is_file():
					print(f'⛔ SPEC GATE — missing spec (`> spec:`): {spec_path}', file=sys.stderr)
					result = 2
				elif status != 'locked' or target == spec_path:
					result = 0
				elif str(spec_path) in load_seen(session_id):
					result = 0
				else:
					result = block(module_dir, spec_path)
	return result


sys.exit(main())
