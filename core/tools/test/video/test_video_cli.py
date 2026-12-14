# test_video_cli.py — T1 unit tests for the video CLI's batch path (no network, injected runners)
#
# The batch path exists because a step that costs N decisions is the step that gets skipped:
# an INBOX drain with eight links used to be eight invocations. What is asserted here is that
# one call covers all of them and that no single bad link can end the run.
import importlib.util
import subprocess
import sys
from importlib.machinery import SourceFileLoader

import pytest
from conftest import WORKSPACE_ROOT  # the depth lives in one file, not nine

_PATH = WORKSPACE_ROOT / 'core/tools/video/video'
# The tool is extensionless by convention (core/tools/SPECS.md § Adding a tool), so the
# loader has to be named explicitly — import by path cannot infer it from the suffix.
_spec = importlib.util.spec_from_file_location('video_cli', _PATH,
                                               loader=SourceFileLoader('video_cli', str(_PATH)))
video_cli = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(video_cli)


def bundle(url, text='body', ok=True, method='captions'):
    return {'url': url, 'source': 'yt', 'ok': ok, 'title': 't',
            'uploader': None, 'text': text, 'method': method}


def test_cli_usage_exits_1():
    r = subprocess.run([sys.executable, str(_PATH)], capture_output=True, text=True, encoding='utf-8')
    assert r.returncode == 1
    assert 'Usage' in r.stderr


def test_urls_from_text_reads_bare_markdown_and_parenthesised_links():
    text = ('bare https://a.com/1 here\n'
            '[a reel](https://b.com/2) and (https://c.com/3)\n'
            'end of sentence https://d.com/4.\n')
    assert video_cli.urls_from_text(text) == [
        'https://a.com/1', 'https://b.com/2', 'https://c.com/3', 'https://d.com/4']


def test_urls_from_text_dedups_in_order():
    text = 'https://a.com/1 https://b.com/2 https://a.com/1'
    assert video_cli.urls_from_text(text) == ['https://a.com/1', 'https://b.com/2']


def test_a_raising_extractor_does_not_abort_the_batch():
    def explode(url, level='auto', save=False):
        if url == 'https://b.com':
            raise RuntimeError('login required')
        return bundle(url)

    out = video_cli.run_batch(['https://a.com', 'https://b.com', 'https://c.com'],
                              _assemble=explode, _fetch=lambda u: '')
    assert [b['url'] for b in out] == ['https://a.com', 'https://b.com', 'https://c.com']
    assert [b['ok'] for b in out] == [True, False, True]
    assert 'login required' in out[1]['error']


def test_a_link_with_no_media_falls_back_to_web_fetch():
    calls = []

    def fetch(url):
        calls.append(url)
        return 'page text'

    out = video_cli.run_batch(['https://page.com'],
                              _assemble=lambda u, **k: dict(bundle(u, text='', ok=False, method='none'),
                                                            error='no media'),
                              _fetch=fetch)
    assert calls == ['https://page.com']
    assert out[0]['method'] == 'web/fetch'
    assert out[0]['text'] == 'page text'
    assert out[0]['ok'] is True
    assert 'error' not in out[0]


def test_a_link_with_media_never_reaches_web_fetch():
    def fetch(url):
        raise AssertionError('the ladder already answered')

    out = video_cli.run_batch(['https://v.com'], _assemble=lambda u, **k: bundle(u),
                              _fetch=fetch)
    assert out[0]['method'] == 'captions'


def test_from_file_reads_every_link_in_one_call(tmp_path):
    f = tmp_path / 'INBOX.md'
    f.write_text('- https://a.com/1 útil pro isoroll\n- [x](https://b.com/2)\n', encoding='utf-8', newline='\n')
    urls, level, save, as_json, force = video_cli.parse_args(['--from', str(f)])
    assert urls == ['https://a.com/1', 'https://b.com/2']
    assert (level, save, as_json, force) == ('auto', False, False, False)


def test_parse_args_keeps_the_single_url_form_and_its_flags():
    urls, level, save, as_json, force = video_cli.parse_args(['https://a.com', '--level', 'meta',
                                                               '--save', '--json', '--force'])
    assert urls == ['https://a.com']
    assert (level, save, as_json, force) == ('metadata', True, True, True)


@pytest.mark.parametrize('fallback_error', [None, 'fetch timed out'])
def test_a_mixed_batch_prints_one_block_per_link_and_a_summary(capsys, monkeypatch, fallback_error):
    def half(url, **kwargs):
        if url.endswith('2'):
            return bundle(url, text='', method='none')  # metadata reported success
        return bundle(url)

    def fetch(url):
        if fallback_error:
            raise TimeoutError(fallback_error)
        return ' \n'

    monkeypatch.setattr(video_cli, 'assemble', half)
    monkeypatch.setattr(video_cli, 'web_fetch', fetch)
    code = video_cli.main(['https://a.com/1', 'https://b.com/2'])
    out, err = capsys.readouterr()
    assert code == 0, 'a partial failure must not stop the drain'
    assert '[1/2] https://a.com/1' in out
    assert '[2/2] https://b.com/2' in out
    assert '2 links · 1 ok · 1 failed' in out
    assert (fallback_error or 'no text extracted') in err


def test_web_fetch_rejects_output_from_a_failing_process(monkeypatch):
    def run(argv, **kwargs):
        assert argv == [sys.executable, str(video_cli.FETCH), 'https://page.com']
        return subprocess.CompletedProcess(argv, 1, stdout='error-only output', stderr='HTTP 403')

    monkeypatch.setattr(video_cli.subprocess, 'run', run)
    result = video_cli.extract_one('https://page.com', _assemble=lambda u, **k: bundle(u, text=''))
    assert result['ok'] is False
    assert result['text'] == ''
    assert 'HTTP 403' in result['error']


def test_no_links_is_not_an_error(tmp_path, capsys):
    f = tmp_path / 'INBOX.md'
    f.write_text('nothing captured yet\n', encoding='utf-8', newline='\n')
    assert video_cli.main(['--from', str(f)]) == 0
    assert 'no links found' in capsys.readouterr().err
