# Transparent D3 CONTEXT.md injection: atomic claim, batch grace, and access-ranked routing trim.
import hashlib
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from file_law import FACADES  # noqa: E402
from hook_input import mark_seen, normalise, store  # noqa: E402
from platform_law import WORKSPACE_ROOT  # noqa: E402
import read_matrix  # noqa: E402

INJECT_MAX_BYTES = 6000
INJECT_MAX_ROWS = 15
RANK_WINDOW_DAYS = 90
DEFAULT_BATCH_GRACE = 1.5
CANONICAL_DOCS = {'SPECS.md', 'ROADMAP.md', 'ISSUES.md', 'REFS.md', 'README.md'}
_ROW_NAME = re.compile(r'^\|\s*\[?`([^`]+)`\]?')
_SEP_ROW = re.compile(r'^\|\s*:?-{2,}')
_SCORES_CACHE: dict[str, int] | None = None


def _inject_grace() -> float:
	raw = os.environ.get('WOS_CONTEXT_INJECT_GRACE', '').strip()
	try:
		return max(0.0, float(raw)) if raw else DEFAULT_BATCH_GRACE
	except ValueError:
		return DEFAULT_BATCH_GRACE


def _inject_entry(session_id: str, ctx: Path | str) -> Path:
	norm = normalise(str(ctx))
	return store(session_id, 'ctx_inject') / hashlib.sha1(norm.encode('utf-8')).hexdigest()[:16]


def claim_inject(session_id: str, ctx: Path | str, *, batch_guard: bool = True) -> bool:
	"""Kernel-atomic claim via O_CREAT|O_EXCL: True for exactly one caller per session+CONTEXT.md."""
	norm, entry = normalise(str(ctx)), _inject_entry(session_id, ctx)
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
	try:
		ts = float(_inject_entry(session_id, ctx).read_text(encoding='utf-8').splitlines()[0])
	except (OSError, IndexError, ValueError):
		return False
	return ts > 0 and 0 <= (time.time() - ts) < grace


def _access_scores() -> dict[str, int]:
	global _SCORES_CACHE
	if _SCORES_CACHE is None:
		try:
			_, rows = read_matrix.load()
			_SCORES_CACHE = dict(read_matrix.span(rows, RANK_WINDOW_DAYS))
		except Exception:
			_SCORES_CACHE = {}
	return _SCORES_CACHE


def _parse_routing_tables(block: str) -> list[tuple[list[str], list[tuple[str, str]]]]:
	"""Extract Markdown tables (header+sep, [(name, line)]) from a routing block."""
	tables: list[tuple[list[str], list[tuple[str, str]]]] = []
	lines = block.splitlines()
	i = 0
	while i + 1 < len(lines):
		if lines[i].startswith('|') and _SEP_ROW.match(lines[i + 1]):
			hdr = [lines[i], lines[i + 1]]
			i += 2
			rows: list[tuple[str, str]] = []
			while i < len(lines) and lines[i].startswith('|'):
				if m := _ROW_NAME.match(lines[i]):
					rows.append((m.group(1), lines[i]))
				i += 1
			if rows:
				tables.append((hdr, rows))
			continue
		i += 1
	return tables


def _row_rank(name: str, dir_rel: str, scores: dict[str, int], idx: int) -> tuple[int, int, int, int]:
	full = f'{dir_rel}/{name}' if dir_rel else name
	if name.endswith('/'):
		hits = sum(c for k, c in scores.items() if k.startswith(full))
	else:
		hits = scores.get(full, 0)
	base = Path(name.rstrip('/')).name
	canon = int(base in CANONICAL_DOCS or base.startswith(('SPECS-', 'ROADMAP-')))
	facade = int(base in FACADES)
	return (hits, canon, facade, -idx)


