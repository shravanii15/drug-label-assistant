import json
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

SCRIPT = "const A=require('./app/site/art.js');console.log(JSON.stringify(A.names.map(n=>[n,A.svg(n,48)])))"


def test_every_illustration_is_valid_svg():
    try:
        out = subprocess.run(["node", "-e", SCRIPT], capture_output=True, text=True, timeout=30, cwd=Path(__file__).parent.parent)
    except FileNotFoundError:
        pytest.skip("node is not installed")
    assert out.returncode == 0, out.stderr
    items = json.loads(out.stdout)
    assert {n for n, _ in items} == {"bottle", "use", "dose", "avoid", "mix"}
    for name, svg in items:
        root = ET.fromstring(svg)
        assert root.tag.endswith("svg") and len(list(root)) > 0, name
