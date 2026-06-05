#!/usr/bin/env python3
"""Convert specified PDFs in the workspace to Markdown using the local MarkItDown package.
Writes outputs to ./outputs/<basename>.md
"""
import sys
from pathlib import Path

# Ensure local package is importable
repo_root = Path(__file__).resolve().parent.parent
pkg_src = repo_root / "packages" / "markitdown" / "src"
if str(pkg_src) not in sys.path:
    sys.path.insert(0, str(pkg_src))

try:
    from markitdown import MarkItDown
except Exception as e:
    print("ERROR: could not import markitdown package from", pkg_src)
    raise

INPUT_FILES = [
    repo_root / "REDCapTechnicalOverview.pdf",
    repo_root / "REDCap_IT_Requirements_Brief.pdf",
]

out_dir = repo_root / "outputs"
out_dir.mkdir(exist_ok=True)

md = MarkItDown()

for path in INPUT_FILES:
    if not path.exists():
        print(f"SKIP: input file not found: {path}")
        continue
    try:
        print(f"Converting: {path}")
        result = md.convert(str(path))
        out_path = out_dir / (path.stem + ".md")
        out_path.write_text(result.text_content, encoding="utf-8")
        print(f"WROTE: {out_path}")
    except Exception as e:
        print(f"ERROR converting {path}: {e}")
        raise

print("Done.")
