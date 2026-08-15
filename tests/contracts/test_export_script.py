import subprocess
import sys
from pathlib import Path


def test_export_script_runs_by_file_path():
    root = Path(__file__).resolve().parents[2]
    result = subprocess.run(
        [sys.executable, "scripts/export_openapi.py"],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "Error [" not in result.stderr
    assert (root / "artifacts" / "openapi-v1.json").exists()
