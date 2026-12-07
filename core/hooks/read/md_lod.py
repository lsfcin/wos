# Deterministic Level-of-Detail (L0/L1) outline generator for long Markdown files.
import hashlib
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from platform_law import scratch_root  # noqa: E402

MIN_LINES = 150
MIN_BYTES = 6000
HARD_CAP_BYTES = 51_200
MAX_OUTLINE = 60
FLAT_SPAN = 80

HEADING_RE = re.compile(r'^(#{1,3})\s+(.+?)\s*#*\s*$')
FENCE_RE = re.compile(r'^\s*(`{3,}|~{3,})')
PAGE_RE = re.compile(r'<!--\s*page\s+(\d+)\s*-->', re.I)
ITEM_RE = re.compile(r'^\s*(?:[-*]\s+)?\*\*([^\n*]{3,70})')
LINK_RE = re.compile(r'\[([^\]]+)\]\([^)]+\)')


def needs_lod(lines: int, size: int) -> bool:
	return lines >= MIN_LINES or size >= MIN_BYTES


def _clean_snippet(raw: str, limit: int = 85) -> str:
	text = LINK_RE.sub(r'\1', raw.strip())
	text = re.sub(r'[*`>#]+', '', text).strip(' :—-')
	text = re.sub(r'\s+', ' ', text)
	return text[:limit - 1] + '…' if len(text) > limit else text


def _lead_line(lines: list[str], start: int, end: int, title: str) -> str:
	title_low = title.lower()
	for idx in range(start, min(end, start + 12)):
		ln = lines[idx].strip()
		if not ln or ln.startswith(('<!--', '|', '---', '```', '~~~', '#')):
			continue
		snip = _clean_snippet(ln)
		if len(snip) >= 12 and snip.lower() not in title_low:
			return snip
	return ''


