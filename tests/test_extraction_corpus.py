import json
from collections import Counter

from tools.extraction_corpus import LENGTHS, MANIFEST, SOURCES, packet


def test_frozen_split_and_label_isolation():
    rows = json.loads(MANIFEST.read_text(encoding="utf-8"))["cases"]
    assert Counter(r["split"] for r in rows) == {"development": 12, "comparison": 36}
    assert len({r["sha256"] for r in rows}) == len({r["id"] for r in rows}) == 48
    for family in sum(SOURCES.values(), []):
        group = [r for r in rows if r["family"] == family]
        assert len({r["split"] for r in group}) == 1
        assert sorted(r["words"] for r in group) == list(LENGTHS)
        group.sort(key=lambda r: r["start"])
        for a, b in zip(group, group[1:]):
            assert a["start"] + a["words"] <= b["start"]
    # Exercise the packet projection using real development text from the repository.
    text = MANIFEST.with_name("README.md").read_text(encoding="utf-8")
    assert packet([dict(rows[0], text=text)]) == [{"text": text, "id": rows[0]["id"]}]
