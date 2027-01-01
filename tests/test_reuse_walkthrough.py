import json
from pathlib import Path
import subprocess
import sys


def test_first_use_across_processes(tmp_path):
    vault = tmp_path / "disposable"

    def run(action, stdin="", success=True):
        result = subprocess.run([sys.executable, "-X", "utf8", "demo/reuse.py", action, str(vault)],
                                cwd=Path(__file__).resolve().parents[1], input=stdin,
                                capture_output=True, encoding="utf-8", timeout=30)
        assert (result.returncode == 0) == success, result.stderr
        return result.stdout

    run("start")
    run("reuse", success=False)
    run("resume", "approve\n", success=False)
    note = vault / "frameworks/circuit-breaker.md"
    old = note.read_text(encoding="utf-8")
    note.write_text(old.replace("timeouts.)", "timeouts. After cool-down, send a probe.)"), encoding="utf-8")
    run("resume", "no\n")
    run("reuse", success=False)
    assert run("resume", "approve\n").count("(cached)") == 2
    assert "send a probe" in run("reuse")
    assert list(note.parent.glob("*.md")) == [note]
    history, = (vault / ".noetic/runs").glob("*.json")
    assert json.loads(history.read_text(encoding="utf-8"))["status"] == "approved"
    note.write_text(note.read_text(encoding="utf-8") + "edited", encoding="utf-8")
    run("reuse", success=False)


def test_edit_during_approval_leaves_unseen_revision_pending(tmp_path):
    import pytest
    from noetic.knowledge.notes import set_status, status_of
    folder = tmp_path / "exercise"
    subprocess.run([sys.executable, "-X", "utf8", "demo/reuse.py", "start", str(folder)],
                   cwd=Path(__file__).resolve().parents[1], check=True, timeout=30)
    note = folder / "frameworks/circuit-breaker.md"
    reviewed = note.read_text(encoding="utf-8")
    replacement = reviewed.replace("fail fast", "restore traffic immediately")
    note.write_text(replacement, encoding="utf-8")
    with pytest.raises(ValueError, match="changed during review"):
        set_status(note, "approved", reviewed_text=reviewed)
    assert status_of(note) == "pending_review"
    assert note.read_text(encoding="utf-8") == replacement
