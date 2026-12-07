# Deterministic pure-Python rich interface extractors for JS/TS, Dart, and LaTeX.
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'stubgen'))
from tex_interface_parser import parse_tex  # noqa: E402

MAX_DOC_SYMBOLS = 35
_JS_IMP_RE = re.compile(r'''(?:import\s+.*?from\s+|require\s*\(\s*)['"]([^'"]+)['"]''')
_JS_TOP_RE = re.compile(r'^(?:export\s+(?:default\s+)?)?(?:declare\s+)?(?:abstract\s+)?'
                        r'(?:async\s+)?(?:function\*?|class|interface|type|enum|const|let|var)\s+')
_JS_METH_RE = re.compile(r'^(?:public|private|protected|static|async|readonly|get|set|\s)*([A-Za-z_$][\w$]*)\s*(?:<[^>]*>)?\s*\(')
_DART_TOP_RE = re.compile(r'^(?:abstract\s+|final\s+|sealed\s+|base\s+|interface\s+|mixin\s+)*'
                          r'(?:class|mixin|enum|extension|typedef)\s+[A-Za-z_]\w*')
_DART_FN_RE = re.compile(r'^(?:[A-Za-z_][\w<>,?.\s]*\s+)?([A-Za-z_]\w*)\s*(?:<[^>]*>)?\s*\(')
_DART_SKIP = ('import ', 'export ', 'part ', 'library ', 'if ', 'for ', 'while ', 'switch ', 'return ', 'throw ')
_CTRL_WORDS = ('if', 'for', 'while', 'switch', 'catch', 'return')


def _brace_delta(line: str) -> int:
	depth, quote, esc = 0, '', False
	for i, ch in enumerate(line):
		if esc:
			esc = False
		elif quote:
			esc, quote = (ch == '\\'), ('' if ch == quote else quote)
		elif ch == '/' and i + 1 < len(line) and line[i + 1] == '/':
			break
		elif ch in ("'", '"', '`'):
			quote = ch
		elif ch in '{}':
			depth += 1 if ch == '{' else -1
	return depth


def _header_comment(lines: list[str], prefix: str) -> str:
	for raw in lines[:6]:
		s = raw.strip()
		if not s or s.startswith('#!'):
			continue
		if s.startswith(prefix) or (prefix == '//' and s.startswith('/*')):
			return s.lstrip('/%*! ').rstrip('*/ ').strip()[:120]
		break
	return ''


def _preceding_doc(lines: list[str], idx: int) -> str:
	i = idx - 1
	while i >= 0 and lines[i].strip().startswith('@'):
		i -= 1
	if i < 0:
		return ''
	s, out = lines[i].strip(), []
	if s.startswith('//'):
		while i >= 0 and lines[i].strip().startswith('//'):
			txt = lines[i].strip().lstrip('/ ').strip()
			if txt and not txt.startswith(('───', '===')):
				out.append(txt)
			i -= 1
	elif s.endswith('*/'):
		while i >= 0:
			txt = lines[i].strip().lstrip('/* ').rstrip('*/ ').strip()
			if txt and not txt.startswith('@'):
				out.append(txt)
			if '/*' in lines[i]:
				break
			i -= 1
	return out[-1][:95] if out else ''


def _collect_sig(lines: list[str], start: int, stops: tuple[str, ...], limit: int = 12) -> tuple[str, int, str]:
	buf, pdepth, end, hit = [], 0, start, ''
	for i in range(start, min(len(lines), start + limit)):
		line, code, quote, esc, j = lines[i].strip(), [], '', False, 0
		while j < len(line):
			ch = line[j]
			if esc:
				code.append(ch); esc = False
			elif quote:
				code.append(ch); esc = (ch == '\\')
				if not esc and ch == quote:
					quote = ''
			elif ch == '/' and j + 1 < len(line) and line[j + 1] == '/':
				break
			elif ch in ("'", '"', '`'):
				quote = ch; code.append(ch)
			elif ch == '(':
				pdepth += 1; code.append(ch)
			elif ch == ')':
				pdepth = max(0, pdepth - 1); code.append(ch)
			elif pdepth == 0 and '=>' in stops and line[j:j + 2] == '=>':
				hit = '=>'; break
			elif pdepth == 0 and ch in stops:
				hit = ch; break
			else:
				code.append(ch)
			j += 1
		buf.append(''.join(code).strip())
		end = i
		if hit:
			break
	return re.sub(r'\s+', ' ', ' '.join(p for p in buf if p)).strip(), end, hit


