# Verify batched routing rebuilds and the publish notice at workspace take.
import subprocess
import sys
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
from pathlib import Path
from subprocess import CompletedProcess
from types import SimpleNamespace
from unittest.mock import Mock, call

import pytest

from conftest import WORKSPACE_ROOT, floor_of

sys.path[:0] = [str(WORKSPACE_ROOT / 'core/tools/wos/publish'), str(WORKSPACE_ROOT / 'core/hooks/session')]
import crossing  # noqa: E402
import rebuild  # noqa: E402
import reminders  # noqa: E402

ROUTING = 'hooks/routing/context_synchronizer.py'


@pytest.mark.parametrize('batch_fails', [False, True])
def test_rebuild_batches_routing_and_retries_failed_batch(monkeypatch, tmp_path, batch_fails):
    leaves = ['.', 'a leaf', 'core/SPECS.md']
    monkeypatch.setattr(rebuild, 'leaves', Mock(return_value=leaves))

    def run(target, script, *args):
        assert target == tmp_path
        if batch_fails and script == ROUTING and args in (tuple(leaves), ('a leaf',)):
            stderr = 'batch error' if len(args) > 1 else 'leaf error'
            return CompletedProcess(args, 1, '', stderr)
        return CompletedProcess(args, 0, '', '')

    runner = Mock(side_effect=run)
    monkeypatch.setattr(rebuild, '_run', runner)
    expected = [call(tmp_path, ROUTING, *leaves)]
    if batch_fails:
        expected.extend(call(tmp_path, ROUTING, leaf) for leaf in leaves)
    expected.extend([call(tmp_path, 'hooks/routing/norms.py'),
                     call(tmp_path, 'tools/wos/sync-skills'),
                     call(tmp_path, 'tools/wos/permissions', '--check')])

    assert rebuild.generators(tmp_path) == (['routing a leaf: leaf error'] if batch_fails else [])
    assert runner.call_args_list == expected
    rebuild.leaves.assert_called_once_with(tmp_path)


def test_rebuild_skips_routing_without_leaves(monkeypatch, tmp_path):
    monkeypatch.setattr(rebuild, 'leaves', lambda target: [])
    runner = Mock(return_value=CompletedProcess([], 0))
    monkeypatch.setattr(rebuild, '_run', runner)

    assert rebuild.generators(tmp_path) == []
    assert all(invocation.args[1] != ROUTING for invocation in runner.call_args_list)


def test_publish_status_counts_orphans_only_on_request(monkeypatch, tmp_path):
    floor = floor_of(target=tmp_path, roots=('core',), files=('AGENTS.md',), trees=('code',))
    last = '2026-12-01T00:00:00+00:00'
    git = Mock(side_effect=[last, 'abc\ndef', last, 'abc\ndef'])
    report = Mock(return_value=SimpleNamespace(orphans={'one', 'two', 'three'}))
    monkeypatch.setattr(crossing, 'floor', lambda: floor)
    monkeypatch.setattr(crossing, 'report', report)
    monkeypatch.setattr(reminders, '_git', git)

    assert reminders.publish_status(count_orphans=False) == (2, None)
    report.assert_not_called()
    assert reminders.publish_status(count_orphans=True) == (2, 3)
    report.assert_called_once_with()
    assert git.call_args_list == [
        call('log', '-1', '--format=%cI', cwd=tmp_path),
        call('log', f'--since={last}', '--format=%h', '--', 'core', 'AGENTS.md', 'code'),
    ] * 2


@pytest.mark.parametrize('target_exists', [False, True])
def test_publish_status_needs_a_target_commit(monkeypatch, tmp_path, target_exists):
    target = tmp_path if target_exists else tmp_path / 'missing'
    monkeypatch.setattr(crossing, 'floor', lambda: floor_of(target=target))
    report = Mock()
    git = Mock(return_value='')
    monkeypatch.setattr(crossing, 'report', report)
    monkeypatch.setattr(reminders, '_git', git)

    assert reminders.publish_status(count_orphans=True) == (0, None)
    report.assert_not_called()
    assert git.call_args_list == ([call('log', '-1', '--format=%cI', cwd=target)]
                                  if target_exists else [])


