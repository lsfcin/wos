# Transparent D3 CONTEXT.md injection: atomic claim, batch grace, and curated heads.
import hashlib
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from hook_input import mark_seen, normalise, store  # noqa: E402
from platform_law import WORKSPACE_ROOT  # noqa: E402

# Kept for the constants re-export in chain.py.
INJECT_MAX_BYTES = 6000
INJECT_MAX_ROWS = 15
DEFAULT_BATCH_GRACE = 1.5


def _inject_grace() -> float:
	raw = os.environ.get('WOS_CONTEXT_INJECT_GRACE', '').strip()
	try:
		return max(0.0, float(raw)) if raw else DEFAULT_BATCH_GRACE
	except ValueError:
		return DEFAULT_BATCH_GRACE


def _inject_entry(session_id: str, ctx: Path | str) -> Path:
	norm = normalise(str(ctx))
	stem = hashlib.sha1(norm.encode('utf-8')).hexdigest()[:16]
	return store(session_id, 'ctx_inject') / stem


def has_inject_claim(session_id: str, ctx: Path | str) -> bool:
	entry = _inject_entry(session_id, ctx)
	return entry.exists() or entry.with_suffix('.head').exists()


def claim_inject(session_id: str, ctx: Path | str, *, batch_guard: bool = True) -> bool:
	"""Atomically claim delivery once per session and context, honoring older ancestor claims."""
	norm, entry = normalise(str(ctx)), _inject_entry(session_id, ctx)
	if entry.with_suffix('.head').exists():
		return False
	ts = time.time() if batch_guard else 0.0
	try:
		entry.parent.mkdir(parents=True, exist_ok=True)
		fd = os.open(entry, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
		try:
			os.write(fd, f'{ts:.6f}\n{norm}\n'.encode('utf-8'))
		finally:
			os.close(fd)
		return True
	except OSError:
		return False


def clear_inject_grace(session_id: str, ctx: Path | str) -> None:
	"""Mark CONTEXT.md claimed with zero batch-grace after explicit Read or Antigravity drain."""
	norm, entry = normalise(str(ctx)), _inject_entry(session_id, ctx)
	pending = entry.with_suffix(f'.{os.getpid()}')
	try:
		entry.parent.mkdir(parents=True, exist_ok=True)
		pending.write_text(f'0.0\n{norm}\n', encoding='utf-8', newline='\n')
		os.replace(pending, entry)
	except OSError:
		pass


def inject_pending_in_batch(session_id: str, ctx: Path | str) -> bool:
	"""True when ctx was just injected moments ago in the same parallel batch."""
	grace = _inject_grace()
	if grace <= 0:
		return False
	entry = _inject_entry(session_id, ctx)
	if not entry.exists():
		entry = entry.with_suffix('.head')
	try:
		ts = float(entry.read_text(encoding='utf-8').splitlines()[0])
	except (OSError, IndexError, ValueError):
		return False
	return ts > 0 and 0 <= (time.time() - ts) < grace


def format_context_inject(ctx: Path, *, head_only: bool = False) -> str:
	"""Deliver the curated head, with a pointer to any generated routing block."""
	try:
		raw = ctx.read_text(encoding='utf-8', errors='replace')
	except OSError:
		return ''
	if not raw.strip():
		return ''
	rel_path = ctx.relative_to(WORKSPACE_ROOT).as_posix() if ctx.is_relative_to(WORKSPACE_ROOT) else str(ctx)
	head, marker, _ = raw.partition('<!-- routing:start -->')
	body = head.strip()
	if marker:
		rline = head.count('\n') + 1
		body = f'{body}\n\n_(routing omitted — Read `{rel_path}` from line {rline} if needed)_'.lstrip()
	label = 'ancestor head; loaded' if head_only else 'loaded; no need to Read again'
	return f'[WOS context — {rel_path} ({label})]\n{body}'


def emit_block_with_context(header: str, needed: list[Path], session_id: str,
                            *, nearest: bool = True, inject_enabled: bool = True,
                            notes: dict[Path, str] | None = None) -> None:
	"""Print a CONTEXT GATE block to stderr; when inject_enabled, deliver CONTEXT.md inline once."""
	if not inject_enabled:
		print(header, file=sys.stderr)
		for path in needed:
			print(f'   {path}{(notes or {}).get(path, "")}', file=sys.stderr)
		return
	bodies, any_batch_dup = [], False
	ctx_paths = [p for p in needed if p.name == 'CONTEXT.md']
	leaf = ctx_paths[-1] if ctx_paths else None
	for path in ctx_paths:
		anc = (not nearest) and path != leaf
		if inject_pending_in_batch(session_id, path):
			any_batch_dup = True
		elif (body := format_context_inject(path, head_only=anc)) and claim_inject(session_id, path):
			mark_seen(session_id, normalise(str(path)))
			bodies.append(body)
	prefix = header.split(' — ', 1)[0]
	if bodies:
		print(f'{prefix} — CONTEXT.md delivered below; review and retry:', file=sys.stderr)
	elif any_batch_dup:
		print(f'{prefix} — CONTEXT.md already delivered above; review before retrying:', file=sys.stderr)
	else:
		print(header, file=sys.stderr)
	for path in needed:
		print(f'   {path}{(notes or {}).get(path, "")}', file=sys.stderr)
	for body in bodies:
		print(f'---\n{body}', file=sys.stderr)
