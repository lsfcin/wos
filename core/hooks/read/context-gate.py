#!/usr/bin/env python3
# PreToolUse: Read|Edit|Write|Grep|NotebookEdit — require the nearest CONTEXT.md for writes,
# or the full chain for all access in full scope. Reads are recorded by context-tracker.py.
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import feature_law  # noqa: E402
from chain import (
	EXEMPT_NAMES,
	SKIP_PARTS,
	claim_inject,
	context_chain,
	emit_block_with_context,
	inject_pending_in_batch,
	prerequisites,
)
from hook_input import capability, is_subagent, load_iface_seen, load_seen, normalise, parse_stdin
from platform_law import WORKSPACE_ROOT  # noqa: E402

# The keys a file-touching call names its target with, in the order a payload carries them. Asked
# instead of a tool-name list (b20260901): a harness may name its file tool anything, and the gate
# that reads the name is the one that was silently weaker on Windows.
TARGET_KEYS = ('file_path', 'notebook_path', 'path')


def target_path(tool: str, tool_input: dict) -> str:
	return next((str(tool_input[k]) for k in TARGET_KEYS
	             if str(tool_input.get(k, '')).strip()), '')


def main() -> int:
	# context-chain is TWO files — this one and bash-context-gate.py, which closes the cat/grep
	# bypass. Both consult the law, or switching off leaves half the gate standing.
	if not feature_law.is_enabled('context-chain'):
		return 0
	raw, tool, tool_input, session_id, _ = parse_stdin()
	action = capability(tool, tool_input)
	if action not in ('read', 'write'):
		return 0
	if is_subagent(raw):
		return 0
	nearest = feature_law.setting('context-chain-scope', 'full') == 'nearest'
	inject_enabled = feature_law.setting('context-inject', 'on') != 'off'
	raw = target_path(tool, tool_input)
	if not raw:
		return 0
	target = Path(raw)
	if not target.is_absolute():
		return 0
	try:
		target = target.resolve()
	except OSError:
		return 0
	if not target.is_relative_to(WORKSPACE_ROOT):
		return 0
	if action == 'read' and (nearest or inject_enabled):
		if inject_enabled and target.name == 'CONTEXT.md' and target.is_file():
			claim_inject(session_id, target, batch_guard=False)
		return 0
	if target.name in EXEMPT_NAMES or target.parent.name == 'wos-lod':
		return 0
	if SKIP_PARTS.intersection(target.parts):
		return 0

	# The stub is a prerequisite of a READ and of nothing else: read/pre-read.py matches Read alone,
	# so demanding one before an Edit would invent a rule no gate enforces. And the law is asked
	# here rather than inside chain.py, so that module stays the definition and never the registry.
	gate_interface = action == 'read' and feature_law.is_enabled('interface-first-reads')
	seen = load_seen(session_id)
	if nearest or inject_enabled:
		chain = context_chain(target, nearest=nearest)
		if not nearest:
			chain = list(reversed(chain))
		needed = [ctx for ctx in chain
		          if normalise(str(ctx)) not in seen
		          or (inject_enabled and inject_pending_in_batch(session_id, ctx))]
	else:
		needed = prerequisites(target, seen, load_iface_seen(session_id), gate_interface)
	if not needed:
		return 0

	notes = {p: ('' if p.name in EXEMPT_NAMES else ' (interface)') for p in needed}
	emit_block_with_context('⛔ CONTEXT GATE — Read in 1 batch, then retry:', needed, session_id,
	                        nearest=nearest, inject_enabled=inject_enabled, notes=notes)
	return 2


sys.exit(main())
