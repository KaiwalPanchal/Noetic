import json

from typer.testing import CliRunner

from noetic.cli import app
from noetic.knowledge.config import Config
from noetic.knowledge.graph_memory import GraphMemory
from noetic.tools.prompts import schema
from workflows.graph_memory.workflow import _db


def test_graph_commands_show_evidence_and_forget_source(tmp_path):
    (tmp_path / 'noetic.config.json').write_text('{}', encoding='utf-8')
    cfg = Config(tmp_path, {})
    text = 'Asha used checklists to reduce errors.'
    with GraphMemory(_db(cfg)) as graph:
        graph.replace_source('inbox/example.md', text, [
            {'id': 'p', 'type': 'person', 'label': 'Asha', 'quote': 'Asha', 'certainty': 'observed'},
            {'id': 'a', 'type': 'action', 'label': 'used checklists', 'quote': 'used checklists', 'certainty': 'observed'},
        ], [{'id': 'e', 'subject': 'p', 'predicate': 'PERFORMED', 'object': 'a',
             'quote': 'Asha used checklists', 'certainty': 'observed'}])
    runner = CliRunner()
    result = runner.invoke(app, ['graph-search', 'Asha', '--vault', str(tmp_path)])
    assert result.exit_code == 0, result.output
    assert json.loads(result.output)[0]['id'] == 'p'
    result = runner.invoke(app, ['graph-neighbors', 'p', '--vault', str(tmp_path)])
    assert result.exit_code == 0, result.output
    edge = json.loads(result.output)['edges'][0]
    assert edge['source_id'] == 'inbox/example.md'
    assert edge['quote'] == 'Asha used checklists'
    result = runner.invoke(app, ['graph-forget', 'inbox/example.md', '--vault', str(tmp_path)])
    assert result.exit_code == 0, result.output
    with GraphMemory(_db(cfg)) as graph:
        assert graph.search('Asha') == []


def test_extraction_schema_is_available():
    assert schema('graph_extraction')['type'] == 'object'

def test_ingest_through_real_cli_and_agent_process(tmp_path):
    import sys
    note = tmp_path / 'note.md'
    note.write_text('Asha used checklists to reduce errors.', encoding='utf-8')
    marker = tmp_path / 'called.txt'
    script = tmp_path / 'extractor.py'
    response = {'nodes': [
        {'id': 'person', 'type': 'person', 'label': 'Asha', 'quote': 'Asha', 'certainty': 'observed'},
        {'id': 'action', 'type': 'action', 'label': 'used checklists', 'quote': 'used checklists', 'certainty': 'observed'},
    ], 'edges': [{'id': 'did', 'subject': 'person', 'predicate': 'performed', 'object': 'action',
                  'quote': 'Asha used checklists', 'certainty': 'observed'}], 'harness_notes': []}
    script.write_text('import sys\nfrom pathlib import Path\nsys.stdin.read()\nPath(' + repr(str(marker)) + ').write_text("called")\nprint(' + repr(json.dumps(response)) + ')\n', encoding='utf-8')
    config = {'agents': ['fixture'], 'commands': {'fixture': {'argv': [sys.executable, str(script)]}}, 'private_paths': ['private']}
    (tmp_path / 'noetic.config.json').write_text(json.dumps(config), encoding='utf-8')
    private = tmp_path / 'private'
    private.mkdir()
    (private / 'secret.md').write_text('secret', encoding='utf-8')
    runner = CliRunner()
    denied = runner.invoke(app, ['graph-ingest', 'private/secret.md', '--vault', str(tmp_path)])
    assert denied.exit_code != 0 and not marker.exists()
    accepted = runner.invoke(app, ['graph-ingest', 'note.md', '--vault', str(tmp_path)])
    assert accepted.exit_code == 0, (accepted.output, accepted.exception)
    assert marker.exists()
    with GraphMemory(_db(Config(tmp_path, config))) as graph:
        result = graph.search('Asha')
        assert len(result) == 1
        claims = graph.neighborhood(result[0]['id'], 1)['edges']
        assert claims[0]['quote'] == 'Asha used checklists'
        assert claims[0]['source_id'] == 'note.md'
