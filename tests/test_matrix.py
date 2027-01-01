import json
from pathlib import Path
import subprocess
import sys

from tools.benchmark_matrix import generate_markdown


def test_default_is_offline_and_checks_all_workflows(tmp_path):
    script = Path(__file__).resolve().parents[1] / "tools/benchmark_matrix.py"
    result = subprocess.run([sys.executable, str(script)], cwd=tmp_path, capture_output=True,
                            timeout=20, text=True, check=True)
    assert "5 fixture schemas. No provider calls." in result.stdout
    assert not list(tmp_path.iterdir())


def test_historical_failures_count_and_no_single_run_percentiles():
    root = Path(__file__).resolve().parents[1]
    data = json.loads((root / "docs/benchmark-matrix.json").read_text(encoding="utf-8"))
    summary = generate_markdown(data).split("## Attempts by configuration")[1]
    assert summary.count("| 0/1 | N/A | N/A | N/A |") == 2
    assert summary.count("| 1/1 | N/A | N/A | N/A |") == 6
