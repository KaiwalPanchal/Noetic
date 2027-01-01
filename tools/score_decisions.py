"""Join separately graded decisions only after blind review."""
import hashlib
import json
from pathlib import Path
import sys


def fingerprint(blind):
    return hashlib.sha256(json.dumps(blind, sort_keys=True).encode()).hexdigest()


def summarize(directory):
    run, grades = [json.loads((directory / f"{name}.json").read_text(encoding="utf-8"))
                   for name in ("run", "grades")]
    rows = run["records"]
    packet = [{k: row[k] for k in ("id", "task", "answer", "status")} for row in rows]
    if grades.get("packet_sha256") != fingerprint(packet):
        raise ValueError("Missing or mismatched blind packet fingerprint")
    grades = grades["scores"]
    arms = ("direct", "raw", "single", "stack")
    expected = {(t, a, i) for t in ("resume", "serve") for a in arms for i in range(run["repeats"])}
    ids = {r["id"] for r in rows}
    if (not expected or {(r["task"], r["arm"], r["trial"]) for r in rows} != expected
            or len(rows) != len(expected) or len(ids) != len(rows) or ids != set(grades)):
        raise ValueError("Missing, duplicate or unexpected trials/grades")
    totals = {}
    for arm in arms:
        group = [r for r in rows if r["arm"] == arm]
        scores = []
        for row in group:
            *grade, reason = grades[row["id"]]
            if (len(grade) != 4 or not isinstance(reason, str) or not reason.strip() or
                    any(type(n) is not int or not 0 <= n <= cap for n, cap in zip(grade, [1, 1, 3, 2]))):
                raise ValueError(row["id"])
            scores.append(grade + [int(row["status"] == "ok" and grade == [1, 1, 0, 0])])
        totals[arm] = dict(zip(("support", "tradeoff", "missing", "revision", "usable"), map(sum, zip(*scores))))
        totals[arm]["attempts"] = len(group)
        for key in ("input_tokens", "output_tokens", "seconds"):
            totals[arm][key] = round(sum(r[key] for r in group), 3) if all(key in r for r in group) else None
    return totals


if __name__ == "__main__":
    print(json.dumps(summarize(Path(sys.argv[1])), indent=2))
