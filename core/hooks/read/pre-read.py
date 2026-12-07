#!/usr/bin/env python3
# PreToolUse: Read — transparently rewrite an unbounded read to an on-demand rich LOD interface.
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import feature_law  # noqa: E402
from chain import EXEMPT_NAMES, interface_state, prerequisites  # noqa: E402
from code_lod import HARD_CAP_BYTES, HARD_CAP_EXTS, record_lod_event, write_code_lod  # noqa: E402
from file_law import is_code_file  # noqa: E402
from hook_input import (  # noqa: E402
	announced,
	capability,
	consume_lod_pending,
	is_bounded_read,
	is_subagent,
	load_iface_seen,
	load_seen,
	mark_iface_seen,
	mark_lod_pending,
	parse_stdin,
)
from platform_law import WORKSPACE_ROOT  # noqa: E402


def codegraph_root(target: Path) -> Path | None:
	"""The nearest ancestor holding a `.codegraph` index, or None."""
	if not target.is_relative_to(WORKSPACE_ROOT / 'code') or not is_code_file(target):
		return None
	for directory in target.parents:
		if (directory / '.codegraph').is_dir():
			return directory
		if directory == WORKSPACE_ROOT:
			break
	return None


def _cg_note(session_id: str, target: Path) -> str:
	root = codegraph_root(target)
	if root is not None and not announced(session_id, 'cg_reminded', str(root)):
		return f'💡 codegraph indexed: codegraph explore "<question>" {root} | query "<symbol>" {root}'
	return ''


def main() -> int:
	if not feature_law.is_enabled('interface-first-reads'):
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
	if target.parent.name == 'wos-lod':
		return 0
	ext = target.suffix.lower()
	kind = ext.lstrip('.') or 'code'
	try:
		orig_sz = target.stat().st_size if target.is_file() else 0
	except OSError:
		orig_sz = 0
	if is_bounded_read(tool_input):
		consume_lod_pending(session_id, str(target))
		if interface_state(target)[0] == 'current' and str(target) in load_iface_seen(session_id):
			record_lod_event(session_id, kind, 'slice', target, orig_sz, 0)
		return 0

	state, _ = interface_state(target)
	if state == 'none':
		return 0
	if str(target) in load_iface_seen(session_id):
		if ext in HARD_CAP_EXTS and orig_sz > HARD_CAP_BYTES:
			print(f'⛔ TABULAR >50 KB — {target.name} ({orig_sz // 1024} KB): use offset/limit or grep.',
			      file=sys.stderr)
			return 2
		consume_lod_pending(session_id, str(target))
		record_lod_event(session_id, kind, 'full', target, orig_sz, orig_sz)
		if cg := _cg_note(session_id, target):
			print(cg)
		return 0

	gate_context = (feature_law.is_enabled('context-chain')
	                and feature_law.setting('context-chain-scope', 'full') == 'full'
	                and feature_law.setting('context-inject', 'on') == 'off')
	needed = prerequisites(target, load_seen(session_id), load_iface_seen(session_id),
	                       True, gate_context=gate_context)
	missing_ctx = [p for p in needed if p.name in EXEMPT_NAMES]
	if missing_ctx or os.environ.get('WOS_NO_READ_REWRITE') == '1':
		if not needed:
			return 0
		print(f'⛔ READ INTERFACE FIRST — {target}: read in 1 batch, then retry:', file=sys.stderr)
		for path in needed:
			note = '' if path.name in EXEMPT_NAMES else ' (interface)'
			print(f'   {path}{note}', file=sys.stderr)
		return 2

	lod_iface = write_code_lod(target)
	if lod_iface is None:
		if cg := _cg_note(session_id, target):
			print(cg)
		return 0
	mark_iface_seen(session_id, str(target))
	mark_lod_pending(session_id, str(target))
	record_lod_event(session_id, kind, 'interface', target, orig_sz, lod_iface.stat().st_size)
	levels = 'slice/grep (>50 KB)' if (ext in HARD_CAP_EXTS and orig_sz > HARD_CAP_BYTES) else 'slice/full'
	note = f'LOD: interface of {target.name} — see footer for {levels}.'
	if cg := _cg_note(session_id, target):
		note = f'{note} {cg}'
	print(json.dumps({
		'hookSpecificOutput': {
			'hookEventName': 'PreToolUse',
			'updatedInput': {**tool_input, 'file_path': str(lod_iface)},
			'additionalContext': note,
		}
	}))
	return 0


sys.exit(main())
