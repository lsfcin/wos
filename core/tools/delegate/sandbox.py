# sandbox.py — the isolated copy a writing worker runs in: make it, list what the worker changed, run the checks there, and bring back only what passed.
#
# WHY A COPY AND NOT THE TREE. A worker never touches its checks nor writes outside write_paths
# (core/ROADMAP-workers.md); in a copy that holds by construction, and nothing reaches the workspace
# until the wrapper's checks are green (Lucas, 2026-11-26). No worktree: core/hooks/git/SPECS.md.
#
# WHY A FRESH GIT REPO IN IT. `git status` is then the one honest list of what the worker changed,
# deleted or created, and the same base serves the patch mode later (git diff).
from __future__ import annotations

import hashlib
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile

CHECK_TIMEOUT = 600
APPLIED = 'delegate-applied'  # git-dir file: '<sha256>\t<path>' per file a run brought back
TAIL = 1200  # chars of a failed check's output a retry gets; the rest is noise to a fresh session
_GIT = ['git', '-c', 'core.hooksPath=/dev/null', '-c', 'commit.gpgsign=false',
        '-c', 'user.name=delegate', '-c', 'user.email=delegate@localhost', '-c', 'core.quotePath=false']


def _git(copy: pathlib.Path, *args: str) -> str:
    return subprocess.run([*_GIT, '-C', str(copy), *args], check=True, capture_output=True, text=True, encoding="utf-8").stdout


def owner(root: pathlib.Path, write_paths: list) -> tuple[pathlib.Path, str]:
    """(the repo that holds every write_path, its prefix under `root`, '' or ending in /): a nested
    repo (code/isoroll-content) is copied alone, since `root`'s archive never holds it (2026-12-02)."""
    repos = set()
    for w in write_paths:
        p = root / w
        while not p.exists():
            p = p.parent
        top = subprocess.run(['git', '-C', str(p if p.is_dir() else p.parent), 'rev-parse', '--show-toplevel'],
                             check=True, capture_output=True, text=True, encoding='utf-8').stdout.strip()
        repos.add(pathlib.Path(top).resolve())
    if len(repos) != 1:
        raise ValueError(f'write_paths span {len(repos)} repos; one contract writes in one: {sorted(map(str, repos))}')
    repo = repos.pop()
    rel = repo.relative_to(root.resolve()).as_posix()
    return repo, '' if rel == '.' else rel + '/'


def make(root: pathlib.Path) -> pathlib.Path:
    """A copy of `root`'s tree as the orchestrator sees it — tracked files with their uncommitted
    edits, and new files not yet tracked (a worker once blocked on modules never committed,
    2026-11-26) — with the interpreter linked in so `core/run` works, committed as the base."""
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'hooks'))
    from platform_law import scratch_root  # noqa: PLC0415 — a tree on tmpfs is RAM (Errno 122)
    copy = pathlib.Path(tempfile.mkdtemp(prefix='delegate-', dir=scratch_root(tree=True)))
    tree = subprocess.run(['git', '-C', str(root), 'stash', 'create'], capture_output=True, text=True, encoding="utf-8").stdout.strip() or 'HEAD'
    archive = subprocess.run(['git', '-C', str(root), 'archive', tree], check=True, capture_output=True).stdout
    subprocess.run(['tar', '-x', '-C', str(copy)], input=archive, check=True)
    new = subprocess.run(['git', '-C', str(root), 'ls-files', '-z', '--others', '--exclude-standard'],
                         check=True, capture_output=True, text=True, encoding="utf-8").stdout.split('\0')
    for p in filter(None, new):
        if (root / p).is_file():
            (copy / p).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(root / p, copy / p)
    if (root / '.venv').exists():
        (copy / '.venv').symlink_to(root / '.venv')
    _git(copy, 'init', '-q')
    _git(copy, 'add', '-A')
    _git(copy, 'commit', '-q', '-m', 'base')
    return copy


def _sig(data: bytes | None) -> str:
    return hashlib.sha256(data).hexdigest() if data is not None else 'missing'


def _disk(root: pathlib.Path, p: str) -> str:
    f = root / p
    return _sig(f.read_bytes()) if f.is_file() else 'missing'


def _applied(root: pathlib.Path) -> pathlib.Path:
    """Where every bring() into `root` is written down: inside its git dir, so the tree never sees it."""
    return root / _git(root, 'rev-parse', '--git-path', APPLIED).strip()


def snapshot(root: pathlib.Path, *, file_state: bool = False) -> dict[str, str]:
    """Hash dirty and untracked paths, with HEAD under ''. A copy audit includes modes and symlink targets."""
    head = subprocess.run([*_GIT, '-C', str(root), 'rev-parse', '-q', '--verify', 'HEAD'], capture_output=True, text=True, encoding='utf-8')
    seen = {'': head.stdout.strip()}
    for p in changed(root):
        seen[p] = _disk(root, p)
        if file_state:
            path = root / p
            try:
                mode = path.lstat().st_mode
            except (FileNotFoundError, NotADirectoryError):
                continue
            target = path.readlink() if path.is_symlink() else ''
            seen[p] += f':{mode:o}:{target}'
    return seen


