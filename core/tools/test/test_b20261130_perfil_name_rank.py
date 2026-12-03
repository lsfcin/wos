# b20261130 perfil: OpenAlex put another person first for "Leandro de Almeida Melo"; the hit carrying the name's tokens leads. No network.
import openalex


def test_the_hit_with_the_query_tokens_leads_even_when_openalex_ranks_it_second():
    hits = [{'display_name': 'Laís de Carvalho'}, {'display_name': 'Leandro Almeida Melo'}]
    assert openalex.rank_by_name('Leandro de Almeida Melo', hits)[0]['display_name'] == 'Leandro Almeida Melo'


def test_accents_and_case_do_not_matter_and_ties_keep_openalex_order():
    hits = [{'display_name': 'ANY BATISTA'}, {'display_name': 'Any Batista de Almeida'}]
    assert [h['display_name'] for h in openalex.rank_by_name('Ány Batista', hits)] == ['ANY BATISTA', 'Any Batista de Almeida']
