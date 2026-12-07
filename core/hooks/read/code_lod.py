# Unified deterministic Level-of-Detail (Rich Interface) cache and telemetry for code and tabular files.
import ast
import datetime
import hashlib
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lod_extractors import extract_dart, extract_js_ts, extract_tex  # noqa: E402
from lod_tabular import extract_tabular  # noqa: E402
from platform_law import rel, scratch_root, session_state  # noqa: E402

LOD_EXTS = {'.py', '.js', '.ts', '.tsx', '.jsx', '.dart', '.tex', '.csv', '.tsv'}
HARD_CAP_EXTS = {'.csv', '.tsv'}
HARD_CAP_BYTES = 51_200
MAX_DOC_SYMBOLS = 35
COMMENT_PREFIX = {
	'.py': '#', '.ts': '//', '.tsx': '//', '.js': '//', '.jsx': '//',
	'.dart': '//', '.tex': '%', '.csv': '#', '.tsv': '#',
}
LOD_FOOTER_RE = re.compile(r'^(?:#|//|%)\s*LOD:\s*(\w+)\s+of\s+(.+?)\s+\(\d+L,\s*[\d.]+ KB\)')


def lod_dir() -> Path:
	cache = scratch_root() / 'wos-lod'
	cache.mkdir(parents=True, exist_ok=True)
	return cache


def _first_doc(node: ast.AST, lines: list[str], lineno: int = 0) -> str:
	doc = ast.get_docstring(node)  # type: ignore[arg-type]
	if doc:
		for ln in doc.splitlines():
			if s := ln.strip():
				return s[:95] + ('...' if len(s) > 95 else '')
	if lineno > 1:
		i = lineno - 2
		while i >= 0 and lines[i].strip().startswith('@'):
			i -= 1
		block: list[str] = []
		while i >= 0 and lines[i].strip().startswith('#'):
			txt = lines[i].strip().lstrip('# ').strip()
			if txt and not txt.startswith(('───', '===')):
				block.append(txt)
			i -= 1
		if block:
			return block[-1][:95] + ('...' if len(block[-1]) > 95 else '')
	return ''


def _fn_sig(node: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
	prefix = 'async def' if isinstance(node, ast.AsyncFunctionDef) else 'def'
	ret = f' -> {ast.unparse(node.returns)}' if node.returns else ''
	decs = ' '.join(f'@{ast.unparse(d)}' for d in node.decorator_list[:2])
	return f'{decs + " " if decs else ""}{prefix} {node.name}({ast.unparse(node.args)}){ret}'


def _assign_line(node: ast.Assign | ast.AnnAssign) -> str:
	if isinstance(node, ast.AnnAssign):
		lhs = f'{ast.unparse(node.target)}: {ast.unparse(node.annotation)}'
		if node.value is None:
			return f'{lhs}  # L{node.lineno}'
		val = ast.unparse(node.value)
	else:
		lhs, val = ', '.join(ast.unparse(t) for t in node.targets), ast.unparse(node.value)
	return f'{lhs} = {val[:77] + "..." if len(val) > 80 else val}  # L{node.lineno}'


def _py_header(lines: list[str], tree: ast.Module) -> str:
	for ln in lines[:5]:
		s = ln.strip()
		if s and not s.startswith('#!'):
			return s[:120] if s.startswith('#') else ''
	return f'# {doc}' if (doc := _first_doc(tree, lines)) else ''


def _py_imports(tree: ast.Module) -> str:
	names: list[str] = []
	for node in tree.body:
		if isinstance(node, ast.Import):
			names.extend(a.name for a in node.names)
		elif isinstance(node, ast.ImportFrom) and node.module:
			names.append(node.module)
	seen = list(dict.fromkeys(names))
	return f'# imports: {(", ".join(seen[:8]) + (f" (+{len(seen) - 8})" if len(seen) > 8 else ""))[:130]}' if seen else ''


def build_py_rich(target: Path, text: str | None = None) -> str | None:
	try:
		raw = text if text is not None else target.read_text(encoding='utf-8', errors='replace')
		tree = ast.parse(raw)
	except (OSError, SyntaxError):
		return None
	lines = raw.splitlines()
	show_doc = sum(isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) for n in tree.body) <= MAX_DOC_SYMBOLS
	out = [x for x in (_py_header(lines, tree), _py_imports(tree)) if x]
	has_symbol = False
	for node in tree.body:
		if isinstance(node, (ast.Assign, ast.AnnAssign)):
			has_symbol = True; out.append(_assign_line(node))
		elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
			has_symbol = True
			doc = f' — {d}' if show_doc and (d := _first_doc(node, lines, node.lineno)) else ''
			out.append(f'{_fn_sig(node)}: ...  # L{node.lineno}-{node.end_lineno or node.lineno}{doc}')
		elif isinstance(node, ast.ClassDef):
			has_symbol = True
			bases = [ast.unparse(b) for b in node.bases] + [
				f'{k.arg}={ast.unparse(k.value)}' if k.arg else f'**{ast.unparse(k.value)}' for k in node.keywords]
			decs = ' '.join(f'@{ast.unparse(d)}' for d in node.decorator_list[:2])
			hdr = f'{decs + " " if decs else ""}class {node.name}({", ".join(bases)})' if bases else f'{decs + " " if decs else ""}class {node.name}'
			doc = f' — {d}' if show_doc and (d := _first_doc(node, lines, node.lineno)) else ''
			out.append(f'{hdr}:  # L{node.lineno}-{node.end_lineno or node.lineno}{doc}')
			for c in node.body:
				if isinstance(c, (ast.Assign, ast.AnnAssign)):
					out.append(f'    {_assign_line(c)}')
				elif isinstance(c, (ast.FunctionDef, ast.AsyncFunctionDef)):
					mdoc = f' — {d}' if show_doc and (d := _first_doc(c, lines, c.lineno)) else ''
					out.append(f'    {_fn_sig(c)}: ...  # L{c.lineno}-{c.end_lineno or c.lineno}{mdoc}')
	return '\n'.join(out) + '\n' if has_symbol else None


