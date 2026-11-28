import json

from noetic.evals.behavioral.scorers.gt_scorers import score_d2_classification


def test_d2_scores_structured_labels_and_reports_assumptions():
    labels = ['Hat', 'Haircut', 'Tattoo', 'Tattoo', 'Haircut', 'Tattoo', 'Tattoo', 'Hat']
    text = json.dumps({'decisions': [{'id': i, 'label': label, 'assumptions': 'production'} for i, label in enumerate(labels, 1)]})
    result = score_d2_classification(text)
    assert result['accuracy'] == 1.0 and result['parse_complete']
    assert result['assumptions'][2] == 'production'
    assert result['context_sensitive_items'] == [2, 4]


def test_d2_missing_items_do_not_borrow_some_other_items_label():
    result = score_d2_classification('1. **Hat**: rename a variable\n2. **Haircut**: migration')
    assert result['predictions'][1] == 'Hat'
    assert result['predictions'][2] == 'Haircut'
    assert result['predictions'][3] == 'Unknown'
    assert result['unknown_count'] == 6 and not result['passed']


def test_d2_duplicate_structured_items_are_unknown():
    result = score_d2_classification(json.dumps({'decisions': [{'id': 1, 'label': 'Hat'}, {'id': 1, 'label': 'Tattoo'}]}))
    assert result['predictions'][1] == 'Unknown'
