import pytest
from noetic.knowledge.graph_memory import GraphMemory

TEXT = 'Mira built a search tool to find forgotten notes.'
NODES = [
    {'id': 'mira', 'type': 'person', 'label': 'Mira', 'quote': 'Mira', 'certainty': 'observed'},
    {'id': 'build', 'type': 'action', 'label': 'Built search', 'quote': 'built a search tool', 'certainty': 'observed'},
    {'id': 'goal', 'type': 'goal', 'label': 'Find forgotten notes', 'quote': 'find forgotten notes', 'certainty': 'observed'},
    {'id': 'theme', 'type': 'theme', 'label': 'Rediscovery', 'quote': 'find forgotten notes', 'certainty': 'inferred'},
]
EDGES = [
    {'id': 'did', 'subject': 'mira', 'predicate': 'performed', 'object': 'build', 'quote': 'Mira built a search tool', 'certainty': 'observed'},
    {'id': 'why', 'subject': 'build', 'predicate': 'aimed at', 'object': 'goal', 'quote': 'built a search tool to find forgotten notes', 'certainty': 'observed'},
    {'id': 'general', 'subject': 'goal', 'predicate': 'exemplifies', 'object': 'theme', 'quote': 'find forgotten notes', 'certainty': 'inferred'},
]


def test_persistence_provenance_and_graph_traversal(tmp_path):
    db = tmp_path / 'graph.sqlite'
    with GraphMemory(db) as graph:
        assert graph.replace_source('note-1', TEXT, NODES, EDGES) == {'nodes': 4, 'edges': 3}
    with GraphMemory(db) as graph:
        assert graph.search('mIrA')[0]['id'] == 'mira'
        result = graph.neighborhood('mira', 2)
        assert {n['id'] for n in result['nodes']} == {'mira', 'build', 'goal'}
        assert {e['predicate'] for e in result['edges']} == {'performed', 'aimed at'}
        assert all(e['source_id'] == 'note-1' for e in result['edges'])
        assert next(e for e in graph.neighborhood('mira', 3)['edges'] if e['id'] == 'general')['certainty'] == 'inferred'


def test_replacement_is_atomic_and_delete_keeps_shared_nodes(tmp_path):
    with GraphMemory(tmp_path / 'graph.sqlite') as graph:
        graph.replace_source('one', TEXT, NODES, EDGES)
        graph.replace_source('two', TEXT, NODES[:1], [])
        with pytest.raises(ValueError):
            graph.replace_source('one', TEXT, [dict(NODES[0], label='Different')], [])
        assert len(graph.neighborhood('mira', 3)['edges']) == 3
        assert graph.delete_source('one')
        assert graph.search('Mira') and not graph.search('Built search')
        assert not graph.delete_source('one')


def test_rejects_unsupported_evidence_and_dangling_edges(tmp_path):
    with GraphMemory(tmp_path / 'graph.sqlite') as graph:
        with pytest.raises(ValueError, match='Evidence quote'):
            graph.replace_source('one', TEXT, [dict(NODES[0], quote='invented')], [])
        with pytest.raises(ValueError, match='endpoints'):
            graph.replace_source('one', TEXT, NODES[:1], EDGES[:1])
        assert graph.search('Mira') == []

def test_new_extraction_can_change_source_local_node_names(tmp_path):
    with GraphMemory(tmp_path / 'graph.sqlite') as graph:
        graph.replace_source('one', TEXT, NODES, EDGES)
        updated = [dict(NODES[0], label='Mira person')]
        graph.replace_source('one', TEXT, updated, [])
        assert graph.search('Mira person')[0]['id'] == 'mira'
        assert graph.search('Built search') == []
        # The store retains the digest and extracted evidence, not a copy of source text.
        assert graph.db.execute('SELECT text FROM sources').fetchone()[0].startswith('sha256:')


def test_cross_source_name_matches_are_suggestions_with_evidence(tmp_path):
    with GraphMemory(tmp_path / 'graph.sqlite') as graph:
        graph.replace_source('one', TEXT, [NODES[0]], [])
        other = dict(NODES[0], id='other', label='MIRA')
        graph.replace_source('two', TEXT, [other], [])
        candidates = graph.related_candidates('mira')
        assert len(candidates) == 1
        assert candidates[0]['id'] == 'other' and candidates[0]['identity_confirmed'] is False
        assert candidates[0]['evidence'][0]['source_id'] == 'two'
