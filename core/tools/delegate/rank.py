# rank.py — rank candidate models by the Artificial Analysis Intelligence Index, with a 24 h cache of the free API answer.
#
# WHY THIS EXISTS: a new worker has no benchmark row yet, so the orchestrator needs a prior or a
# tie-break from one public index (core/models.txt keeps the measured columns by hand).
import json
import os
import pathlib
import sys
import time
import urllib.request

KEY = 'ARTIFICIAL_ANALYSIS_API_KEY'
URL = 'https://artificialanalysis.ai/api/v2/data/llms/models'
CORE = pathlib.Path(__file__).resolve().parents[2]
MODELS = CORE / 'models.txt'
SECRETS = CORE / 'segredos.env'
CACHE = CORE / 'state' / 'aa-index.json'
TTL = 24 * 60 * 60
TIMEOUT = 20


def norm(text: str) -> str:
    """A model name as one comparable token: lower case, dots as hyphens, no spaces."""
    return str(text).lower().replace('.', '-').replace(' ', '-')


def index(item: dict):
    """The item's Intelligence Index, or None when it is missing or not a number."""
    value = (item.get('evaluations') or {}).get('artificial_analysis_intelligence_index')
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def match(name: str, items: list):
    """The item whose normalized name best fits `name`: an exact one, else the longest contained
    in or around it; None when nothing fits."""
    key = norm(name)
    best, size = None, 0
    for item in items:
        their = norm(item.get('name', ''))
        if their == key:
            return item
        if their and (their in key or key in their) and len(their) > size:
            best, size = item, len(their)
    return best


def rank(names: list, items: list) -> list:
    """(name, index or None) for each name, best first, unmeasured last; input order breaks ties."""
    rows = []
    for name in names:
        item = match(name, items)
        rows.append((name, index(item) if item else None))
    known = [r for r in rows if r[1] is not None]
    known.sort(key=lambda r: -r[1])
    return known + [r for r in rows if r[1] is None]


def short(name: str) -> str:
    """A model name's most distinctive token, for the compact verdict."""
    return max(name.replace('.', '-').split('-'), key=len)


def number(value) -> str:
    return str(int(value)) if float(value).is_integer() else f'{value:g}'


def verdict(ranked: list) -> str:
    """One sentence: the best model, every other measured index, then the unknowns."""
    known = [(name, idx) for name, idx in ranked if idx is not None]
    unknown = [name for name, idx in ranked if idx is None]
    if not known:
        return 'best: none; unknown: ' + ', '.join(short(n) for n in unknown) if unknown else 'best: none'
    head = f'best: {known[0][0]} ({number(known[0][1])})'
    rest = ', '.join(f'{short(name)} {number(idx)}' for name, idx in known[1:])
    parts = [head, rest] if rest else [head]
    if unknown:
        parts.append('unknown: ' + ', '.join(short(n) for n in unknown))
    return '; '.join(parts)


def env_line(text: str, key: str = KEY):
    """The value of `key=...` in an env file, without `export` or wrapping quotes; None when absent."""
    for line in text.splitlines():
        value = line.strip()
        if value.startswith('export '):
            value = value[7:].lstrip()
        if value.startswith(key + '='):
            value = value[len(key) + 1:].strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in '"\'':
                value = value[1:-1]
            return value or None
    return None


def api_key(env=None, path=SECRETS):
    """The API key from the environment first, then the workspace's gitignored secrets file."""
    env = os.environ if env is None else env
    value = env.get(KEY, '').strip()
    if value:
        return value
    try:
        text = pathlib.Path(path).read_text(encoding='utf-8')
    except OSError:
        return None
    return env_line(text)


def read_cache(path=CACHE, now=None):
    """The cached API answer when younger than 24 h, else None."""
    path, now = pathlib.Path(path), time.time() if now is None else now
    try:
        box = json.loads(path.read_text(encoding='utf-8'))
        saved, data = float(box['saved']), box['data']
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return data if 0 <= now - saved <= TTL else None


def write_cache(data, path=CACHE, now=None) -> None:
    """Keep the API answer for the next 24 h."""
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({'saved': time.time() if now is None else now, 'data': data}),
                    encoding='utf-8', newline='\n')


def fetch(key: str) -> dict:
    """The live API answer; urllib raises for a network, HTTP or decoding failure."""
    request = urllib.request.Request(URL, headers={'x-api-key': key, 'accept': 'application/json'})
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        return json.load(response)


def answer(key: str, cache=CACHE, now=None, get=None) -> dict:
    """The cached answer when fresh, else one live call, cached before it is returned."""
    cached = read_cache(cache, now)
    if cached is not None:
        return cached
    body = (get or fetch)(key)
    if not isinstance(body, dict) or not isinstance(body.get('data'), list):
        raise ValueError('unexpected API answer')
    write_cache(body, cache, now)
    return body


def models(path=MODELS) -> list:
    """Every model name in core/models.txt's first tab-separated column."""
    rows = []
    for line in pathlib.Path(path).read_text(encoding='utf-8').splitlines():
        if line.strip() and not line.startswith('#'):
            rows.append(line.split('\t')[0])
    return rows


def main(argv=None) -> int:
    names = list(sys.argv[1:] if argv is None else argv)
    if not names:
        try:
            names = models()
        except OSError as error:
            print(f'rank: cannot read {MODELS}: {error}', file=sys.stderr)
            return 2
    key = api_key()
    if not key:
        print(f'rank: missing {KEY} in the environment or core/segredos.env', file=sys.stderr)
        return 2
    try:
        body = answer(key)
    except Exception as error:
        print(f'rank: network error: {error}', file=sys.stderr)
        return 2
    ranked = rank(names, body.get('data', []))
    for name, idx in ranked:
        print(f'{name}\t{number(idx) if idx is not None else "-"}')
    print(verdict(ranked))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
