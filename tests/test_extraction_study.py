import json

import pytest

from noetic.evals.extraction_study import validate
from tools.score_extraction import BASE, DATA, report, summarize


def test_reviewed_attempts_match_recorded_outputs():
    metrics = report()
    assert len(metrics) == 3
    for p in (BASE / "runs").glob("*.json"):
        run = json.loads(p.read_text(encoding="utf-8"))
        for row in run["results"]:
            if row["status"] == "error":
                if row["generation"]["status"] == "ok":
                    with pytest.raises(ValueError):
                        validate(json.loads(row["generation"]["answer"]))
            else:
                assert validate(row["note"])["rejected"] == (row["status"] == "rejected")
                if row["generation"]:
                    assert json.loads(row["generation"]["answer"]) == row["note"]
        m = metrics[p.stem]
        assert m["tp"] + m["tn"] + m["fp"] + m["fn"] + m["errors"] == 12
        assert m["faithful"] + m["unsupported"] + m["incomplete"] == m["tp"]
        review = json.loads((BASE / "reviews.json").read_text(encoding="utf-8"))[p.stem]
        run["results"].pop()
        with pytest.raises(ValueError, match="Review"):
            summarize(run, review, json.loads(DATA.read_text(encoding="utf-8")))


def test_rule_approval_is_distinct_from_faithfulness():
    m = report()["rule-based-baseline"]
    assert m["faithful"] == 3 and m["unsupported"] == 3 and m["fp"] == 4
    assert m["accuracy"] == 8 / 12 and m["f1"] == 0.75