def escaped(root: pathlib.Path, before: dict[str, str]) -> list[str]:
    """Paths whose CONTENT changed in the real tree since `before`, minus what any delegate run brought back.
    By content, not by git status: a commit while the worker runs moves nothing; and two contracts on one repo
    run side by side, since the first one's bring() is in the applied list, not an escape of the second (2026-12-03)."""
    head = before.get('', '')
    applied = set(_applied(root).read_text(encoding='utf-8').splitlines()) if _applied(root).is_file() else set()
    out = []
    for p in sorted((before.keys() | snapshot(root).keys()) - {''}):
        # A critic snapshot also carries file metadata. The applied log and HEAD compare content.
        was = before[p].partition(':')[0] if p in before else _start(root, head, p)
        now = _disk(root, p)
        if was != now and f'{now}\t{p}' not in applied:
            out.append(p)
    return out


def _start(root: pathlib.Path, head: str, p: str) -> str:
    """The content hash of a path that was clean at the start: its blob in that HEAD, or missing."""
    if not head:
        return 'missing'
    r = subprocess.run([*_GIT, '-C', str(root), 'show', f'{head}:{p}'], capture_output=True)
    return _sig(r.stdout) if r.returncode == 0 else 'missing'


def changed(copy: pathlib.Path, *scope: str) -> list[str]:
    """Every path the worker modified, created or deleted, relative to the copy."""
    status = _git(copy, '--no-optional-locks', 'status', '--porcelain', '-z', '-uall', '--no-renames', *scope)
    return sorted({entry[3:] for entry in status.split('\0') if entry})


def diff(copy: pathlib.Path, paths: list[str] | None = None, limit: int = 12000) -> str:
    """A diff against the base. The manifest and truncation notice take priority over the size limit."""
    scope = ('--', *paths) if paths is not None else ()
    files = changed(copy, *scope) if paths != [] else []
    if not files:
        return ''
    manifest = f'Changed files ({len(files)}): {json.dumps(files, ensure_ascii=False)}\n'
    new = set(_git(copy, 'ls-files', '-z', '--others', '--exclude-standard', *scope).split('\0'))
    patches = {}
    for p in files:
        f = copy / p
        if p in new and (f.is_symlink() or f.is_file()):
            content = str(f.readlink()) if f.is_symlink() else f.read_text(encoding='utf-8', errors='replace')
            patches[p] = f'--- /dev/null\n+++ b/{p}\n' + ''.join(f'+{line}\n' for line in content.splitlines())
        else:
            patches[p] = _git(copy, '--no-optional-locks', '--literal-pathspecs', 'diff', '--no-renames',
                              '--no-color', '--no-ext-diff', '--no-textconv', 'HEAD', '--', p)
    if len(manifest) + sum(map(len, patches.values())) <= limit:
        return manifest + ''.join(patches.values())

    mark = '\n[… diff truncated. Incomplete or omitted patches: {}]\n'
    remaining = limit - len(manifest) - len(mark.format(json.dumps(files, ensure_ascii=False)))
    truncated = []
    # Fit small patches first so a large file cannot consume the budget for the rest.
    for index, p in enumerate(sorted(files, key=lambda p: len(patches[p]))):
        size = max(0, remaining) // (len(files) - index)
        if len(patches[p]) > size:
            truncated.append(p)
            head, newline, _ = patches[p][:size].rpartition('\n')
            patches[p] = head + newline
        remaining -= len(patches[p])
    return manifest + ''.join(patches.values()) + mark.format(json.dumps(sorted(truncated), ensure_ascii=False))


def check(copy: pathlib.Path, checks: list) -> list[tuple]:
    """(command, exit code, output tail) per check, run in the copy by the wrapper, never the worker."""
    results = []
    for cmd in checks:
        try:
            p = subprocess.run(cmd, shell=True, cwd=copy, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=CHECK_TIMEOUT)
            results.append((cmd, p.returncode, (p.stdout + p.stderr)[-TAIL:]))
        except subprocess.TimeoutExpired:
            results.append((cmd, 124, f'timed out after {CHECK_TIMEOUT} s'))
    return results


def bring(copy: pathlib.Path, root: pathlib.Path, paths: list) -> list[tuple]:
    """Copy each path back to `root` (or delete it there, when the worker deleted it): (path, sha256[:12] or 'deleted')."""
    done = []
    for p in paths:
        src, dst = copy / p, root / p
        if src.is_file():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            done.append((p, hashlib.sha256(src.read_bytes()).hexdigest()[:12]))
        else:
            dst.unlink(missing_ok=True)
            done.append((p, 'deleted'))
    with _applied(root).open('a', encoding='utf-8', newline='\n') as fh:
        fh.writelines(f'{_disk(root, p)}\t{p}\n' for p, _ in done)
    return done


def drop(copy: pathlib.Path) -> None:
    shutil.rmtree(copy, ignore_errors=True)
