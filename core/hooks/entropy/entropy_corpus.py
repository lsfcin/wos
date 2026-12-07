#!/usr/bin/env python3
# Which files the Level 0 checks look at, and which of them are allowed to name what the
# checks forbid. Split from entropy_list.py 2026-07-30 at the 150-line warn: enumerating
# the corpus is a different job from asserting things about it.
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from file_law import is_vendored  # noqa: E402
from platform_law import is_repo, posix  # noqa: E402

# What a markdown link looks like, defined once. Two checks ask different questions of the same
# syntax — core/tools/test/workspace/test_pointer_integrity.py asks whether a target EXISTS and
# blocks, entropy_naming.untracked_routing_targets asks whether git CARRIES it and reports — and a
# second copy of the pattern is where those two would start disagreeing about what a link is.
LINK_RE = re.compile(r'!?\[[^\]]*\]\(([^)\s]+)\)')

SCANNED = {'.md', '.py', '.ts', '.tsx', '.js', '.jsx', '.sh', '.dart',
           '.yaml', '.yml', '.json', '.css', '.scss', '.tex', ''}

# Never walked: build output, caches, and the two directories that inflated every earlier
# measurement of this workspace (.venv 7.6 GB, .Trash-1000 6.6 GB).
SKIP_DIRS = {'.venv', 'node_modules', '.mypy_cache', '.pytest_cache', '.Trash-1000',
             '$RECYCLE.BIN', 'System Volume Information', 'outputs', 'tmp', 'models',
             'Downloads'}

def staged_added_files() -> list:
    """Only files this commit ADDS — the ceiling every Level 0 gate shares.

    Renames count as adds of the new name: a file arriving under a new name is arriving,
    and the gates that read this all ask about the name and the content it lands with.
    Lives here rather than in a checker because three gates need it and the third copy is
    where the definitions start to disagree.
    """
    out = subprocess.run(['git', 'diff', '--cached', '--name-only', '--diff-filter=AR'],
                         capture_output=True, text=True, encoding='utf-8').stdout
    return [Path(line) for line in out.splitlines()]


def tracked_files(root: Path, nested: bool = False) -> list:
    """Text files git tracks, relative to root. git is the inventory; find is not.

    `nested` also walks the 24 repos living inside the workspace. The dashboard wants
    them — entropy does not stop at a repo boundary. Tests do NOT: an assertion in this
    repo about another repo's content fails for reasons this repo cannot fix, and each
    nested repo runs its own verify.
    """
    files = []
    for repo in [root] + (sorted(nested_repos(root)) if nested else []):
        out = subprocess.run(['git', '-C', str(repo), 'ls-files'],
                             capture_output=True, text=True, encoding='utf-8').stdout
        files += [repo / line for line in out.splitlines()
                  if Path(line).suffix.lower() in SCANNED]
    return files


def tracked_paths(root: Path, nested: bool = False) -> set:
    """EVERY path git tracks, with no extension filter — the inventory, not the corpus.

    `tracked_files` above answers "what may a check read", and drops anything outside SCANNED on
    the way. Asking it "does git carry this?" gets the wrong answer for every tracked `.pyi`,
    `.texif`, `.png` or `.tex`: 204 of them read as untracked the first time
    entropy_naming.untracked_routing_targets was pointed at it. Two questions, two functions.
    """
    paths = set()
    for repo in [root] + (sorted(nested_repos(root)) if nested else []):
        out = subprocess.run(['git', '-C', str(repo), 'ls-files'],
                             capture_output=True, text=True, encoding='utf-8').stdout
        paths |= {(repo / line).resolve() for line in out.splitlines()}
    return paths


def owning_repo(path: Path, root: Path) -> Path:
    """The repo a file really belongs to. A nested repo's file is tracked THERE, and charging it
    to this one reports 27 papers and modules as untracked on every run.

    `path` itself counts, not only its parents: a repo belongs to itself. Asking about the
    DIRECTORY `code/aiwbot` — which is what a routing row for a nested project is — walked
    straight past its own `.git`, called root the owner, and root's .gitignore names every
    nested repo wholesale, so `code/CONTEXT.md` lost all 15 project rows at once.
    """
    return next((d.resolve() for d in [path, *path.parents] if is_repo(d)),
                root.resolve())


def ignored_here(paths: list, root: Path) -> set:
    """Of these, the ones git is TOLD to ignore in their owning repo — never carried by a clone.

    `tracked_paths` answers what a clone has today; this answers what it will never get, and the
    routing generator needs the second question rather than the first. Each path is checked against
    its own `owning_repo`, EXCEPT a nested repo's root directory itself (root's .gitignore names
    nested repos wholesale, so checking `code/aiwbot` against root would strip every project row
    out of `code/CONTEXT.md`). Paths outside any git repo are never reported ignored.
    """
    by_repo: dict[Path, list[Path]] = {}
    root_res = root.resolve()
    for p in paths:
        owner = owning_repo(p, root)
        if not is_repo(owner):
            continue
        if owner != root_res and p.resolve() == owner:
            continue  # nested repo root listed in parent's table, never ignored by outer .gitignore
        by_repo.setdefault(owner, []).append(p)
    ignored: set[Path] = set()
    for repo, group in by_repo.items():
        # posix(p.resolve()), not str(p): --stdin is UNQUOTED and relative paths fail against -C repo.
        out = subprocess.run(['git', '-C', str(repo), 'check-ignore', '--stdin'],
                             input='\n'.join(posix(p.resolve()) for p in group),
                             capture_output=True, text=True, encoding='utf-8').stdout
        ignored |= {Path(line).resolve() for line in out.splitlines() if line}
    return ignored