def _block_end(lines: list[str], start: int) -> int:
	depth, started = 0, False
	for i in range(start, len(lines)):
		d = _brace_delta(lines[i])
		started = started or d > 0 or ('{' in lines[i] and depth == 0)
		depth += d
		if started and depth <= 0:
			return i
	return start


def _render(hdr: str, imps: list[str], entries: list[tuple[str, str]]) -> str | None:
	if not entries:
		return None
	seen = list(dict.fromkeys(imps))
	out = [f'// {hdr}'] if hdr else []
	if seen:
		out.append(f'// imports: {(", ".join(seen[:8]) + (f" (+{len(seen) - 8})" if len(seen) > 8 else ""))[:130]}')
	show_doc = len(entries) <= MAX_DOC_SYMBOLS
	out.extend(f'{sig} — {doc}' if (show_doc and doc) else sig for sig, doc in entries)
	return '\n'.join(out) + '\n'


def extract_js_ts(target: Path, text: str) -> str | None:
	lines, entries, depth, in_class, i = text.splitlines(), [], 0, False, 0
	while i < len(lines):
		raw, s = lines[i], lines[i].strip()
		if depth == 0 and _JS_TOP_RE.match(s):
			doc = _preceding_doc(lines, i)
			if re.match(r'^(?:export\s+)?(?:declare\s+)?(?:interface|type|enum)\s+', s):
				end = _block_end(lines, i) if _brace_delta(s) > 0 else i
				flat = re.sub(r'\s+', ' ', ' '.join(ln.strip() for ln in lines[i:end + 1])).strip()
				entries.append((f'{flat[:140]}  // L{i + 1}-{end + 1}', doc)); i = end + 1; continue
			if re.match(r'^(?:export\s+(?:default\s+)?)?(?:abstract\s+)?class\s+', s):
				end = _block_end(lines, i)
				entries.append((f'{s.split("{")[0].strip()}:  // L{i + 1}-{end + 1}', doc))
				in_class, depth, i = True, depth + _brace_delta(raw), i + 1; continue
			if 'function' in s or '=>' in s:
				sig, sig_end, hit = _collect_sig(lines, i, ('{', '=>', ';'))
				end = _block_end(lines, sig_end) if (hit == '{' or _brace_delta(lines[sig_end]) > 0) else sig_end
				entries.append((f'{sig[:130]}{" => ..." if hit == "=>" else " { ... }"}  // L{i + 1}-{end + 1}', doc))
				i = end + 1; continue
			if _brace_delta(s) > 0:
				end = _block_end(lines, i)
				keys = [m.group(1) for ln in lines[i + 1:end] if (m := re.match(r'^\s*([A-Za-z_$][\w$]*)\s*:', ln))]
				kstr = ', '.join(keys[:6]) + (f', +{len(keys) - 6}' if len(keys) > 6 else '')
				entries.append((f'{s.split("=")[0].strip()} = {{ {kstr} }}  // L{i + 1}-{end + 1}', doc)); i = end + 1; continue
			entries.append((f'{s[:105]}  // L{i + 1}', doc))
		elif in_class and depth == 1 and s and not s.startswith(('//', '/*', '*', '}')):
			if (m := _JS_METH_RE.match(s)) and m.group(1) not in _CTRL_WORDS:
				sig, sig_end, hit = _collect_sig(lines, i, ('{', ';'))
				end = _block_end(lines, sig_end) if hit == '{' else sig_end
				entries.append((f'  {sig[:120]}  // L{i + 1}-{end + 1}', '')); i = end + 1; continue
		depth += _brace_delta(raw)
		if depth <= 0:
			depth, in_class = 0, False
		i += 1
	return _render(_header_comment(lines, '//'), _JS_IMP_RE.findall(text), entries)


