# openalex.py — who a researcher is and who works on a topic, from OpenAlex (Lattes refuses machines)
import json
import unicodedata
import urllib.parse
import urllib.request

API = 'https://api.openalex.org'


def get(path: str, **params) -> dict:
    """GET an OpenAlex endpoint; params are urlencoded as given."""
    url = f'{API}/{path}?' + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={'User-Agent': 'workspace-perfil'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


def short(url: str | None) -> str | None:
    """https://orcid.org/0000-... -> 0000-...; https://openalex.org/A1 -> A1."""
    return url.rsplit('/', 1)[-1] if url else None


def _tokens(text: str) -> set:
    plain = unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode().lower()
    return set(plain.split())


def rank_by_name(name: str, hits: list) -> list:
    """OpenAlex's relevance order can put another person first; most query tokens in display_name wins, ties keep its order."""
    want = _tokens(name)
    return sorted(hits, key=lambda h: -len(want & _tokens(h.get('display_name') or '')))


def profile(raw: dict, works: list | None = None) -> dict:
    """One OpenAlex author record reduced to what a person file needs."""
    return {
        'name': raw.get('display_name'),
        'openalex': short(raw.get('id')),
        'orcid': short(raw.get('orcid')),
        'institutions': [i['display_name'] for i in raw.get('last_known_institutions') or []],
        'topics': [t['display_name'] for t in (raw.get('topics') or [])[:5]],
        'works_count': raw.get('works_count', 0),
        'h_index': (raw.get('summary_stats') or {}).get('h_index'),
        'recent_works': [{'year': w.get('publication_year'), 'title': w.get('title')} for w in works or []],
    }


def authors_on(works: list, where: str = '') -> list:
    """Authors of the given works, ranked by how many of them they signed.

    `where` keeps only authorships whose institution name contains it (case-insensitive),
    so 'Pernambuco' reaches UPE, UFRPE, UFPE and IFPE at once.
    """
    seen: dict = {}
    for w in works:
        for a in w.get('authorships') or []:
            insts = [i['display_name'] for i in a.get('institutions') or []]
            if where and not any(where.lower() in i.lower() for i in insts):
                continue
            aid = short(a['author'].get('id'))
            row = seen.setdefault(aid, {'name': a['author'].get('display_name'), 'openalex': aid,
                                        'orcid': short(a['author'].get('orcid')),
                                        'institutions': [], 'works': []})
            row['institutions'] = sorted(set(row['institutions']) | set(insts))
            row['works'].append({'year': w.get('publication_year'), 'title': w.get('title')})
    return sorted(seen.values(), key=lambda r: (-len(r['works']), r['name'] or ''))