@pytest.fixture
def take(monkeypatch):
    monkeypatch.setattr(sys, 'path', sys.path.copy())
    loader = SourceFileLoader('take', str(WORKSPACE_ROOT / 'core/tools/wos/take'))
    tool = module_from_spec(spec_from_loader(loader.name, loader))
    loader.exec_module(tool)
    monkeypatch.setattr(sys, 'argv', ['take', str(WORKSPACE_ROOT), 'test', '--session', 'test'])
    monkeypatch.setattr(tool.lock, 'take', Mock(return_value=('', 'taken')))
    monkeypatch.setattr(tool.outbox, 'pending', lambda repo: [])
    monkeypatch.setattr(tool.agora, 'item', lambda repo, name: None)
    return tool


@pytest.mark.parametrize(('counts', 'expected'), [
    ((2, None), '[Publish] 2 commit(s) behind, 0 orphan(s)'),
    ((0, 3), '[Publish] 0 commit(s) behind, 3 orphan(s)'),
    ((0, 0), ''),
])
def test_take_reports_publish_work_at_workspace_root(monkeypatch, capsys, take, counts, expected):
    monkeypatch.setattr(take.lock, 'repo_of', lambda path: WORKSPACE_ROOT)
    enabled = Mock(return_value=True)
    monkeypatch.setattr(reminders.feature_law, 'is_enabled', enabled)
    status = Mock(return_value=counts)
    monkeypatch.setattr(reminders, 'publish_status', status)

    assert take.main() == 0
    enabled.assert_called_once_with('publish')
    status.assert_called_once_with(count_orphans=True)
    lines = [line for line in capsys.readouterr().out.splitlines() if '[Publish]' in line]
    assert lines == ([expected + ' — offer to rebuild with the WOS publish skill.'] if expected else [])


@pytest.mark.parametrize('reason', ['nested', 'disabled', 'refused', 'error'])
def test_take_skips_or_survives_publish_check(monkeypatch, capsys, take, tmp_path, reason):
    repo = tmp_path if reason == 'nested' else WORKSPACE_ROOT
    monkeypatch.setattr(take.lock, 'repo_of', lambda path: repo)
    if reason == 'refused':
        take.lock.take.return_value = ('refused', '')
    enabled = Mock(return_value=reason != 'disabled')
    monkeypatch.setattr(reminders.feature_law, 'is_enabled', enabled)
    status = Mock(side_effect=OSError('publish status unavailable'))
    monkeypatch.setattr(reminders, 'publish_status', status)

    assert take.main() == (1 if reason == 'refused' else 0)
    assert '[Publish]' not in capsys.readouterr().out
    if reason == 'error':
        status.assert_called_once_with(count_orphans=True)
    else:
        status.assert_not_called()
    if reason in ('nested', 'refused'):
        enabled.assert_not_called()


def test_cli_syncs_multiple_targets_in_order(tmp_path: Path) -> None:
    targets = [Path('second leaf'), Path('first')]
    contexts = [target / 'CONTEXT.md' for target in targets]
    for context in contexts:
        context_file = tmp_path / context
        context_file.parent.mkdir()
        context_file.write_text('# leaf\n> a leaf\n', encoding='utf-8', newline='\n')
    done = subprocess.run([sys.executable, '-X', 'utf8', str(WORKSPACE_ROOT / 'core' / ROUTING),
                           *map(str, targets)],
                          cwd=tmp_path, check=True, capture_output=True, text=True, encoding='utf-8')
    assert done.stdout.splitlines() == [f'✓ routing-sync: {context}' for context in contexts]
    assert all('<!-- routing:start -->' in (tmp_path / context).read_text(encoding='utf-8') for context in contexts)