def extract_dart(target: Path, text: str) -> str | None:
	lines, entries, depth, in_cls, i = text.splitlines(), [], 0, False, 0
	while i < len(lines):
		raw, s = lines[i], lines[i].strip()
		if depth == 0 and s and not s.startswith(_DART_SKIP) and not s.startswith(('//', '/*', '@', '}')):
			doc = _preceding_doc(lines, i)
			if _DART_TOP_RE.match(s):
				sig, sig_end, hit = _collect_sig(lines, i, ('{', ';'))
				end = _block_end(lines, sig_end) if hit == '{' else sig_end
				entries.append((f'{sig}  // L{i + 1}-{end + 1}', doc))
				if hit == '{':
					in_cls, depth = True, depth + sum(_brace_delta(ln) for ln in lines[i:sig_end + 1])
					i = sig_end + 1; continue
				i = end + 1; continue
			if _DART_FN_RE.match(s) and '(' in s:
				sig, sig_end, hit = _collect_sig(lines, i, ('{', '=>', ';'))
				end = _block_end(lines, sig_end) if hit == '{' else sig_end
				entries.append((f'{sig[:130]}  // L{i + 1}-{end + 1}', doc)); i = end + 1; continue
		elif in_cls and depth == 1 and s and not s.startswith(('//', '/*', '@', '}')):
			doc, ov = _preceding_doc(lines, i), ('@override ' if i > 0 and lines[i - 1].strip() == '@override' else '')
			if '(' in s and not s.startswith(('if ', 'for ', 'while ', 'return ', 'final ', 'static const ', 'late final ')):
				sig, sig_end, hit = _collect_sig(lines, i, ('{', '=>', ';'))
				end = _block_end(lines, sig_end) if hit == '{' else (
					next((k for k in range(sig_end, min(len(lines), sig_end + 12)) if ';' in lines[k]), sig_end) if hit == '=>' else sig_end)
				entries.append((f'  {ov}{sig[:125]}  // L{i + 1}-{end + 1}', doc)); i = end + 1; continue
			if s.startswith(('final ', 'static const ', 'late final ', 'const ')):
				entries.append((f'  {s.rstrip(";")[:95]}  // L{i + 1}', ''))
		depth += _brace_delta(raw)
		if depth <= 0:
			depth, in_cls = 0, False
		i += 1
	return _render(_header_comment(lines, '//'), re.findall(r'''^import\s+['"]([^'"]+)['"]''', text, re.M), entries)


def extract_tex(target: Path, text: str) -> str | None:
	d, lines = parse_tex(target, text), text.splitlines()
	out = ([f'% {hdr}'] if (hdr := _header_comment(lines, '%')) else []) + ([f'% title: {d["title"]}'] if d.get('title') else [])
	out.append(f'% stats: {d["loc"]}L, ~{d["words"]} words')
	if d.get('abstract'):
		out.append(f'% abstract: {d["abstract"]}')
	for s in d['struct_points']:
		lead = d['openings'].get((s['level'], s['title']), '')
		out.append(f'L{s["line"]}-{s["end_line"]} ({s["end_line"] - s["line"] + 1}L)  {"  " * (s["level"] - 1)}{"#" * s["level"]} {s["title"]}' + (f' — {lead}' if lead else ''))
	if not d['struct_points'] and not d['content_items'] and lines:
		for start in range(0, len(lines), 40):
			end = min(len(lines), start + 40)
			lead = next((ln.strip()[:80] for ln in lines[start:end] if ln.strip() and not ln.strip().startswith('%')), '')
			out.append(f'L{start + 1}-{end}' + (f'  {lead}' if lead else ''))
	for c in d['content_items'][:20]:
		cd, lbl = c['data'], c['data'].get('label') or 'unlabelled'
		out.append(f'eq [L{c["line"]}] {lbl}: {re.sub(r"\\s+", " ", cd["content"])[:85]}' if c['kind'] == 'equation'
		           else f'{c["kind"]} [L{c["line"]}] {lbl}' + (f' — {cd["caption"][:75]}' if cd.get('caption') else ''))
	if d.get('macros'):
		out.append(f'% macros: {", ".join(d["macros"][:12])}')
	if d['inputs']:
		out.append('% inputs: ' + ', '.join(f'{x["path"]} (L{x["line"]})' for x in d['inputs'][:10]))
	if d['citations']:
		cites = sorted(d['citations'])
		out.append('% cites: ' + ', '.join(cites[:12]) + (f' (+{len(cites) - 12})' if len(cites) > 12 else ''))
	out.extend(f'% TODO [L{t["line"]}]: {t["text"][:80]}' for t in d['todos'][:8])
	return '\n'.join(out) + '\n' if out else None
