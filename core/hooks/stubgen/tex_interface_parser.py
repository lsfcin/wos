#!/usr/bin/env python3
# tex_interface_parser.py: LaTeX source parser for tex-interface-gen.py.
# Extracts structure, equations, floats, citations, labels, and inputs.

from __future__ import annotations

import re
from pathlib import Path

# ─── Environment sets ─────────────────────────────────────────────────────────

EQ_ENVS = {
    'equation', 'equation*', 'align', 'align*', 'alignat', 'alignat*',
    'cases', 'multline', 'multline*', 'gather', 'gather*', 'eqnarray', 'eqnarray*',
    'subequations', 'flalign', 'flalign*',
}
FLOAT_ENVS = {'figure', 'figure*', 'table', 'table*', 'wrapfigure', 'wraptable'}
LISTING_ENVS = {'lstlisting', 'minted', 'verbatim', 'code', 'Verbatim'}

# ─── Helpers ──────────────────────────────────────────────────────────────────


def line_of(text: str, pos: int) -> int:
    return text[:pos].count('\n') + 1


def extract_braced(text: str, open_pos: int) -> str:
    depth, buf = 0, []
    for c in text[open_pos:]:
        if c == '{':
            depth += 1
        elif c == '}':
            depth -= 1
            if depth == 0:
                break
        if depth > 0:
            buf.append(c)
    return ''.join(buf)


def extract_caption(body: str) -> str | None:
    m = re.search(r'\\caption\{', body)
    if not m:
        return None
    open_brace = body.find('{', m.start() + len('\\caption') - 1)
    return extract_braced(body, open_brace).strip() if open_brace != -1 else None


def first_prose_snippet(text: str, after_pos: int, until_pos: int, n: int = 10) -> str | None:
    for line in text[after_pos:until_pos].splitlines():
        s = line.strip()
        if s and not s.startswith('%') and not s.startswith('\\') and len(s) > 10:
            words = s.split()[:n]
            return ' '.join(words) + ('...' if len(s.split()) > n else '')
    return None


def find_paper_root(path: Path) -> Path | None:
    p = path if path.is_dir() else path.parent
    while True:
        if (p / 'main.tex').exists() or (p / '.latexmkrc').exists():
            return p
        parent = p.parent
        if parent == p:
            return None
        p = parent


def word_count(text: str) -> int:
    count = 0
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith('%') or s.startswith('\\begin') or s.startswith('\\end'):
            continue
        count += len(s.split())
    return count


# ─── Parser ───────────────────────────────────────────────────────────────────


