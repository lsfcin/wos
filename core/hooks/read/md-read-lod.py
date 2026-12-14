#!/usr/bin/env python3
# PreToolUse: Read — serve a deterministic LOD outline before full reads of long Markdown files.
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import feature_law  # noqa: E402
from chain import EXEMPT_NAMES, is_mirror_path  # noqa: E402
from platform_law import WORKSPACE_ROOT  # noqa: E402
from code_lod import record_lod_event  # noqa: E402
from hook_input import (  # noqa: E402
	capability,
	consume_lod_pending,
	is_bounded_read,
	is_subagent,
	load_md_lod_seen,
	mark_lod_pending,
	mark_md_lod_seen,
	parse_stdin,
)
from md_lod import HARD_CAP_BYTES, build_lod, needs_lod, write_lod_file  # noqa: E402


def main() -> int:
	if not feature_law.is_enabled('md-surgical-reads'):
		return 0
	raw, tool, tool_input, session_id, _ = parse_stdin()
	if is_subagent(raw) or capability(tool, tool_input) != 'read':
		return 0
	fp = str(tool_input.get('file_path', ''))
	if not fp:
		return 0
	try:
		target = Path(fp).resolve()
	except OSError:
		return 0
	if (target.suffix.lower() != '.md' or target.name in EXEMPT_NAMES or target.parent.name == 'wos-lod'
	        or target.name == 'SKILL.md' or is_mirror_path(target)
	        or target.is_relative_to(WORKSPACE_ROOT / 'core/skills')):
		return 0
	if is_bounded_read(tool_input):
		consume_lod_pending(session_id, str(target))
		if str(target) in load_md_lod_seen(session_id):
			try:
				sz = target.stat().st_size
			except OSError:
				sz = 0
			record_lod_event(session_id, 'md', 'slice', target, sz, 0)
		return 0
	try:
		if not target.is_file():
			return 0
		size = target.stat().st_size
		text = target.read_text(encoding='utf-8', errors='replace')
	except OSError:
		return 0
	lines = len(text.splitlines())
	if not needs_lod(lines, size):
		return 0

	key = str(target)
	if key in load_md_lod_seen(session_id):
		if size <= HARD_CAP_BYTES:
			consume_lod_pending(session_id, key)
			record_lod_event(session_id, 'md', 'full', target, size, size)
			return 0
		print(f'⛔ MARKDOWN >50 KB — {target.name} ({size // 1024} KB, {lines}L): use offset/limit or grep.',
		      file=sys.stderr)
		return 2

	mark_md_lod_seen(session_id, key)
	if os.environ.get('WOS_NO_READ_REWRITE') == '1':
		print(f'⛔ READ OUTLINE FIRST — {target.name} ({lines}L, {size / 1024:.1f} KB):\n'
		      + build_lod(target, text).rstrip(), file=sys.stderr)
		return 2

	mark_lod_pending(session_id, key)
	lod_path = write_lod_file(target, text)
	record_lod_event(session_id, 'md', 'summary', target, size, lod_path.stat().st_size)
	note = (f'LOD: summary of {target.name} ({lines}L, {size / 1024:.1f} KB) — '
	        + ('see footer for slice/full.' if size <= HARD_CAP_BYTES else 'see footer for slice/grep (>50 KB).'))
	print(json.dumps({
		'hookSpecificOutput': {
			'hookEventName': 'PreToolUse',
			'updatedInput': {**tool_input, 'file_path': str(lod_path)},
			'additionalContext': note,
		}
	}))
	return 0


sys.exit(main())
