# produce.py — the artifact mode: pick the route ladder, run each route in its own copy, hold it to the contract's checks, retry with the evidence, and hand the orchestrator a report instead of the files.
#
# WHY THE REPORT IS ALL THE ORCHESTRATOR READS. Its context is re-read every turn, and cache reads
# are 59% of the bill (core/experiments/output-cost.md): delegation pays only when the orchestrator
# never opens what the worker wrote. Paths, hashes, check results and the three lists, nothing else.
#
# WHY A FAILURE NEVER COMES BACK AS FILES. The panel's (argon, 2026-11-26) biggest cost risk is the
# orchestrator rescuing a failed worker by reading its files; a retry gets the wrapper's evidence in
# ## Last Failure instead, and after `of` tries the next route takes the task in a fresh copy.
from __future__ import annotations

import datetime
import os
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import critic  # noqa: E402
import delegation  # noqa: E402
import sandbox  # noqa: E402
import workers  # noqa: E402
from critic import critic_prompt, critic_rows, critic_verdict, needs_critic  # noqa: E402, F401

MAX_RUNGS = 4  # a ceiling per run: at most this many routes, `of` tries each
RUNS = workers.ROOT / 'core' / 'state' / 'delegations.tsv'


def caller_harness(env=None) -> str:
    """Identify the calling harness from an explicit override or session markers."""
    env = os.environ if env is None else env
    markers = {
        'claude': ('CLAUDE_CODE_SESSION_ID', 'CLAUDE_SESSION_ID'),
        'codex': ('CODEX_THREAD_ID', 'CODEX_SESSION_ID'),
        'opencode': ('OPENCODE_MODEL', 'OPENCODE_SESSION_ID'),
        'agy': ('AGY_SESSION_ID', 'ANTIGRAVITY_SESSION_ID'),
    }
    return env.get('WOS_CALLER_HARNESS') or next(
        (h for h, keys in markers.items() if any(env.get(k) for k in keys)), '')


def ladder(job: str = 'coder') -> list:
    """One writing route per harness, free first, favouring a different harness and vendor."""
    caller = caller_harness()
    vendor = {'claude': 'anthropic', 'codex': 'openai', 'agy': 'google'}.get(caller, '')

    def priority(r):
        harness = r['harness']
        return (r['cost'] != 'free', harness == caller, r.get('vendor') == vendor,
                harness == 'claude', r['job'] != job)

    seen, out = set(), []
    for r in sorted(workers.catalog(), key=priority):
        if ('EXTREME COST' not in r.get('trap', '') and r.get('tools') == 'tools' and r['depleted'] == '-'
                and r['harness'] not in seen and not workers.cooling(r['worker'])):
            seen.add(r['harness'])
            out.append(r)
    return out


