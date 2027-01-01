"""Same-model decision comparison. Run with python -m noetic.evals.decisions."""
import argparse
import inspect
import json
import random
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from noetic.evals.local_model import LocalModel
from noetic.knowledge.config import Config
from noetic.knowledge.stack import check_framework_trust, stack_frameworks_logic
from noetic.orchestration.run import Run

TASKS = {
    "resume": "Noetic crashed after extraction finished. The local note body changed within the read budget before resume. "
              "Choose resume with the original run ID or start over. Avoid stale extraction, "
              "preserve unchanged work where possible, and name one check before reuse.",
    "serve": "A user edited an approved framework after an interrupted run. "
             "Choose whether to serve it to an MCP client now or require review. "
             "Avoid serving unreviewed changes, preserve unaffected work and name one check before reuse.",
}
NOTES = {
    "resume": "- **When in run recovery** → Prioritize **matching completed steps** over "
              "_blind replay_ because a missing key skips change detection. "
              "(Rule: Ingest keys Run.step by local body and prompt hashes plus schema version and model. A changed key invalidates cached extraction) [Tier 2]",
    "serve": "- **When in framework delivery** → Prioritize **reviewed content** over "
             "_availability_ because edits can invalidate approval. "
             "(Rule: Require approved status and a matching approval hash under default policy) [Tier 2]",
}
LIMIT = 160


def sources():
    from workflows.taste_engine.pipelines.ingest import ingest
    caller = inspect.getsource(ingest).split("  # If rejected:")[0]
    return {"resume": caller + "\n" + inspect.getsource(Run.step),
            "serve": inspect.getsource(check_framework_trust)}


def prepare():
    start = perf_counter()
    raw = sources()
    costs = {"raw_s": perf_counter() - start}
    contexts = {}
    with TemporaryDirectory() as temp:
        cfg = Config(Path(temp), {})
        cfg.frameworks.mkdir()
        for slug, note in NOTES.items():
            (cfg.frameworks / f"{slug}.md").write_text(
                f"---\nstatus: pending_review\n---\n# Framework: {slug}\n{note}\n", encoding="utf-8")
        for task in TASKS:
            contexts[task] = {"direct": "", "raw": raw[task]}
            for arm, slugs in (("single", [task]), ("stack", list(NOTES))):
                start = perf_counter()
                # Fixed, repo-authored experiment notes only. Never reads a user vault.
                stack = stack_frameworks_logic(cfg, slugs, include_unapproved=True)
                rules = stack["harmonized_heuristics"]
                if stack.get("harness_notes") or len(rules) != len(slugs):
                    raise ValueError(f"Invalid charter for {slugs}: {stack}")
                contexts[task][arm] = "\n".join(h["operational_rule"] for h in rules)
                costs[f"{task}_{arm}_s"] = perf_counter() - start
    return contexts, costs


def prompt_for(task, context):
    return (f"Reference material (may be empty):\n{context}\n\nDecision: {TASKS[task]}\n"
            "In at most 80 words give a recommendation, one downside and a concrete verification step. "
            "Distinguish assumptions from facts.")


def run(model, out, repeats):
    contexts, costs = prepare()
    out.mkdir(parents=True, exist_ok=False)
    drafts = {task: model.generate("Extract one reusable decision rule with its exception from this source. "
                                   "Use at most 50 words.\n" + source, LIMIT)
              for task, source in sources().items()}
    (out / "drafts.json").write_text(json.dumps(drafts, indent=2), encoding="utf-8")
    rng = random.Random(1701)
    jobs = [(t, a, i) for i in range(repeats) for t in TASKS for a in contexts[t]]
    rng.shuffle(jobs)
    records = []
    for task, arm, trial in jobs:
        prompt = prompt_for(task, contexts[task][arm])
        start = perf_counter()
        try:
            result = model.generate(prompt, LIMIT)
        except (RuntimeError, ValueError) as exc:
            result = dict(status=type(exc).__name__, seconds=perf_counter() - start, answer="")
        records.append(dict(task=task, arm=arm, trial=trial, prompt=prompt, **result))
    rng.shuffle(records)
    blind = []
    for i, row in enumerate(records):
        row["id"] = f"D{i+1:02}"
        blind.append({k: row[k] for k in ("id", "task", "answer", "status")})
    for name, data in [("blind", blind), ("run", dict(settings=model.info, limit=LIMIT,
                        repeats=repeats, preparation=costs, records=records))]:
        (out / f"{name}.json").write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("model", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--device", choices=["cpu", "cuda"], default="cpu")
    parser.add_argument("--repeats", type=int, choices=range(1, 11), default=2)
    args = parser.parse_args()
    run(LocalModel(args.model, args.device), args.out, args.repeats)
