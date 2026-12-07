# Streaming rich interface extractor for CSV and TSV files (never loads large files into memory).
import csv
import re
from pathlib import Path

_URL_RE = re.compile(r'^https?://', re.I)
_DATE_RE = re.compile(r'^\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2})?')
_INT_RE = re.compile(r'^-?\d+$')
_FLOAT_RE = re.compile(r'^-?\d+\.\d+$')
_MAX_COLS = 10


def _count_lines(target: Path) -> int:
	total = 0
	last_byte = b''
	with open(target, 'rb') as fh:
		while chunk := fh.read(65_536):
			total += chunk.count(b'\n')
			last_byte = chunk[-1:]
	return total + (1 if last_byte and last_byte != b'\n' else 0)


def _twin_desc(target: Path) -> str:
	twin = target.with_suffix(target.suffix + 'if')
	if not twin.is_file():
		return ''
	try:
		for line in twin.read_text(encoding='utf-8', errors='replace').splitlines():
			if line.startswith('description:'):
				val = line.split(':', 1)[1].strip()
				return '' if not val or val.startswith('TODO') else val
	except OSError:
		pass
	return ''


def _infer_type(values: list[str]) -> str:
	non_empty = [v.strip() for v in values if v and v.strip()]
	if not non_empty:
		return 'empty'
	if all(_INT_RE.match(v) for v in non_empty):
		return 'int'
	if all(_INT_RE.match(v) or _FLOAT_RE.match(v) for v in non_empty):
		return 'float'
	if all(_DATE_RE.match(v) for v in non_empty):
		return 'date'
	if all(_URL_RE.match(v) for v in non_empty):
		return 'url'
	return 'str'


def _is_headerless(row: list[str]) -> bool:
	return any(_URL_RE.match(c.strip()) or _DATE_RE.match(c.strip())
	           or _INT_RE.match(c.strip()) or _FLOAT_RE.match(c.strip()) for c in row if c)


def _fmt_row(cols: list[str], row: list[str]) -> str:
	cells = [f'{cols[i]}: {row[i][:34]}' for i in range(min(len(cols), len(row), _MAX_COLS))]
	extra = f' (+{len(cols) - _MAX_COLS})' if len(cols) > _MAX_COLS else ''
	return '  ' + '  |  '.join(cells) + extra


def _tail_rows(target: Path, sep: str) -> list[list[str]]:
	size = target.stat().st_size
	with open(target, 'rb') as fh:
		if size > 8192:
			fh.seek(size - 8192)
			raw = fh.read().decode('utf-8', errors='replace')
			lines = raw.splitlines()[1:]
		else:
			lines = fh.read().decode('utf-8', errors='replace').splitlines()
	data = [ln for ln in lines if ln.strip() and not ln.startswith('#')]
	return list(csv.reader(data[-2:], delimiter=sep)) if data else []


def extract_tabular(target: Path, text: str | None = None) -> tuple[str, int] | None:
	sep = '\t' if target.suffix.lower() == '.tsv' else ','
	if text is not None:
		all_lines = text.splitlines()
		total_lines = len(all_lines)
		head_lines = all_lines[:20]
		tail_raw = [ln for ln in all_lines if ln.strip() and not ln.startswith('#')][-2:]
		tail = list(csv.reader(tail_raw, delimiter=sep)) if tail_raw else []
	else:
		try:
			total_lines = _count_lines(target)
			with open(target, 'rb') as fh:
				head_lines = fh.read(16_384).decode('utf-8', errors='replace').splitlines()[:20]
			tail = _tail_rows(target, sep)
		except OSError:
			return None
	comments = [ln for ln in head_lines[:5] if ln.startswith('#')]
	data_lines = [ln for ln in head_lines[len(comments):] if ln.strip()]
	rows = list(csv.reader(data_lines[:5], delimiter=sep))
	if not rows:
		return None
	headerless = _is_headerless(rows[0])
	cols = [f'col_{i + 1}' for i in range(len(rows[0]))] if headerless else rows[0]
	sample = rows if headerless else rows[1:]
	data_count = max(0, total_lines - len(comments) - (0 if headerless else 1))
	types = [_infer_type([r[i] for r in sample if i < len(r)]) for i in range(len(cols))]
	col_spec = ', '.join(f'{c} ({t})' for c, t in list(zip(cols, types))[:12])
	if len(cols) > 12:
		col_spec += f' (+{len(cols) - 12})'
	out = [f'# {target.name} — {data_count} rows × {len(cols)} cols ({total_lines}L)']
	if desc := (_twin_desc(target) or (comments[0].lstrip('# ').strip() if comments else '')):
		out.append(f'# description: {desc}')
	if headerless:
		out.append('# header: none (first row is data)')
	out.append(f'# columns: {col_spec}')
	if sample:
		out.append('# head:')
		out.extend(_fmt_row(cols, r) for r in sample[:3])
	if data_count > 3 and tail:
		out.append('# tail:')
		out.extend(_fmt_row(cols, r) for r in tail[-2:])
	return '\n'.join(out) + '\n', total_lines
