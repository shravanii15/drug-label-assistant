"""Runs the JavaScript search tests with Node's built-in test runner (nothing to install)."""
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js is not installed")
def test_search_js_passes():
    result = subprocess.run(["node", "--test", "tests/js/search.test.js"], cwd=ROOT, capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, result.stdout + result.stderr
