import json
import pytest
from noetic.knowledge.stack import render_compact_charter_prompt


def test_compact_prompt_keeps_all_mandatory_content_and_selects_by_task():
    required = {'tier': 1, 'operational_rule': 'Never expose private data'}
    unrelated = {'tier': 2, 'operational_rule': 'Polish typography', 'context': 'fonts'}
    relevant = {'tier': 2, 'operational_rule': 'Use database transactions', 'context': 'database'}
    tension = {'tension_dimension': 'speed versus safety', 'conflicting_heuristics': ['one', 'two']}
    charter = {'harmonized_heuristics': [required, unrelated, relevant], 'unresolved_tensions': [tension]}
    base = render_compact_charter_prompt({'harmonized_heuristics': [required, relevant], 'unresolved_tensions': [tension]},
                                         'Improve database reliability', safety_constraints=('Require consent',))
    result = render_compact_charter_prompt(charter, 'Improve database reliability', safety_constraints=('Require consent',),
                                           max_prompt_bytes=base['prompt_bytes'])
    payload = json.loads(result['prompt'].split('\n', 1)[1])
    assert payload['heuristics'] == [required, relevant]
    assert payload['unresolved_tensions'] == [tension]
    assert payload['safety_constraints'] == ['Require consent']
    assert len(result['prompt'].encode('utf-8')) <= base['prompt_bytes']
    assert result['heuristics_omitted'] == 1


def test_budget_refuses_to_drop_mandatory_content_and_counts_unicode_bytes():
    charter = {'harmonized_heuristics': [{'tier': 1, 'operational_rule': 'Guard'}],
               'unresolved_tensions': [{'tension_dimension': 'té'}]}
    full = render_compact_charter_prompt(charter, 'té', safety_constraints=('Do no harm',))
    with pytest.raises(ValueError, match='too small'):
        render_compact_charter_prompt(charter, 'té', safety_constraints=('Do no harm',),
                                      max_prompt_bytes=full['prompt_bytes'] - 1)


def test_rejects_previously_trimmed_charter():
    with pytest.raises(ValueError, match='previously trimmed'):
        render_compact_charter_prompt({'token_budget_metadata': {'trimmed_count': 1}}, 'task')