def _trim_routing(raw: str, idx: int, rel_path: str, ctx: Path, cap: int,
                  max_rows: int, scores: dict[str, int] | None) -> str:
	head = raw[:idx].strip()
	if len(head.encode('utf-8')) > cap:
		head = head[:cap].rstrip() + '\n...'
	rline = raw[:idx].count('\n') + 1
	tables = _parse_routing_tables(raw[idx:])
	total = sum(len(rows) for _, rows in tables)
	if not tables or total == 0:
		note = f'_(routing table omitted — >{cap} B; Read `{ctx}` from line {rline} if needed)_'
		return f'{head}\n\n{note}'

	dir_rel = str(Path(rel_path).parent).replace('\\', '/')
	if dir_rel == '.':
		dir_rel = ''
	sc = _access_scores() if scores is None else scores
	flat = [(ti, ri, name, line, _row_rank(name, dir_rel, sc, ri))
	        for ti, (_, rows) in enumerate(tables)
	        for ri, (name, line) in enumerate(rows)]
	flat.sort(key=lambda item: item[4], reverse=True)

	# Keep up to max_rows while staying within cap bytes (leaving headroom for headers + footer).
	chosen: list[tuple[int, int, str]] = []
	used = len(head.encode('utf-8')) + 240 + sum(len('\n'.join(h).encode('utf-8')) + 4 for h, _ in tables)
	for ti, ri, _, line, _ in flat[:max_rows]:
		lb = len(line.encode('utf-8')) + 1
		if used + lb > cap:
			continue
		used += lb
		chosen.append((ti, ri, line))
	if not chosen:
		note = f'_(routing table omitted — >{cap} B; Read `{ctx}` from line {rline} if needed)_'
		return f'{head}\n\n{note}'

	parts: list[str] = [head, '## Routing (top by access)']
	for ti, (hdr, _) in enumerate(tables):
		picked = [line for t, _, line in chosen if t == ti]
		if picked:
			parts.append('\n'.join(hdr + picked))
	omitted = total - len(chosen)
	parts.append(
		f'_(showing top {len(chosen)}/{total} routing rows by access; +{omitted} more in '
		f'`{rel_path}` from line {rline} — Read or grep if needed)_'
	)
	return '\n\n'.join(parts)


def format_context_inject(ctx: Path, cap: int = INJECT_MAX_BYTES,
                          max_rows: int = INJECT_MAX_ROWS,
                          scores: dict[str, int] | None = None) -> str:
	"""Format one CONTEXT.md for transparent delivery; rank & trim large tables by read_matrix."""
	try:
		raw = ctx.read_text(encoding='utf-8', errors='replace')
	except OSError:
		return ''
	text = raw.strip()
	if not text:
		return ''
	rel_path = ctx.relative_to(WORKSPACE_ROOT).as_posix() if ctx.is_relative_to(WORKSPACE_ROOT) else str(ctx)
	idx = raw.find('<!-- routing:start -->')
	row_count = sum(len(r) for _, r in _parse_routing_tables(raw[idx:])) if idx != -1 else 0
	if len(text.encode('utf-8')) > cap or (idx != -1 and row_count > max_rows):
		if idx != -1:
			text = _trim_routing(raw, idx, rel_path, ctx, cap, max_rows, scores)
		else:
			head = text[:cap].rstrip() + '\n...'
			text = f'{head}\n\n_(truncated at {cap} B; Read `{ctx}` with line ranges if needed)_'
	return f'[WOS context — {rel_path} (loaded; no need to Read again)]\n{text}'


def emit_block_with_context(header: str, needed: list[Path], session_id: str,
                            *, nearest: bool = True, inject_enabled: bool = True,
                            notes: dict[Path, str] | None = None) -> None:
	"""Print a CONTEXT GATE block to stderr; when inject_enabled, deliver CONTEXT.md inline once."""
	if not inject_enabled:
		print(header, file=sys.stderr)
		for path in needed:
			print(f'   {path}{(notes or {}).get(path, "")}', file=sys.stderr)
		return
	bodies: list[str] = []
	any_batch_dup = False
	for path in needed:
		if path.name != 'CONTEXT.md':
			continue
		if inject_pending_in_batch(session_id, path):
			any_batch_dup = True
		elif (body := format_context_inject(path)) and claim_inject(session_id, path):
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
