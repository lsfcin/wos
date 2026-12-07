# T1 delegate score: score failed routes and orchestrator verdicts from a temporary delegation log.
import importlib.machinery
import importlib.util
import pathlib
import sys

import pytest

_DELEGATE = pathlib.Path(__file__).resolve().parents[2] / 'delegate'
sys.path.insert(0, str(_DELEGATE))
import score  # noqa: E402


def _row(trail: str, work: str = 'draft') -> str:
    return f'2026-12-03T10:00\t{work}\tok\t{trail}\t0\t1\tgoal\n'


@pytest.fixture
def log(tmp_path):
    path = tmp_path / 'delegations.tsv'
    path.write_text(_row('glm: quota → sol try 1: check failed (exit 2): test → sol: blocked')
                    + _row('hydrogen: ok on try 1'), encoding='utf-8', newline='\n')
    return path


def test_unrated_rows_score_each_route_by_outcome(log):
    assert score.scoreboard(log).splitlines() == [
        'hydrogen  draft  n=1  net=+1',
        'sol  draft  n=2  net=-2 — blocked; check failed (exit 2): test',
        'glm  draft  n=1  net=+0',
    ]


def test_rate_targets_last_worker_and_replaces_previous_verdict(log):
    before = log.read_text(encoding='utf-8').splitlines()
    score.rate(log, 'last', '+1', 'accepted')
    assert log.read_text(encoding='utf-8').splitlines() == [before[0], before[1] + '\t+1\taccepted']
    assert score.scoreboard(log).splitlines()[0] == 'hydrogen  draft  n=1  net=+1'
    score.rate(log, 2, -1, 'missed the goal')
    assert log.read_text(encoding='utf-8').splitlines()[1] == before[1] + '\t-1\tmissed the goal'
    assert score.scoreboard(log).splitlines()[0] == 'hydrogen  draft  n=1  net=-1 — missed the goal'


def test_zero_removes_all_events_from_the_rated_row(log):
    score.rate(log, 1, 0)
    assert score.scoreboard(log) == 'hydrogen  draft  n=1  net=+1'


def test_manual_verdict_replaces_only_the_last_route_event(log):
    score.rate(log, 1, -1, 'missed the goal')
    assert score.scoreboard(log).splitlines() == [
        'hydrogen  draft  n=1  net=+1',
        'sol  draft  n=2  net=-2 — missed the goal; check failed (exit 2): test',
        'glm  draft  n=1  net=+0',
    ]


def test_negative_verdict_overrides_an_ok_route(log):
    log.write_text(_row('sol: ok'), encoding='utf-8', newline='\n')
    score.rate(log, 'last', -1, 'rework')
    assert score.scoreboard(log) == 'sol  draft  n=1  net=-1 — rework'


def test_window_is_per_pair_and_reasons_are_recent_distinct_and_short(log):
    long_reason = 'x' * 90
    older = _row('sol: outside window') + _row('sol: timeout', work='review')
    recent = ''.join(_row(f'sol: {reason}') for reason in ('busy', 'blocked', 'timeout', 'timeout', long_reason))
    log.write_text(older + recent + _row('sol: ok on try 1', work='review'), encoding='utf-8', newline='\n')
    assert score.scoreboard(log, window=5).splitlines() == [
        'sol  review  n=2  net=+0 — timeout',
        f'sol  draft  n=5  net=-5 — {long_reason[:60]}; timeout; blocked',
    ]
    assert score.scoreboard(log, window=1).splitlines() == [
        'sol  review  n=1  net=+1',
        f'sol  draft  n=1  net=-1 — {long_reason[:60]}',
    ]


def test_default_window_keeps_ten_verdicts(log):
    log.write_text(_row('sol: unknown') + _row('sol: timeout') * 10, encoding='utf-8', newline='\n')
    assert score.scoreboard(log) == 'sol  draft  n=10  net=-10 — timeout'


@pytest.mark.parametrize(('row', 'verdict', 'reason', 'error'), [
    ('last', '-1', '', 'required'),
    ('last', '-1', 'x' * 81, '80 characters'),
    ('last', '2', '', 'verdict'),
    (0, '+1', '', 'outside'),
])
def test_invalid_rating_leaves_the_log_alone(log, row, verdict, reason, error):
    before = log.read_bytes()
    with pytest.raises(ValueError, match=error):
        score.rate(log, row, verdict, reason)
    assert log.read_bytes() == before


def test_ask_rates_and_scores_without_calling_a_worker(log, monkeypatch, capsys):
    loader = importlib.machinery.SourceFileLoader('score_ask', str(_DELEGATE / 'ask'))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader('score_ask', loader))
    loader.exec_module(module)
    monkeypatch.setattr(module.produce, 'RUNS', log)
    monkeypatch.setattr(module, 'ask', lambda *args, **kwargs: pytest.fail('called a worker'))
    monkeypatch.setattr(sys, 'argv', ['ask', '--rate', 'last', '-1', 'missed the goal'])
    assert module.main() == 0
    monkeypatch.setattr(sys, 'argv', ['ask', '--score'])
    assert module.main() == 0
    assert capsys.readouterr().out.splitlines()[0] == 'hydrogen  draft  n=1  net=-1 — missed the goal'