def nested_repos(root: Path, depth: int = 3) -> list:
    """Repos inside the workspace. Bounded walk — an unbounded one costs 14 GB of .venv
    and trash, which is how earlier counts of this workspace came out wrong twice."""
    found = []
    def walk(directory: Path, level: int):
        if level > depth:
            return
        for child in directory.iterdir():
            if not child.is_dir() or child.name.startswith('.') or child.name in SKIP_DIRS:
                continue
            if is_repo(child):
                found.append(child)
            else:
                walk(child, level + 1)
    walk(root, 0)
    return found


def declared_projects(root: Path) -> set:
    """Project paths as .gitignore declares them — the one parse rule, in one place.

    A project line names a directory with no glob and no trailing slash: the slash separates it
    from an ignored working directory (`outputs/`), the glob from a subtree rule (`academy/*`).
    Tracked, so it reads the same on every clone whether or not a project is checked out, which is
    why PROJECTS.md takes its row set from here and never from the disk. A nested repo NOT in this
    set is a target — somewhere the workspace publishes to, keeping no list of its own.
    """
    lines = (root / '.gitignore').read_text(encoding='utf-8').splitlines()
    return {line.strip() for line in lines
            if '/' in line and not line.startswith(('#', '!', '.', '$'))
            and '*' not in line and not line.rstrip().endswith('/')}


# Generated mirrors: sync-skills rewrites these from core/skills on every run, so a prose
# finding inside one is unfixable in place and is already reported against the source it was
# copied from. Fixing the mirror is fixing the generator. A new harness's mirror must join this
# list the day it is registered, or it is counted as authored prose nobody can fix. Only the
# skills subtree is a mirror: a harness's own config and CONTEXT.md are authored.
MIRRORS = ('.claude/', '.opencode/', '.github/', '.zcode/skills/')
_ROOT = Path(__file__).resolve().parents[3]


def is_generated_mirror(path: Path) -> bool:
    # Matched against the BOUNDARY's spelling, never str(). These markers carry `/`, so on a clone
    # where a path stringifies with `\` not one of them matched and every mirror was judged as
    # authored prose — findings against files nobody can edit, in the report that exists to list
    # only what someone can act on.
    # RELATIVE TO THE ROOT this code serves, never absolute: a worktree lives under .claude/worktrees/,
    # so every file in one matched `.claude/` and the checks run there were blind (2026-10-24).
    # absolute(), not resolve(): a mirror may be a symlink, and its target is authored prose.
    where = Path(path).absolute()
    seen = where.relative_to(_ROOT) if where.is_relative_to(_ROOT) else where
    return any(part in posix(seen) for part in MIRRORS)


# The law, the check that enforces it, that check's tests, and the report that quotes the findings
# all have to be able to NAME a retired token. Nothing else may. `core/SCHEMA.md` holds § Retired
# tokens itself; `ISSUES.md` carries the generated report, and a file-level list cannot see block
# boundaries, so the hand-written issues above the block are covered too — the honest loosening,
# because an issue is often ABOUT a name that should no longer exist.
ENFORCEMENT = ('core/SCHEMA.md', 'ISSUES.md')

# The list check's own tests, found by name instead of by path: spelling the path out is what
# broke this exemption the moment core/tools/test was split (2026-07-31).
_CHECKER_TESTS = ('core/tools/test/**/test_entropy_list.py*',
                  'core/tools/test/**/test_entropy_retired.py*')

# The checker and its stub are SIBLINGS of this file, so they are derived rather than spelled out —
# a hard-coded path stopped exempting them the day the hooks moved into `core/`.
_CHECKER = ('entropy_list.py', 'entropy_list.pyi')

# Every nested repo's list carries the same generated block the root's does, so the exemption
# follows the report into all of them. Not a courtesy: that block's own notes name a retired token
# and spell `[[name]]` literally, so an unexempt list is flagged by the text the tool wrote into
# it. Derived from nested_repos rather than a `code/*` glob, which is how it survived the scatter.
_LOCAL_LIST = 'ISSUES.md'


def enforcement_paths(root: Path) -> set:
    # A VENDORED FILE IS EXEMPT FOR THE OPPOSITE REASON to everything above it: those may name a
    # retired token because they are the law about it, this one because the words are not ours to
    # rename. core/hooks/vendored.txt already promises exemption from every authoring rule and
    # this check never read it, so a draft another harness wrote sat in the report as a finding
    # nobody could clear — the fix would have edited the artifact being compared (2026-09-18).
    here = Path(__file__).resolve().parent
    return ({(root / name).resolve() for name in ENFORCEMENT}
            | {here / name for name in _CHECKER}
            | {p.resolve() for pattern in _CHECKER_TESTS for p in root.glob(pattern)}
            | {(repo / _LOCAL_LIST).resolve() for repo in nested_repos(root)}
            | {p.resolve() for p in tracked_files(root) if is_vendored(p, root)})
