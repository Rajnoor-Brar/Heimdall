"""A files block's data (round 43 P5.1): your PDFs and PNGs, paths under the work dir, as one model.Images: the web page
shows each, the PDF sets each (a PDF's first page). A file not there is left out; none there, no block."""

from __future__ import annotations

from pathlib import Path

from ..model import Images


def fill(block, section, inputs):
    root = Path(inputs.root) if inputs.root is not None else Path.cwd()
    found = [root / f for f in block.files if (root / f).is_file()]
    if not found:
        return None
    shown = [(str(p), p.name, "", False) for p in found]
    printed = [(str(p), p.name, 1) for p in found if p.suffix.lower() in (".pdf", ".png", ".jpg", ".jpeg")]
    return Images(f"files-{block.id}", block.caption or "Files", shown, only="", printed=printed)