def _subdivide_flat(lines: list[str], start: int, end: int, max_bands: int = 12) -> list[str]:
	pages = [(i + 1, int(m.group(1))) for i in range(start - 1, end)
	         if (m := PAGE_RE.search(lines[i]))]
	if len(pages) >= 4:
		step = max(1, (len(pages) + max_bands - 1) // max_bands)
		out = []
		for i in range(0, len(pages), step):
			chunk = pages[i:i + step]
			la = chunk[0][0]
			lb = pages[i + step][0] - 1 if i + step < len(pages) else end
			snip = _lead_line(lines, la, lb, '')
			out.append(f'  L{la}-{lb}  pages {chunk[0][1]}–{chunk[-1][1]}' + (f' · {snip}' if snip else ''))
		return out

	items = [(i + 1, _clean_snippet(m.group(1), 36)) for i in range(start - 1, end)
	         if (m := ITEM_RE.match(lines[i]))]
	if len(items) >= 6:
		step = max(4, (len(items) + max_bands - 1) // max_bands)
		out = []
		for i in range(0, len(items), step):
			chunk = items[i:i + step]
			la = chunk[0][0]
			lb = items[i + step][0] - 1 if i + step < len(items) else end
			labels = ', '.join(lbl for _, lbl in chunk[:3])
			more = f' (+{len(chunk) - 3})' if len(chunk) > 3 else ''
			out.append(f'  L{la}-{lb}  items: {labels}{more}')
		return out

	span = max(FLAT_SPAN, (end - start + 1 + max_bands - 1) // max_bands)
	out = []
	for la in range(start, end + 1, span):
		lb = min(end, la + span - 1)
		snip = _lead_line(lines, la - 1, lb, '')
		out.append(f'  L{la}-{lb}' + (f'  {snip}' if snip else ''))
	return out


def _headings(lines: list[str]) -> list[tuple[int, str, int]]:
	found, fence = [], ''
	for idx, raw in enumerate(lines, 1):
		if m := FENCE_RE.match(raw):
			tok = m.group(1)[0]
			if not fence:
				fence = tok
			elif fence == tok:
				fence = ''
			continue
		if fence:
			continue
		if m := HEADING_RE.match(raw):
			found.append((len(m.group(1)), m.group(2).strip(), idx))
	return found


def _frontmatter(lines: list[str]) -> list[str]:
	if not lines or lines[0].strip() != '---':
		return []
	meta: list[str] = []
	for ln in lines[1:30]:
		s = ln.strip()
		if s in ('---', '...'):
			break
		for key in ('title:', 'description:', 'name:', 'tags:'):
			if s.startswith(key) and (val := s.split(':', 1)[1].strip().strip('"\'')):
				meta.append(f'{key} {val[:100]}')
	return [f'# meta: {" | ".join(meta)}'] if meta else []


def build_lod(target: Path, text: str | None = None) -> str:
	raw = text if text is not None else target.read_text(encoding='utf-8', errors='replace')
	lines = raw.splitlines()
	total = len(lines)
	size = len(raw.encode('utf-8')) if text is not None else target.stat().st_size
	max_line = max((len(ln) for ln in lines), default=0)

	heads = _headings(lines)
	if len(heads) > MAX_OUTLINE:
		for depth in (2, 1):
			filtered = [h for h in heads if h[0] <= depth]
			if filtered and len(filtered) <= MAX_OUTLINE:
				heads = filtered
				break
	omitted = max(0, len(heads) - MAX_OUTLINE)
	heads = heads[:MAX_OUTLINE]

	body: list[str] = _frontmatter(lines)
	if len(heads) < 2:
		body.extend(_subdivide_flat(lines, 1, total))
	else:
		if heads[0][2] > 30:
			pre_end = heads[0][2] - 1
			body.append(f'L1-{pre_end} ({pre_end}L)  (preamble)')
			if pre_end > FLAT_SPAN:
				body.extend(_subdivide_flat(lines, 1, pre_end, 4 if len(heads) > 20 else 12))
		show_lead = len(heads) <= 40
		for i, (lvl, title, start) in enumerate(heads):
			end = heads[i + 1][2] - 1 if i + 1 < len(heads) else total
			has_child = i + 1 < len(heads) and heads[i + 1][0] > lvl
			lead = f' — {snip}' if show_lead and (snip := _lead_line(lines, start, end, title)) else ''
			indent = '  ' * (lvl - 1)
			body.append(f'L{start}-{end} ({end - start + 1}L)  {indent}{"#" * lvl} {title}{lead}')
			if not has_child and (end - start + 1) > FLAT_SPAN:
				body.extend(_subdivide_flat(lines, start + 1, end, 4 if len(heads) > 20 else 12))
		if omitted:
			body.append(f'... ({omitted} more headings truncated; use grep for specifics)')

	hint = (f'Next: pass offset/limit (or StartLine/EndLine) on {target} for a slice, or repeat Read on {target} for full file.'
	        if size <= HARD_CAP_BYTES else
	        f'Next (>50 KB): pass offset/limit (or StartLine/EndLine) on {target} for a slice, or search {target} with grep.')
	footer = ['', f'# LOD: summary of {target} ({total}L, {size / 1024:.1f} KB) — levels: summary | full']
	if max_line > 4096:
		footer.append(f'Note: max line is {max_line} chars; prefer grep or narrow line ranges.')
	footer.append(hint)
	return '\n'.join(body + footer) + '\n'


def write_lod_file(target: Path, text: str | None = None) -> Path:
	st = target.stat()
	key = f'{target}:{st.st_mtime_ns}:{st.st_size}'
	digest = hashlib.sha1(key.encode('utf-8')).hexdigest()[:12]
	cache_dir = scratch_root() / 'wos-lod'
	cache_dir.mkdir(parents=True, exist_ok=True)
	out = cache_dir / f'{digest}-{target.name}'
	if not out.is_file():
		out.write_text(build_lod(target, text), encoding='utf-8', newline='\n')
	return out