def parse_tex(path: Path, text: str | None = None) -> dict:
    text = text if text is not None else path.read_text(encoding='utf-8', errors='ignore')
    loc = len(text.splitlines())
    result: dict = {
        'loc': loc, 'words': word_count(text),
        'title': None, 'abstract': None, 'macros': [],
        'struct_points': [], 'openings': {}, 'content_items': [],
        'citations': set(), 'todos': [], 'inputs': [],
        'defined_labels': [], 'used_refs': [],
    }
    if tm := re.search(r'\\title\*?\s*\{', text):
        ob = text.find('{', tm.start())
        if ob != -1:
            result['title'] = re.sub(r'\s+', ' ', extract_braced(text, ob)).strip().lstrip('{').strip()[:120]
    if ab := re.search(r'\\begin\{abstract\}(.*?)\\end\{abstract\}', text, re.DOTALL):
        result['abstract'] = first_prose_snippet(ab.group(1), 0, len(ab.group(1)), 18)

    lvl_map = {'chapter': 1, 'section': 1, 'subsection': 2, 'subsubsection': 3, 'paragraph': 4}
    sec_re = re.compile(
        r'\\(chapter|(?:sub){0,2}section|paragraph)\*?\{([^}]+)\}'
        r'|\\begin\{frame\}(?:\[[^\]]*\])?\{([^}]+)\}'
    )
    sec_positions: list[tuple[int, int, str]] = []
    for m in sec_re.finditer(text):
        level = lvl_map[m.group(1)] if m.group(1) else 2
        title = (m.group(2) or m.group(3)).strip()
        lnum = line_of(text, m.start())
        result['struct_points'].append({'line': lnum, 'end_line': loc, 'level': level, 'title': title})
        sec_positions.append((m.start(), level, title))

    for i, (pos, level, title) in enumerate(sec_positions):
        if i + 1 < len(sec_positions):
            result['struct_points'][i]['end_line'] = max(
                result['struct_points'][i]['line'], result['struct_points'][i + 1]['line'] - 1)
        next_pos = sec_positions[i + 1][0] if i + 1 < len(sec_positions) else len(text)
        brace_end = text.find('}', pos)
        after = brace_end + 1 if brace_end != -1 else pos + 30
        snippet = first_prose_snippet(text, after, next_pos)
        if snippet:
            result['openings'][(level, title)] = snippet

    todo_re = re.compile(r'%\s*TODO[:\s]+(.+)', re.IGNORECASE)
    for i, line in enumerate(text.splitlines(), 1):
        m = todo_re.search(line)
        if m:
            result['todos'].append({'line': i, 'text': m.group(1).strip()})

    for m in re.finditer(r'\\(?:re)?newcommand\*?\{(\\[A-Za-z@]+)\}', text):
        if (mc := m.group(1)) not in result['macros']:
            result['macros'].append(mc)

    for m in re.finditer(r'\\cite\w*\{([^}]+)\}', text):
        for key in m.group(1).split(','):
            if k := key.strip():
                result['citations'].add(k)

    for m in re.finditer(r'\\(?:ref|eqref|pageref|autoref|cref)\{([^}]+)\}', text):
        result['used_refs'].append({'ref': m.group(1).strip(), 'line': line_of(text, m.start())})

    for m in re.finditer(r'\\(?:input|include)\{([^}]+)\}', text):
        result['inputs'].append({'path': m.group(1).strip(), 'line': line_of(text, m.start())})

    env_re = re.compile(r'\\begin\{(\w+\*?)\}(.*?)\\end\{\1\}', re.DOTALL)
    for m in env_re.finditer(text):
        env, body = m.group(1), m.group(2)
        env_line = line_of(text, m.start())
        label_m = re.search(r'\\label\{([^}]+)\}', body)
        label = label_m.group(1).strip() if label_m else None
        caption = extract_caption(body)
        if env in EQ_ENVS:
            content = re.sub(r'\\label\{[^}]+\}', '', body).strip()
            result['content_items'].append({'line': env_line, 'kind': 'equation',
                                            'data': {'env': env, 'label': label, 'content': content}})
            if label:
                result['defined_labels'].append({'label': label, 'type': 'equation', 'line': env_line})
        elif env in FLOAT_ENVS:
            float_type = 'figure' if 'figure' in env else 'table'
            result['content_items'].append({'line': env_line, 'kind': float_type,
                                            'data': {'label': label, 'caption': caption}})
            if label:
                result['defined_labels'].append({'label': label, 'type': float_type, 'line': env_line})
        elif env in LISTING_ENVS:
            opts_m = re.search(r'\\begin\{' + re.escape(env) + r'\}\[([^\]]*)\]', m.group(0))
            lang = cap = lbl = None
            if opts_m:
                opts = opts_m.group(1)
                if lm := re.search(r'language\s*=\s*(\w+)', opts): lang = lm.group(1)
                if cm := re.search(r'caption\s*=\s*\{([^}]*)\}', opts): cap = cm.group(1)
                if lbm := re.search(r'label\s*=\s*\{([^}]*)\}', opts): lbl = lbm.group(1)
            body_lines = body.strip().splitlines()
            final_label = lbl or label
            result['content_items'].append({'line': env_line, 'kind': 'listing', 'data': {
                'label': final_label, 'caption': cap or caption,
                'lang': lang, 'loc': len(body_lines), 'preview': body_lines[:5],
            }})
            if final_label:
                result['defined_labels'].append({'label': final_label, 'type': 'listing', 'line': env_line})

    already = {e['label'] for e in result['defined_labels']}
    for m in re.finditer(r'\\label\{([^}]+)\}', text):
        if (lbl := m.group(1).strip()) not in already:
            lbl_line = line_of(text, m.start())
            nearby = text[max(0, m.start() - 80):m.start()]
            ltype = 'section' if ('\\section' in nearby or '\\subsection' in nearby) else 'other'
            result['defined_labels'].append({'label': lbl, 'type': ltype, 'line': lbl_line})
            already.add(lbl)

    return result
