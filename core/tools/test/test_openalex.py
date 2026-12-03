# T1 openalex: a profile carries the ids a person file cites, and a topic search ranks who signed most. No network.
import openalex


def _authorship(aid, name, *insts, orcid=None):
    return {'author': {'id': f'https://openalex.org/{aid}', 'display_name': name,
                       'orcid': f'https://orcid.org/{orcid}' if orcid else None},
            'institutions': [{'display_name': i} for i in insts]}


def test_a_profile_keeps_the_bare_ids_a_person_file_cites():
    raw = {'id': 'https://openalex.org/A1', 'display_name': 'Ana', 'orcid': 'https://orcid.org/0000-0001',
           'last_known_institutions': [{'display_name': 'Universidade de Pernambuco'}],
           'topics': [{'display_name': f't{i}'} for i in range(8)], 'works_count': 9,
           'summary_stats': {'h_index': 3}}
    p = openalex.profile(raw, [{'publication_year': 2026, 'title': 'X'}])
    assert (p['openalex'], p['orcid']) == ('A1', '0000-0001')
    assert p['institutions'] == ['Universidade de Pernambuco']
    assert len(p['topics']) == 5
    assert p['recent_works'] == [{'year': 2026, 'title': 'X'}]


def test_an_author_without_orcid_or_stats_still_profiles():
    p = openalex.profile({'id': 'https://openalex.org/A2', 'display_name': 'Bia'})
    assert p['orcid'] is None and p['h_index'] is None and p['institutions'] == []


def test_a_topic_search_ranks_by_works_signed_and_filters_by_institution_substring():
    works = [
        {'title': 'W1', 'publication_year': 2025, 'authorships': [
            _authorship('A1', 'Ana', 'Universidade de Pernambuco'),
            _authorship('A9', 'Zé', 'Universidade Estadual do Ceará')]},
        {'title': 'W2', 'publication_year': 2026, 'authorships': [
            _authorship('A1', 'Ana', 'Universidade Federal Rural de Pernambuco'),
            _authorship('A2', 'Bia', 'Universidade de Pernambuco')]},
    ]
    ranked = openalex.authors_on(works, where='pernambuco')
    assert [r['name'] for r in ranked] == ['Ana', 'Bia']  # Zé is out: Ceará
    assert ranked[0]['institutions'] == ['Universidade Federal Rural de Pernambuco', 'Universidade de Pernambuco']
    assert [w['title'] for w in ranked[0]['works']] == ['W1', 'W2']
