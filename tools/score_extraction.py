"""Replay the separately recorded semantic review and model telemetry."""
from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "docs/extractors"
DATA = ROOT / "noetic/evals/heldout_dataset.json"


def digest(data):
    return sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def summarize(run, review, cases):
    rows = run["results"]
    if digest([cases, run]) != review["fingerprint"]:
        raise ValueError("Review does not match inputs and outputs")
    labels = {r["id"]: r["should_pass"] for r in cases}
    if len(rows) != len(labels) or {r["id"] for r in rows} != set(labels):
        raise ValueError("Expected one attempt per input")
    grades = review["grades"]
    if set(grades) != {r["id"] for r in rows if labels[r["id"]] and r["status"] == "accepted"}:
        raise ValueError("Incomplete or extraneous semantic review")
    counts = Counter()
    times = []
    for row in rows:
        key, status = row["id"], row["status"]
        times.append(row["seconds"])
        if status == "error":
            counts["errors"] += 1
        elif status == "rejected":
            counts["fn" if labels[key] else "tn"] += 1
        elif status == "accepted":
            counts["tp" if labels[key] else "fp"] += 1
            if labels[key]:
                grade, explanation = grades[key]
                if grade not in {"faithful", "incomplete", "unsupported"} or not explanation.strip():
                    raise ValueError(key)
                counts[grade] += 1
        else:
            raise ValueError(status)
    tp, fp = counts["tp"], counts["fp"]
    times.sort()
    result = {k: counts[k] for k in ("tp", "fp", "tn", "fn", "errors", "faithful", "incomplete", "unsupported")}
    result.update(accuracy=(tp + counts["tn"]) / len(rows),
                  f1=2 * tp / (sum(labels.values()) + tp + fp),
                  p50=times[math.ceil(len(times) * .50)-1], p95=times[math.ceil(len(times) * .95)-1],
                  seconds=sum(times), seconds_per_usable=sum(times) / counts["faithful"] if counts["faithful"] else None)
    for key in ("input_tokens", "output_tokens"):
        result[key] = (sum(r["generation"][key] for r in rows)
                       if all(r["generation"] and key in r["generation"] for r in rows) else None)
    return result


def report(directory=BASE):
    cases = json.loads(DATA.read_text(encoding="utf-8"))
    reviews = json.loads((directory / "reviews.json").read_text(encoding="utf-8"))
    runs = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in (directory / "runs").glob("*.json")}
    if runs.keys() != reviews.keys():
        raise ValueError("Missing run or review")
    return {key: summarize(run, reviews[key], cases) for key, run in runs.items()}


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path, nargs="?", default=BASE)
    parser.add_argument("--markdown", action="store_true")
    args = parser.parse_args()
    results = report(args.directory)
    if args.markdown:
        print("| Model | Accuracy | F1 | Faithful | Errors | P50 s | P95 s | Seconds/faithful | USD/faithful |")
        print("|---|---:|---:|---:|---:|---:|---:|---:|---|")
        for name, m in results.items():
            seconds = m["seconds_per_usable"]
            cost = "unmeasured" if seconds is not None else "undefined"
            elapsed = f"{seconds:.6f}" if seconds is not None else "undefined"
            print(f"| {name} | {m['accuracy']:.3f} | {m['f1']:.3f} | {m['faithful']} | {m['errors']} "
                  f"| {m['p50']:.6f} | {m['p95']:.6f} | {elapsed} | {cost} |")
    else:
        print(json.dumps(results, indent=2))
