"""Offline first-use exercise. Never invoke a provider or open the configured user vault."""
import argparse
import json
from pathlib import Path

from noetic.evals.extractors import RuleBasedExtractor
from noetic.evals.run_evals import HELDOUT_PATH
from noetic.knowledge import notes
from noetic.knowledge.config import Config
from noetic.knowledge.stack import parse_framework_note, stack_frameworks_logic
from noetic.orchestration.run import Run

SLUG = "circuit-breaker"
SOURCE = next(c["source_text"] for c in json.loads(HELDOUT_PATH.read_text(encoding="utf-8"))
              if c["id"] == "HELD-002")


def exercise(folder, action):
    if action == "start":
        folder.mkdir(parents=True, exist_ok=False)
        (folder / "source.txt").write_text(SOURCE, encoding="utf-8")
    if (folder / "source.txt").read_text(encoding="utf-8") != SOURCE:
        raise ValueError("Source changed. Start in a new folder.")
    cfg = Config(folder, {})
    note = cfg.frameworks / (SLUG + ".md")
    if action == "reuse":
        charter = stack_frameworks_logic(cfg, [SLUG])
        if "error" in charter:
            raise ValueError(charter["error"])
        print("Saved rule:", charter["harmonized_heuristics"][0]["operational_rule"])
        return
    if action == "start":
        run = Run(cfg, "exercise", {})
        (folder / "run-id").write_text(run.id, encoding="utf-8")
    else:
        run_id = (folder / "run-id").read_text(encoding="utf-8")
        if Path(run_id).name != run_id or "-exercise-" not in run_id:
            raise ValueError("Invalid exercise ID")
        if not note.exists() or notes.status_of(note) != "pending_review":
            raise ValueError("Expected a pending exercise note. For approved notes use reuse.")
        run = Run(cfg, "exercise", {}, run_id=run_id)
    print("Run", run.id)
    print(SOURCE)
    data = run.step("extract", lambda: RuleBasedExtractor()(SOURCE), cache_key=SOURCE)

    def save():
        text = (notes.frontmatter(cfg, "rule-based", run.id, "framework").split("> [!NOTE]")[0]
                + "> [!NOTE] Offline exercise. Review the rule against source.txt.\n\n"
                + "# Framework: Circuit breaker\n\n## Core Idea\n" + SOURCE
                + "\n\n- **When in remote calls** → Prioritize **fast failure** over "
                + "_waiting for timeouts_ because a dependency may be unhealthy. "
                + "(Rule: " + data["mental_moves"][0] + ") [Tier 2]\n")
        return run.output(notes.write(note, text))

    print("Saved", run.step("write", save))
    print("Framework files:", len(list(cfg.frameworks.glob("*.md"))))
    if action == "start":
        print("Stop here. Inspect the saved note and restore the missing recovery step.")
        return
    reviewed = note.read_text(encoding="utf-8")
    rule = reviewed.split("(Rule: ", 1)[-1].split(") [Tier", 1)[0]
    parsed = parse_framework_note(note, text=reviewed)
    rules = [h["operational_rule"] for h in parsed["directional_heuristics"]]
    if rules != [rule]:
        raise ValueError("Keep the original rule formatting.")
    print("Review:", rule)
    if "probe" not in rule.lower() or rule == data["mental_moves"][0]:
        raise ValueError("Explain the probe in the rule before approval.")
    if input("Approve the edited exercise note? Type approve: ") != "approve":
        print("Still pending review")
        return
    notes.set_status(note, "approved", reviewed_text=reviewed)
    run.finish("approved")
    print("Approved", SLUG)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["start", "resume", "reuse"])
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    exercise(args.folder, args.action)
