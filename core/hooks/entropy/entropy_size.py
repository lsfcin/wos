#!/usr/bin/env python3
# How big a file got. Zero-token, deterministic.
#
# Moved out of dashboard/entropy-dashboard.py 2026-08-20, when that file hit the 200-line block.
# The gate was right and the boundary was already written down: dashboard/CONTEXT.md says the checks
# stay next door and that directory owns nobody's rule — but these two were rules, living in the
# renderer. Every sibling here answers one question about the corpus and hands back findings; so do
# these, now from the same place.
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from entropy_corpus import is_generated_mirror  # noqa: E402
from file_law import authored_text, is_authored, is_authored_prose, load_limits  # noqa: E402
from platform_law import is_repo, rel  # noqa: E402
from schema_law import WORKSPACE_ROOT  # noqa: E402


def _rel(path) -> str:
    return rel(path, WORKSPACE_ROOT)


def _added_by(path: Path) -> str:
    """The commit that introduced a file — a --no-verify bypass leaves no other trace."""
    repo = next((p for p in path.parents if is_repo(p)), WORKSPACE_ROOT)
    out = subprocess.run(
        ['git', '-C', str(repo), 'log', '--diff-filter=A', '--format=%h %an',
         '-1', '--', rel(path, repo)],
        capture_output=True, text=True, encoding='utf-8').stdout.strip()
    return out or 'unknown'


def size_signals(files: list) -> list:
    """Authored files over the line cap, and over the document character cap.

    One number for both kinds since 2026-08-18. Prose used to carry its own DOC_SIGNAL_LINES=300,
    a second number answering the question BLOCK_LINES already answers, which is the drift
    file_law.py exists to prevent — and it reported a file it never held to anything.

    The second signal measured one LINE's width until 2026-09-14; it now weighs the whole document,
    so it fires once per file rather than once per line and applies to code as well as prose.
    limits.env § chars says why the unit moved.
    """
    limits = load_limits()
    block, chars = limits['BLOCK_LINES'], limits['BLOCK_CHARS']
    signals = []
    for path in files:
        if is_generated_mirror(path):
            continue
        prose = is_authored_prose(path, WORKSPACE_ROOT)
        if not prose and not is_authored(path, WORKSPACE_ROOT):
            continue
        try:
            text = authored_text(path.read_text(encoding='utf-8'))
        except (OSError, UnicodeDecodeError):
            continue
        lines = text.splitlines()
        if len(lines) > block:
            signals.append(f'{_rel(path)} — {len(lines)} lines, over the {block} cap; '
                           f'introduced by {_added_by(path)}')
        if len(text) > chars:
            signals.append(f'{_rel(path)} — {len(text)} characters, over the {chars} cap')
    return signals


def lod_outline_signals(files: list) -> list:
    """Advisory check: long Markdown files (`>=150L` or `>=6 KB`) with flat structure or empty leads."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'read'))
    import md_lod  # noqa: E402
    signals = []
    for path in files:
        if path.suffix != '.md' or path.name == 'CONTEXT.md' or is_generated_mirror(path):
            continue
        try:
            raw = path.read_text(encoding='utf-8')
        except (OSError, UnicodeDecodeError):
            continue
        lines = raw.splitlines()
        if not md_lod.needs_lod(len(lines), len(raw.encode('utf-8'))):
            continue
        heads = md_lod._headings(lines)
        if len(heads) <= 1:
            signals.append(f'{_rel(path)} — flat long Markdown ({len(lines)}L, {len(heads)} heading); add ## sections for LOD')
            continue
        missing = sum(
            1 for i, (_lvl, title, ln) in enumerate(heads)
            if not md_lod._lead_line(lines, ln, heads[i + 1][2] if i + 1 < len(heads) else len(lines), title)
        )
        if missing >= 2:
            signals.append(f'{_rel(path)} — {missing}/{len(heads)} headings lack a lead sentence for LOD outline')
    return signals
