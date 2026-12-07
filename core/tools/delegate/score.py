# score.py — record verdicts in the delegation log and summarize recent results by worker and work.
import argparse
import pathlib
import re
import tempfile


def _lines(log: pathlib.Path) -> list[str]:
    try:
        with log.open(encoding='utf-8', newline='') as fh:
            return fh.readlines()
    except FileNotFoundError:
        return []


def _routes(trail: str) -> list[tuple[str, str]]:
    routes = []
    for segment in trail.split(' → '):
        label, _, reason = segment.partition(': ')
        worker = re.fullmatch(r'(\S+)(?: try \d+)?', label)
        if worker and reason:
            routes.append((worker[1], reason[:80]))
    return routes


def _auto(reason: str) -> int:
    """A route that ended ok passed its checks: +1. A spent quota says nothing about fit: 0. Anything else: -1."""
    if reason == 'ok' or reason.startswith('ok on try '):
        return 1
    return 0 if reason == 'quota' else -1


def _events(fields: list[str]) -> list[tuple[str, int, str]]:
    if len(fields) < 7:
        return []
    verdict, note = (fields[7:9] + ['', ''])[:2]
    if verdict == '0':
        return []
    routes = _routes(fields[3])
    events = [(worker, _auto(reason), reason) for worker, reason in routes]
    if routes and verdict in ('+1', '-1'):  # the orchestrator's read of the result overrides the last route's own
        events[-1] = (routes[-1][0], int(verdict), note[:80])
    return events


def rate(log: pathlib.Path, row: int | str, verdict: int | str, reason: str = '') -> None:
    """Set a line's verdict and reason, preserving the original seven fields."""
    value = str(verdict)
    if value not in ('+1', '1', '-1', '0'):
        raise ValueError('verdict must be +1, -1 or 0')
    reason = ' '.join(reason.replace('\t', ' ').splitlines()).strip()
    if value == '-1' and not reason:
        raise ValueError('a reason is required for -1')
    if len(reason) > 80:
        raise ValueError('a reason must be at most 80 characters')

    log = log.resolve()
    lines = _lines(log)
    try:
        number = len(lines) if row == 'last' else int(row)
    except ValueError:
        raise ValueError('row must be a line number or last') from None
    if not 1 <= number <= len(lines):
        raise ValueError(f'row {row} is outside the delegation log')
    line = lines[number - 1]
    content = line.rstrip('\r\n')
    fields = content.split('\t')
    if len(fields) < 7 or not _routes(fields[3]):
        raise ValueError(f'row {row} has no logged worker')
    revised = '\t'.join([*fields[:7], '+1' if value == '1' else value, reason]) + line[len(content):]

    with tempfile.TemporaryDirectory(dir=log.parent) as directory:
        temp = pathlib.Path(directory) / log.name
        with temp.open('w', encoding='utf-8', newline='') as fh:
            fh.writelines([*lines[:number - 1], revised, *lines[number:]])
        temp.chmod(log.stat().st_mode & 0o777)
        if _lines(log) != lines:
            raise ValueError('delegation log changed during rating; retry')
        temp.replace(log)


def scoreboard(log: pathlib.Path, window: int = 10) -> str:
    """Show each pair's last verdicts in log order, newest pair first."""
    pairs: dict[tuple[str, str], list[tuple[int, str]]] = {}
    for line in reversed(_lines(log)):
        fields = line.rstrip('\r\n').split('\t')
        for worker, value, reason in reversed(_events(fields)):
            recent = pairs.setdefault((worker, fields[1]), [])
            if len(recent) < window:
                recent.append((value, reason))

    board = []
    for (worker, work), recent in list(pairs.items())[:40]:
        if recent:
            reasons = list(dict.fromkeys(reason[:60] for value, reason in recent if value < 0 and reason))[:3]
            notes = ' — ' + '; '.join(reasons) if reasons else ''
            board.append(f'{worker}  {work}  n={len(recent)}  net={sum(value for value, _ in recent):+d}{notes}')
    return '\n'.join(board)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Show the delegation scoreboard.')
    parser.add_argument('--score', required=True, type=pathlib.Path, metavar='LOG')
    if board := scoreboard(parser.parse_args().score):
        print(board)
