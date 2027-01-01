"""Reconstruct the frozen review packet. Only this explicit command fetches archives."""
import argparse
import hashlib
import itertools
import json
import random
import re
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "docs" / "extraction" / "manifest.json"
ARCHIVES = {
    "inaugural": "b3b2cb7bd82697b58ff79c75af20ab963810d191a8c3d1f7c240f98e5d27a895",
    "gutenberg": "2d3c3ab548c653944310f37f536443ec85d0a0ad855fcae217a0c9efdce2d611",
}
SOURCES = {
    "address": ["1789-Washington", "1797-Adams", "1801-Jefferson", "1809-Madison",
                "1817-Monroe", "1861-Lincoln", "1877-Hayes"],
    "fiction": ["austen-emma", "carroll-alice", "edgeworth-parents", "melville-moby_dick"],
    "drama": ["shakespeare-hamlet"],
}
DEVELOPMENT = {"1789-Washington", "1809-Madison", "austen-emma"}
LENGTHS = (48, 112, 192, 512)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def shingles(text):
    words = re.findall(r"\w+", text.lower())
    return {tuple(words[i:i+8]) for i in range(len(words) - 7)}


def validate(rows):
    if len(rows) != 48 or len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Missing or duplicate cases")
    history = set()
    for filename in ("golden_dataset.json", "heldout_dataset.json"):
        for case in json.loads((ROOT / "noetic/evals" / filename).read_text(encoding="utf-8")):
            history.update(shingles(case["source_text"]))
    for row in rows:
        if history & shingles(row["text"]):
            raise ValueError("Overlap with regression examples")
    for a, b in itertools.combinations(rows, 2):
        if a["split"] != b["split"] and (a["family"] == b["family"]
                                           or shingles(a["text"]) & shingles(b["text"])):
            raise ValueError("Family or text overlap across splits")


def build(cache):
    cache.mkdir(parents=True, exist_ok=True)
    rows = []
    for name, digest in ARCHIVES.items():
        path = cache / f"{name}.zip"
        if not path.exists():
            url = f"https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages/corpora/{name}.zip"
            with urlopen(url, timeout=45) as response:
                data = response.read()
            if sha(data) != digest:
                raise ValueError(f"Archive changed: {name}")
            path.write_bytes(data)
        if sha(path.read_bytes()) != digest:
            raise ValueError(f"Archive changed: {name}")
        with ZipFile(path) as z:
            for genre, sources in SOURCES.items():
                for source in sources:
                    member = f"{name}/{source}.txt"
                    if member not in z.namelist():
                        continue
                    text = z.read(member).decode("utf-8")
                    words = list(re.finditer(r"\S+", text))
                    for i, length in enumerate(LENGTHS):
                        start = (len(words) - sum(LENGTHS)) * (i + 1) // 5 + sum(LENGTHS[:i])
                        piece = text[words[start].start():words[start + length - 1].end()]
                        rows.append(dict(family=source, genre=genre, member=member, start=start,
                                         words=length, text=piece, sha256=sha(piece.encode()),
                                         split="development" if source in DEVELOPMENT else "comparison"))
    random.Random(801).shuffle(rows)
    for i, row in enumerate(rows):
        row["id"] = f"E{i+1:02}"
    validate(rows)
    return rows


def packet(rows):
    return [{"id": row["id"], "text": row["text"]} for row in rows]


def manifest(rows):
    return dict(version=1, archives=ARCHIVES, review="pending",
                cases=[{k: v for k, v in row.items() if k != "text"} for row in rows])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--cache", type=Path, default=Path(".noetic/sources"))
    args = parser.parse_args()
    rows = build(args.cache)
    if manifest(rows) != json.loads(MANIFEST.read_text(encoding="utf-8")):
        raise ValueError("Reconstructed cases differ from frozen manifest")
    with args.output.open("x", encoding="utf-8") as out:
        json.dump(packet(rows), out, ensure_ascii=False, indent=2)
    print(f"Verified {len(rows)} passages. Review pending.")
