from __future__ import annotations

import json, os, pathlib, shutil, statistics, sys, tempfile, time
from typing import NamedTuple

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import secret_law  # noqa: E402
import worker_guard  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
CATALOG, MODELS = (ROOT / 'core' / f'{name}.txt' for name in ('workers', 'models'))
LOG = ROOT / 'core' / 'state' / 'workers.tsv'
TIMEOUT = 900  # the ceiling, and the deadline of a worker with too few ok calls to measure
FLOOR_S, MIN_OK = 120, 5
COOLDOWNS_H = (6, 24, 72)  # the 1st, 2nd, 3rd+ quota miss in a row keeps a worker out this long; an ok call clears the run
HOME = pathlib.Path.home()
PLACES = {
    'codex': ('CODEX', ('/usr/lib/chatgpt/resources/codex',)),
    'agy': ('AGY', (str(HOME / '.local/bin/agy'),)),
    'opencode': ('OPENCODE', (str(HOME / '.opencode/bin/opencode'),)),
    'ollama': ('OLLAMA', ('/usr/local/bin/ollama',)),
    'claude': ('CLAUDE', (str(HOME / '.local/bin/claude'),)),
}
MARKS = {
    'quota': ('usage limit', 'resource_exhausted', 'quota reached', 'quota exceeded', 'rate limit'),
    'no-login': ('not logged in', 'please log in', 'unauthorized', 'login required'),
}
ANSWER_FLOOR = 400  # chars; every vendor's quota or login notice seen so far is under 200

class Result(NamedTuple):
    worker: str
    model: str
    status: str
    text: str
    seconds: float
    tokens: int = 0
    cached_tokens: int = 0

def table(path: pathlib.Path) -> list[dict]:
    rows, head = [], None
    for line in path.read_text(encoding='utf-8').splitlines():
        if line.startswith('# ') and '\t' in line:
            head = line[2:].split('\t')
        elif line.strip() and not line.startswith('#') and head:
            rows.append(dict(zip(head, line.split('\t'))))
    return rows
def catalog() -> list[dict]:
    facts = {m['model']: m for m in table(MODELS)}
    return [{**facts.get(r['model'], {}), **r} for r in table(CATALOG)]
def calls() -> list[list[str]]:
    lines = LOG.read_text(encoding='utf-8').splitlines() if LOG.is_file() else []
    return [f for f in (line.split('\t') for line in lines) if len(f) >= 6]
def cooling(worker: str, now: str = '') -> str:
    last, run = '', 0
    for f in calls():
        if f[1] == worker and f[4] in ('quota', 'ok'):
            last, run = (f[0], run + 1) if f[4] == 'quota' else ('', 0)
    stamp = lambda s: time.mktime(time.strptime(s, '%Y-%m-%dT%H:%M'))  # noqa: E731
    hours = COOLDOWNS_H[min(run, len(COOLDOWNS_H)) - 1] if run else 0
    return last if last and stamp(now or time.strftime('%Y-%m-%dT%H:%M')) - stamp(last) < hours * 3600 else ''
def deadline(worker: str, role: str = '-') -> int:
    """min(ceiling, max(floor, 3 × p90)) of ok calls in this role (a draft outlasts a verdict); the ceiling under MIN_OK."""
    oks = [float(f[5]) for f in calls() if f[1] == worker and f[3] == role and f[4] == 'ok']
    return TIMEOUT if len(oks) < MIN_OK else int(min(TIMEOUT, max(FLOOR_S, 3 * statistics.quantiles(oks, n=10)[-1])))
def chain(now: str = '') -> list[dict]:
    return sorted((r for r in catalog() if r['chain'] != '-' and r['depleted'] == '-' and not cooling(r['worker'], now)),
                  key=lambda r: int(r['chain']))

def find(harness: str) -> str | None:
    env, places = PLACES[harness]
    return next((p for p in (os.environ.get(env), shutil.which(harness), *places) if p and os.access(p, os.X_OK)), None)
def run(cmd: list[str], cwd: str | None = None, timeout: int = TIMEOUT) -> tuple[int, str]:
    code, out, err = worker_guard.spawn(cmd, cwd=cwd, timeout=timeout)
    return code, out + err

