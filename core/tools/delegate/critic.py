# critic.py — cross-vendor pre-bring() review on the isolated sandbox copy: choose reviewers, parse strict verdicts, and verify the critic never mutates the copy or real tree.
from __future__ import annotations

import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import delegation  # noqa: E402
import workers  # noqa: E402


def needs_critic(seen: dict, c: dict) -> bool:
    mode = c.get('critic', 'auto')
    return mode == 'always' or (mode == 'auto' and bool(seen.get('review')))


def critic_rows(author_row: dict, catalog=None) -> list[dict]:
    """Available reviewers from another vendor, free first and Claude last among subscriptions."""
    vendor = author_row.get('vendor')
    if not vendor:
        return []

    def priority(r):
        paid = r.get('cost') != 'free'
        return paid, paid and r.get('harness') == 'claude', r.get('job') not in ('critic-fast', 'critic-high')

    rows = workers.catalog() if catalog is None else catalog
    return sorted((r for r in rows if r.get('vendor') and r['vendor'] != vendor
                   and 'EXTREME COST' not in r.get('trap', '') and r.get('depleted', '-') == '-'
                   and not workers.cooling(r['worker'])), key=priority)


def _critic_reply(text: str) -> tuple[str, str]:
    verdicts, findings = [], []
    for line in text.splitlines():
        clean = line.replace('*', '').replace('`', '').strip()
        if not clean.lower().startswith('verdict:'):
            findings.append(line)
            continue
        verdict = clean.partition(':')[2].strip()
        if fail := re.fullmatch(r'fail\b(.*)', verdict, re.IGNORECASE):
            verdicts.append('fail')
            if detail := fail[1].lstrip(' :-–—'):
                findings.append(detail)
        else:
            verdicts.append(verdict.lower())
    body = '\n'.join(findings).strip()
    if 'fail' in verdicts:
        return 'fail', body or 'verdict: fail'
    if verdicts == ['pass']:
        return 'pass', body
    return '', body or 'critic did not return verdict: pass'


def critic_verdict(text: str) -> tuple[bool, str]:
    verdict, findings = _critic_reply(text)
    return verdict == 'pass', findings


def critic_prompt(c: dict, author_answer: str, diff_text: str) -> str:
    s = delegation.sections(author_answer)
    parts = ['Review the changes against the contract. Start your reply with exactly `verdict: pass` or '
             '`verdict: fail`, then give findings with the most severe first (at most 150 words).',
             f'Goal: {c["goal"]}', '## Write paths\n' + '\n'.join(c['write_paths']),
             '## Checks\n' + '\n'.join(c['checks']), f'## Answer\n{s.get("Answer", "")}']
    for heading in delegation.LISTS:
        if items := delegation.list_items(s.get(heading, '')):
            parts.append(f'## {heading}\n' + '\n'.join(items))
    return '\n\n'.join([*parts, f'## Diff\n{diff_text}'])


def critique(critics, caller, prompt, copy, tried, *, box, repo) -> tuple[str, bool]:
    """Return failure evidence and whether to stop without retrying the author."""
    audit_errors = (OSError, subprocess.CalledProcessError, UnicodeError)
    try:
        repo_before = box.snapshot(repo, file_state=True)
        copy_before = box.snapshot(copy, file_state=True)
    except audit_errors as error:
        return f'critic could not snapshot the review trees: {error}'[:1200], True

    unavailable = []
    for crow in critics:
        who = crow['worker']
        r = caller(who, prompt, 'critic', cwd=str(copy), write=False)
        evidence = []
        try:
            if escaped := box.escaped(repo, repo_before):
                evidence.append(f'sandbox escape: changed the real tree: {", ".join(escaped)}')
        except audit_errors as error:
            evidence.append(f'could not verify the real tree: {error}')
        try:
            copy_after = box.snapshot(copy, file_state=True)
            modified = sorted(p or 'HEAD' for p in copy_before.keys() | copy_after.keys()
                              if copy_before.get(p) != copy_after.get(p))
            if modified:
                evidence.append(f'modified the copy: {", ".join(modified)}')
        except audit_errors as error:
            evidence.append(f'could not verify the copy: {error}')
        if evidence:
            return f'critic ({who}) ' + '\n'.join(line[:500] for line in evidence), True
        verdict, findings = _critic_reply(r.text)
        if verdict != 'fail' and r.status != 'ok':
            miss = f'{who}: {r.status}'
            unavailable.append(miss)
            tried.append(f'critic {miss}')
            continue
        if verdict == 'pass':
            tried.append(f'critic {who}: pass')
            return '', False
        return f'critic ({who}) rejected: {findings}'[:1200], False
    return f'critic unavailable ({", ".join(unavailable)})'[:1200], True
