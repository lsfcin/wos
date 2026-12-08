# chain.py — the CONTEXT.md chain of a path, and the workspace paths named in a blob of text.
#
# One definition, three callers. It was two copies before (context-gate and bash-context-gate each
# carried a `context_chain`, and they had already drifted on whether to start at the target or its
# parent) — the same duplication the file-law module exists to prevent.
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from platform_law import WORKSPACE_ROOT  # noqa: E402

# Freely readable: the deadlock guard, plus the docs that ARE the context.
EXEMPT_NAMES = {'CONTEXT.md', 'AGENTS.md', 'CLAUDE.md'}
SKIP_PARTS = {'.git', 'node_modules', 'dist', '.codegraph', '__pycache__', '.vscode', '.hooks'}
TOKEN_RE = re.compile(r'''[^\s'"`;|&<>()=]+''')
_MIRROR_ROOTS: tuple[Path, ...] | None = None


def mirror_roots() -> tuple[Path, ...]:
	"""Skill/command mirror directories declared in core/harnesses.txt (single source of truth)."""
	global _MIRROR_ROOTS
	if _MIRROR_ROOTS is None:
		roots: list[Path] = []
		table = WORKSPACE_ROOT / 'core/harnesses.txt'
		try:
			for raw in table.read_text(encoding='utf-8').splitlines():
				line = raw.strip()
				if not line or line.startswith('#'):
					continue
				for col in line.split('\t')[1:]:
					if col and col != '-':
						p = (WORKSPACE_ROOT / col).resolve()
						if p not in roots:
							roots.append(p)
		except OSError:
			pass
		_MIRROR_ROOTS = tuple(roots)
	return _MIRROR_ROOTS


def is_mirror_path(target: Path) -> bool:
	"""True when `target` lives inside a generated harness mirror directory (e.g. .agents/skills)."""
	return any(target == root or target.is_relative_to(root) for root in mirror_roots())

# Which types carry an on-demand LOD interface, and which files ARE their own interface.
from code_lod import LOD_EXTS, write_code_lod  # noqa: E402
from file_law import FACADES  # noqa: E402


def context_chain(target: Path, *, nearest: bool = False) -> list[Path]:
	"""The chain below the root, or the first context at or below the root in nearest mode."""
	chain: list[Path] = []
	current = target if target.is_dir() else target.parent
	while current != WORKSPACE_ROOT and current != current.parent:
		ctx = current / 'CONTEXT.md'
		if ctx.is_file():
			if nearest:
				return [ctx]
			chain.append(ctx)
		current = current.parent
	if nearest and current == WORKSPACE_ROOT and (ctx := current / 'CONTEXT.md').is_file():
		return [ctx]
	return chain


def interface_state(target: Path) -> tuple[str, Path | None]:
	"""Whether `target` carries an on-demand LOD interface (`current`) or not (`none`)."""
	if target.name in FACADES or target.suffix.lower() not in LOD_EXTS:
		return 'none', None
	return 'current', target


def blocking_interface(target: Path) -> Path | None:
	"""The on-demand LOD interface path for `target`, materialized in `wos-lod/`, or None."""
	state, _ = interface_state(target)
	return write_code_lod(target) if state == 'current' else None


def prerequisites(target: Path, seen: set[str], iface_seen: set[str], gate_interface: bool,
                  gate_context: bool = True) -> list[Path]:
	"""Everything a read of `target` must be preceded by, as ONE list.

	WHY THIS IS ONE LIST AND NOT TWO MESSAGES. `context-gate.py` and `read/pre-read.py` are separate
	PreToolUse hooks on the same Read, both exit 2, and the harness reports only the FIRST — measured
	2026-09-01, both blocking on one payload, one message surfacing. So a gate that names only its own
	prerequisite hands the agent one slice per turn: reading a source file in a fresh subtree cost
	FIVE tool calls, two of them pure retries. Whichever gate wins the race now names the whole set,
	so one parallel batch clears both.

	The stub sits in the target's own directory, so it shares the chain — no second walk.
	`gate_interface` is the caller's answer to "does my tool gate on stubs at all": true for Read,
	false for Edit/Write/Grep, and false whenever `interface-first-reads` is switched off. Asking the
	law here instead would make this module the fourth place that reads the registry. `gate_context`
	is the symmetric answer for the chain itself: false when `context-chain` is off or `nearest`.
	"""
	needed = [c for c in context_chain(target) if str(c) not in seen] if gate_context else []
	if gate_interface and str(target) not in iface_seen:
		iface = blocking_interface(target)
		# CONTEXT.md first: they are EXEMPT_NAMES, so they are free to read, while the interface
		# itself stays readable in the same batch.
		if iface is not None and str(iface) not in iface_seen:
			needed.append(iface)
	return needed


def paths_in(text: str, cwd: str, files_only: bool = False) -> set[Path]:
	"""Every existing workspace path named in a blob of text — a command line, or an agent prompt.

	`files_only` keeps the Bash gate exactly as narrow as it was: a command merely *mentioning* a
	directory has never been gated, and widening that is a separate decision from sharing this code.
	An agent prompt is the opposite case — "work in core/flows/" is precisely the pointer a worker
	should be briefed on — so the collector leaves it off.
	"""
	found: set[Path] = set()
	for token in TOKEN_RE.findall(text):
		# Either separator: a command typed in PowerShell spells the same file with `\`, and a
		# prefilter that knows only `/` makes every such path invisible to the gate. The cheap
		# skip is "no separator at all", not "not a POSIX path".
		if '/' not in token and '\\' not in token:
			continue
		# Prose ends a path with punctuation — "...edit foo/bar.py." — and the trailing period made
		# every sentence-final path invisible. It cost a live check to catch, because the unit test
		# happened to put a space after the path. A path never legitimately ends in these.
		raw = token.strip('\'"`,:;!?()[]{}<>').rstrip('.')
		if raw.startswith('~') or raw.startswith('-'):
			continue
		candidate = Path(raw)
		path = candidate if candidate.is_absolute() else Path(cwd) / raw
		try:
			path = path.resolve()
		except OSError:
			continue
		if not (path.is_file() if files_only else path.exists()):
			continue
		# ASKED OF pathlib, NEVER SPELLED. This was `str(path).startswith(str(WORKSPACE) + '/')`
		# against a hardcoded root, and the `/` was the whole bug: on a clone where the separator
		# is `\` the prefix could never match, so this returned the empty set for every command and
		# BOTH context gates answered 0 to everything. A gate reading green while off, which is the
		# shape this workspace exists to forbid — and it survived because no test ran off /mnt.
		if not path.is_relative_to(WORKSPACE_ROOT):
			continue
		if path.name in EXEMPT_NAMES or SKIP_PARTS.intersection(path.parts):
			continue
		found.add(path)
	return found


def summary_of(ctx: Path) -> str:
	"""A CONTEXT.md's one-line self-description — its `> ` line, which is line 2 by convention.

	The head is what a session pays for; the `>` line is what a *worker* needs. Handing a subagent
	the full head would recreate the cost the exemption exists to avoid.
	"""
	try:
		for line in ctx.read_text(encoding='utf-8', errors='replace').splitlines()[:6]:
			if line.startswith('> '):
				return line[2:].strip()
	except OSError:
		pass
	return ''


from context_inject import (  # noqa: E402, F401
	DEFAULT_BATCH_GRACE, INJECT_MAX_BYTES, INJECT_MAX_ROWS,
	claim_inject, clear_inject_grace, emit_block_with_context,
	format_context_inject, has_inject_claim, inject_pending_in_batch,
)