def classify(code: int, text: str) -> str:
    # agy can exit 0 on quota; only short replies or failures are checked for its notices.
    if code == 0 and len(text.strip()) > ANSWER_FLOOR:
        return 'ok'
    if code == 124:
        return 'timeout'
    low = text.lower()
    notice = next((s for s, marks in MARKS.items() if any(m in low for m in marks)), '')
    return notice or {worker_guard.BUSY: 'busy', 127: 'missing'}.get(code, 'ok' if not code and low.strip() else 'unknown')

def _codex(exe, model, prompt, cwd, timeout, write=False):
    # A permission profile lets both filesystem modes use the network.
    filesystem_profile = ':workspace' if write else ':read-only'
    with tempfile.TemporaryDirectory() as tmp:
        out = pathlib.Path(tmp) / 'answer.md'
        config = ['-c', 'default_permissions="wos-delegate"',
                  '-c', f'permissions.wos-delegate.extends="{filesystem_profile}"',
                  '-c', 'permissions.wos-delegate.network.enabled=true']
        if not write:
            # Playwright needs writable temp space for Chromium's profile and artifacts.
            scratch = out.parent / 'scratch'
            scratch.mkdir()
            path = json.dumps(str(scratch), ensure_ascii=False)
            config.extend(['-c', f'permissions.wos-delegate.filesystem={{{path}="write"}}',
                           '-c', f'shell_environment_policy.set.TMPDIR={path}'])
        code, log = run([exe, 'exec', *config, '-m', model, '-C', cwd,
                         '--ephemeral', '-o', str(out), prompt], timeout=timeout)
        answer = out.read_text(encoding='utf-8') if out.exists() else ''
    return (0, answer) if code == 0 and answer.strip() else (code or 1, log)

def _tokens(event: dict) -> tuple[int, int]:
    def count(*values):
        return next((int(n) for n in values if type(n) in (int, float) and 0 <= n < float('inf')), 0)
    part = event.get('part')
    payload = {**event, **part} if isinstance(part, dict) else event.copy()
    for key in ('usage', 'tokens'):
        if isinstance(fields := payload.get(key), dict):
            payload.update(fields)
    cache = cache if isinstance(cache := payload.get('cache'), dict) else {}
    read = count(payload.get('cached_tokens'), payload.get('cache_read'), cache.get('read'))
    write = count(payload.get('cache_write'), cache.get('write'))
    io = count(payload.get('input'), payload.get('input_tokens')) + count(payload.get('output'), payload.get('output_tokens'))
    total = count(payload.get('tokens'), payload.get('total_tokens'), payload.get('total'))
    return (io + read + write if io or not total else total), read
def _opencode(exe, model, prompt, cwd, timeout, write=False):
    perms = json.dumps({'external_directory': 'deny', **({} if write else {'edit': 'deny'})})
    code, raw = run(['env', f'OPENCODE_PERMISSION={perms}', exe, 'run', '--pure', '--format', 'json',
                     *['--auto'][:write], *(['--dir', cwd] if cwd else []), '-m', model, prompt], cwd=cwd, timeout=timeout)
    parts, tokens, cached = [], 0, 0
    for line in raw.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if isinstance(event, dict):
            used, hit = _tokens(event)
            tokens, cached = tokens + used, cached + hit
            if event.get('type') == 'text':
                parts.append(event.get('part', {}).get('text', ''))
            elif event.get('type') == 'error':
                return code or 1, line, tokens, cached
    return (code, ''.join(parts), tokens, cached) if parts else (code or 1, raw, tokens, cached)

# write=True only in delegate's isolated copy (delegate/sandbox.py). claude: clean context, no project hooks, no parent session id.
ADAPTERS = {'codex': _codex, 'opencode': _opencode,
            'agy': lambda exe, model, prompt, cwd, timeout, write=False: run(
                [exe, '--disable-slash-commands', *['--mode', 'accept-edits'][:2 * write], '--model', model, '-p', prompt], cwd=cwd, timeout=timeout),
            'claude': lambda exe, model, prompt, cwd, timeout, write=False: run(
                ['env', '-u', 'CLAUDE_CODE_SESSION_ID', '-u', 'CLAUDECODE', exe, '-p', '--model', model, '--permission-mode',
                 ('default', 'acceptEdits')[write], '--setting-sources', 'user', '--no-session-persistence', prompt], cwd=cwd, timeout=timeout),
            'ollama': lambda exe, model, prompt, cwd, timeout, write=False: run([exe, 'run', model, prompt], cwd=cwd, timeout=timeout)}

