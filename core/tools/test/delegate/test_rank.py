# T1 delegate rank: model names match Artificial Analysis items, indexes sort best first with nulls last, and the key comes from the environment or segredos.env.
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'delegate'))
import rank  # noqa: E402

ITEMS = [
    {'name': 'GPT-6.2 Sol',
     'evaluations': {'artificial_analysis_intelligence_index': 71}},
    {'name': 'Gemini 4 Hydrogen',
     'evaluations': {'artificial_analysis_intelligence_index': 68}},
    {'name': 'DeepSeek V4.1 Flash',
     'evaluations': {'artificial_analysis_intelligence_index': 52}},
    {'name': 'Nemotron 3 Ultra',
     'evaluations': {'artificial_analysis_intelligence_index': None}},
]


def test_match_prefers_an_exact_name_and_does_not_care_about_case_or_dots():
    assert rank.match('GPT-6.2-SOL', ITEMS) is ITEMS[0]
    assert rank.match('deepseek-v4.1-flash', ITEMS) is ITEMS[2]


def test_match_takes_the_longest_name_contained_in_or_around_the_name():
    assert rank.match('gemini-4', ITEMS) is ITEMS[1]
    assert rank.match('gemini-4-hydrogen-medium', ITEMS) is ITEMS[1]


def test_match_returns_none_when_no_name_fits():
    assert rank.match('qwen3.5-9b', ITEMS) is None


def test_rank_sorts_known_indexes_best_first_and_unknowns_last():
    ranked = rank.rank(['nemotron-3-ultra', 'deepseek-v4.1-flash', 'gpt-6.2-sol', 'unknown'], ITEMS)
    assert ranked == [
        ('gpt-6.2-sol', 71),
        ('deepseek-v4.1-flash', 52),
        ('nemotron-3-ultra', None),
        ('unknown', None),
    ]


def test_verdict_names_the_best_then_the_other_indexes_then_the_unknowns():
    ranked = [
        ('gpt-6.2-sol', 71),
        ('gemini-4-hydrogen', 68),
        ('deepseek-v4.1-flash', 52),
        ('nemotron-3-ultra', None),
    ]
    assert rank.verdict(ranked) == (
        'best: gpt-6.2-sol (71); hydrogen 68, deepseek 52; unknown: nemotron')


def test_key_comes_from_a_temp_env_file_when_the_environment_has_none(tmp_path):
    secrets = tmp_path / 'segredos.env'
    secrets.write_text('OTHER=1\nexport ARTIFICIAL_ANALYSIS_API_KEY="temp-key"\n',
                       encoding='utf-8', newline='\n')
    assert rank.api_key(env={}, path=secrets) == 'temp-key'
    assert rank.api_key(env={'ARTIFICIAL_ANALYSIS_API_KEY': 'env-key'}, path=secrets) == 'env-key'


def test_a_fresh_cache_avoids_the_call_and_a_stale_one_does_not(tmp_path):
    cache = tmp_path / 'aa-index.json'
    rank.write_cache({'data': ITEMS}, cache, now=1000)
    assert rank.answer('k', cache=cache, now=1000 + rank.TTL,
                       get=lambda key: (_ for _ in ()).throw(AssertionError('called')))['data'] == ITEMS
    body = rank.answer('k', cache=cache, now=1000 + rank.TTL + 1,
                       get=lambda key: {'data': ITEMS})
    assert body['data'] == ITEMS


def test_a_missing_key_stops_with_one_line_on_stderr(monkeypatch, capsys):
    monkeypatch.setattr(rank, 'api_key', lambda: None)
    assert rank.main(['gpt-6.2-sol']) == 2
    assert capsys.readouterr().err.count('\n') == 1