def produced(text: str, works: set, roles: dict, rows=None, caller=workers.call, root=workers.ROOT, box=sandbox,
             critic_candidates=None) -> tuple:
    """An artifact run: (status, the report the orchestrator reads). `roles` maps a role to its pre-prompt."""
    c = delegation.parse(text)
    delegation.validate(c, works, set(roles))
    inline, by_path = delegation.bundle(c['read_paths'], root)
    repo, prefix = box.owner(root, c['write_paths'])  # the copy, the worker's paths and the checks all start at the owning repo
    by_path = [p[len(prefix):] if p.startswith(prefix) else str(root / p) for p in by_path]
    writes = [w[len(prefix):] for w in c['write_paths']]
    pre = f'{roles[c["role"]]}\n\n' if c['role'] != '-' else ''
    pre_critic = f'{roles["critic"]}\n\n' if roles.get('critic') else ''
    tried, last, of, start = [], c['sections'].get('Last Failure', ''), c['attempt'][1], datetime.datetime.now()
    kept = None  # the last copy whose changes failed: kept until something better, so a near miss can be read, not redone
    for row in (rows if rows is not None else ladder())[:MAX_RUNGS]:
        copy, failed_edit, won = box.make(repo), False, False
        try:
            for n in range(1, of + 1):
                before = box.snapshot(repo) if hasattr(box, 'snapshot') else {}
                cc = {**c, 'write_paths': writes, 'attempt': (n, of), 'sections': {**c['sections'], **({'Last Failure': last} if last else {})}}
                r = caller(row['worker'], pre + delegation.prompt(cc, inline, by_path, timeout=workers.deadline(row['worker'], c['role'])), c['role'],
                           cwd=str(copy), write=True, judge=lambda t: delegation.read(t)['check'])
                if escaped := (box.escaped(repo, before) if hasattr(box, 'escaped') else []):
                    last = (f'sandbox escape: {", ".join(escaped)} changed in the real tree outside the copy'
                            ' (if the orchestrator wrote them, it broke the rule: never write the repo while a worker runs)')[-1200:]
                    tried.append(f'{row["worker"]} try {n}: {last.splitlines()[0][:100]}')
                    failed_edit = failed_edit or bool(box.changed(copy))  # the copy is kept: an escape never costs the work
                    break
                if r.status != 'ok':
                    tried.append(f'{row["worker"]}: {r.status}')
                    break
                seen, changed = delegation.read(r.text), box.changed(copy)
                if seen['status'] in ('blocked', 'split'):
                    return report(c, seen['status'], tried + [f'{row["worker"]}: {seen["status"]}'], r.text, [], [], start)
                out, failed = delegation.outside(changed, writes), [x for x in box.check(copy, c['checks']) if x[1]]
                stop_after_critic = False
                if seen['status'] == 'ok' and changed and not out and not failed:
                    evidence = ''
                    if needs_critic(seen, c):
                        critics = critic_rows(row, critic_candidates)
                        if critics:
                            prompt = pre_critic + critic_prompt(cc, r.text, box.diff(copy))
                            evidence, stop_after_critic = critic.critique(critics, caller, prompt, copy, tried, box=box, repo=repo)
                        elif c['critic'] == 'always':
                            evidence, stop_after_critic = 'critic unavailable (no cross-vendor critic available)', True
                        else:
                            tried.append('critic: skipped (no eligible cross-vendor critic)')
                    if not evidence:
                        files = [(prefix + p, h) for p, h in box.bring(copy, repo, changed)]
                        won = True
                        return report(c, 'ok', tried + [f'{row["worker"]}: ok on try {n}'], r.text, files, c['checks'], start)
                else:
                    status = seen['status'] if seen['status'] in delegation.STATUSES else 'bad-format'
                    rejected = '' if status == 'ok' else f'worker returned status: {status}\n'
                    detail = delegation.failure(out, failed, changed, limit=1200 - len(rejected))
                    evidence = (rejected + detail).strip() or 'artifact checks failed without diagnostic output'
                failed_edit = failed_edit or bool(changed)
                tried.append(f'{row["worker"]} try {n}: {evidence.splitlines()[0][:100]}')
                if stop_after_critic:
                    return report(c, 'fail', tried, evidence, [], [], start, kept=copy)
                if last == evidence:
                    break
                last = evidence
        finally:
            if failed_edit and not won:
                if kept:
                    box.drop(kept)
                kept = copy
            else:
                box.drop(copy)
            if won and kept:
                box.drop(kept)
    return report(c, 'fail', tried, last, [], [], start, kept=kept)


def report(c: dict, status: str, tried: list, answer: str, files: list, passed: list, start, log=None, kept=None) -> tuple:
    """What enters the orchestrator's context, and one row in core/state/delegations.tsv with its size in tokens."""
    s = delegation.sections(answer)
    lines = [f'status: {status}', 'route: ' + ' → '.join(tried or ['none left'])]
    lines += [f'wrote {p} {h}' for p, h in files] + [f'check passed: {x}' for x in passed]
    if status == 'ok':
        lines += [f'## {k}\n{s[k][:400]}' for k in delegation.LISTS if s.get(k, 'none').strip('-* .').lower() != 'none']
    elif status == 'fail':
        lines += [f'kept: {kept} (the last failed copy; delete it when read)'] if kept else []
        lines += [f'## Last Failure\n{answer[-1200:]}']
    else:
        lines += [(s.get('Questions') or s.get('Subtasks', ''))[:1200]]
    text = '\n'.join(lines) + '\n'
    tokens = (len(text) + len(c.get('goal', ''))) // delegation.CHARS_PER_TOKEN
    log = log or RUNS
    log.parent.mkdir(parents=True, exist_ok=True)
    goal = ' '.join(c['goal'].replace('\t', ' ').splitlines())[:80]
    with log.open('a', encoding='utf-8', newline='\n') as fh:
        fh.write('\t'.join([f'{start:%Y-%m-%dT%H:%M}', c['work'], status, ' → '.join(tried).replace('\t', ' '),
                            f'{(datetime.datetime.now() - start).total_seconds():.0f}', str(tokens), goal]) + '\n')
    return status, text