def write_code_lod(target: Path, text: str | None = None) -> Path | None:
	ext = target.suffix.lower()
	if ext not in LOD_EXTS:
		return None
	try:
		st = target.stat()
		twin = target.with_suffix(target.suffix + 'if') if ext in HARD_CAP_EXTS else None
		extra = twin.stat().st_mtime_ns if twin and twin.is_file() else 0
	except OSError:
		return None
	digest = hashlib.sha1(f'{target}:{st.st_mtime_ns}:{st.st_size}:{extra}'.encode('utf-8')).hexdigest()[:12]
	iface_path = lod_dir() / f'{digest}-{target.name}'
	if text is None and iface_path.is_file():
		return iface_path

	if ext in HARD_CAP_EXTS:
		res = extract_tabular(target, text)
		if res is None:
			return None
		body, lines = res
	else:
		try:
			raw = text if text is not None else target.read_text(encoding='utf-8', errors='replace')
		except OSError:
			return None
		lines = len(raw.splitlines())
		body = (build_py_rich(target, raw) if ext == '.py' else
		        extract_js_ts(target, raw) if ext in ('.js', '.ts', '.tsx', '.jsx') else
		        extract_dart(target, raw) if ext == '.dart' else
		        extract_tex(target, raw) if ext == '.tex' else None)
	if not body:
		return None
	prefix, size_kb = COMMENT_PREFIX[ext], f'{st.st_size / 1024:.1f}'
	hint = (f'{prefix} Next (>50 KB): pass offset/limit (or StartLine/EndLine) on {target} for a slice, or search {target} with grep.'
	        if (ext in HARD_CAP_EXTS and st.st_size > HARD_CAP_BYTES) else
	        f'{prefix} Next: pass offset/limit (or StartLine/EndLine) on {target} for a slice, or repeat Read on {target} for full file.')
	footer = f'\n{prefix} LOD: interface of {target} ({lines}L, {size_kb} KB) — levels: interface | full\n{hint}\n'
	iface_path.write_text(body.rstrip() + '\n' + footer, encoding='utf-8', newline='\n')
	return iface_path


def source_from_lod(lod_path: Path) -> tuple[str, Path] | None:
	try:
		lines = lod_path.read_text(encoding='utf-8', errors='replace').splitlines()[-4:]
	except OSError:
		return None
	for line in lines:
		if m := LOD_FOOTER_RE.match(line):
			return m.group(1), Path(m.group(2))
	return None


def record_lod_event(session_id: str, kind: str, level: str, target: Path | str,
                     orig_bytes: int, served_bytes: int) -> None:
	if not session_id:
		return
	log = Path(os.environ.get('WOS_LOD_LOG') or session_state('lod-events.tsv'))
	try:
		log.parent.mkdir(parents=True, exist_ok=True)
		row = f'{datetime.date.today().isoformat()}\t{session_id}\t{kind}\t{level}\t{rel(str(target))}\t{orig_bytes}\t{served_bytes}\n'
		with open(log, 'a', encoding='utf-8', newline='\n') as fh:
			fh.write(row)
	except OSError:
		pass