def call(worker: str, prompt: str, role: str = '-', cwd: str | None = None, judge=None, write: bool = False) -> Result:  # judge(text) -> check
    row = next(r for r in catalog() if r['worker'] == worker)
    model, harness = row['id'], row['harness']
    if harness != 'ollama' and (found := secret_law.scan_text(prompt, pathlib.Path('prompt'))):
        result = Result(worker, model, 'secret-blocked', f'blocked outbound secret: {found[0]}', 0.0)
        record(result, role)
        return result
    start, usage = time.monotonic(), []
    if harness not in ADAPTERS:
        code, text = 127, f'{harness} is a host harness, not callable from here'
    elif exe := find(harness):
        code, text, *usage = ADAPTERS[harness](exe, model, prompt, cwd or str(ROOT), deadline(worker, role), write)
    else:
        code, text = 127, f'{harness} not found (${PLACES[harness][0]}, PATH, app place)'
    result = Result(worker, model, classify(code, text), text.strip(), round(time.monotonic() - start, 1), *usage)
    record(result, role, judge(result.text) if judge and result.status == 'ok' else '')
    return result
def record(result: Result, role: str = '-', check: str = '') -> None:
    ok, s = result.status == 'ok', result.status
    check = check or (('-' if result.text.strip() else 'empty') if ok else 'timeout' if s == 'timeout' else 'infra')
    try:
        LOG.parent.mkdir(parents=True, exist_ok=True)
        reason = '' if ok else result.text.replace('\t', ' ').replace('\n', ' ')[-160:]
        tokens, cached = (str(n) if n > 0 else '-' for n in (result.tokens, result.cached_tokens))
        with LOG.open('a', encoding='utf-8', newline='\n') as fh:
            fh.write(f'{time.strftime("%Y-%m-%dT%H:%M")}\t{result.worker}\t{result.model}\t{role}\t'
                     f'{s}\t{result.seconds}\t{reason}\t{check}\t{tokens}\t{cached}\n')
    except OSError:
        pass

def tally() -> dict:
    seen: dict = {}
    for f in calls():
        seen.setdefault(f[1], []).append((f[4], float(f[5])))
    return {w: (len(c), sum(s == 'ok' for s, _ in c) / len(c),
                statistics.median([t for s, t in c if s == 'ok'] or [0]))
            for w, c in seen.items()}

OFFERS = {'agy': ['models'], 'opencode': ['models'], 'ollama': ['list'], 'codex': ['debug', 'models']}

def _ids(text: str) -> set:
    try:
        return {m['slug'] for m in json.JSONDecoder().raw_decode(text.lstrip())[0]['models']}
    except (ValueError, KeyError, TypeError):
        return set()
def offered(harness: str) -> set | None:
    if harness not in OFFERS or not (exe := find(harness)):
        return None
    code, text = run([exe, *OFFERS[harness]], timeout=60)
    if harness == 'codex':  # its two catalogs disagreed within an hour (2026-11-23): union, hidden ids too
        cache = pathlib.Path(os.environ.get('CODEX_HOME', HOME / '.codex')) / 'models_cache.json'
        return (_ids(text) | _ids(cache.read_text(encoding='utf-8') if cache.is_file() else '')) or None
    return {line.split()[0] for line in text.splitlines() if line.strip()} if code == 0 else None
def live(row: dict, offers: dict | None = None) -> str:
    if row['harness'] not in ADAPTERS:
        return 'host'
    if not (exe := find(row['harness'])):
        return 'missing'
    code, _ = run([exe, '--help'], timeout=30)
    if code != 0:
        return f'--help exit {code}'
    offers, h = ({} if offers is None else offers), row['harness']
    have = offers[h] if h in offers else offers.setdefault(h, offered(h))
    return 'ok' if have is None or row['id'] in have else f'{row["id"]} no longer offered'
