"""Pack the small amount of code and the inputs file the Colab notebook needs into one zip.

The zip holds only the project's Python code (rag, ingest, tools) and data/cards/colab_inputs.jsonl,
which is public openFDA label text plus the questions. No secrets, no warehouse, no .env.

Run from the project root:  python -m tools.make_colab_bundle
"""
from __future__ import annotations

import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INPUTS = ROOT / "data" / "cards" / "colab_inputs.jsonl"
OUT = ROOT / "data" / "cards" / "colab_bundle.zip"
PACKAGES = ("rag", "ingest", "tools")


def build(out: Path = OUT, inputs: Path = INPUTS) -> list[str]:
    names = []
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for pkg in PACKAGES:
            for f in sorted((ROOT / pkg).glob("*.py")):
                z.write(f, f"{pkg}/{f.name}")
                names.append(f"{pkg}/{f.name}")
        z.write(inputs, "inputs.jsonl")
        names.append("inputs.jsonl")
    return names


if __name__ == "__main__":
    import sys
    names = build(inputs=Path(sys.argv[1]) if len(sys.argv) > 1 else INPUTS)
    print(f"{len(names)} files, {OUT.stat().st_size / 1e6:.2f} MB -> {OUT}")
