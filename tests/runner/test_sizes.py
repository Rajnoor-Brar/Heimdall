"""A file is one job (round 11's cut rule, doc:runner).

Each `.py` file under framework/ holds at most 800 lines, or its module docstring opens "One job:" and says the job, or
it is in `LEFT` with the reason its cut is blocked.
"""

from __future__ import annotations

import ast
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
LINES = 800

#: A file over LINES whose cut is blocked → why. Each is a decision; a new entry is the developer's.
LEFT = {
    "framework/plot/figures/bars.py": "a plugin loaded by its path (plugins.load, statstable's CODE_FILES), not imported: "
                                      "a cut would be a second plugin file, and its tests reach its private names",
}


def oversized(root: Path = REPO) -> list[str]:
    """Each file of root's framework/ over LINES lines whose docstring does not open "One job:", and not in LEFT."""
    out = []
    for path in sorted((root / "framework").rglob("*.py")):
        if "__pycache__" in path.parts:
            continue
        text = path.read_text(encoding="utf-8")
        if text.count("\n") <= LINES:
            continue
        name = path.relative_to(root).as_posix()
        doc = ast.get_docstring(ast.parse(text)) or ""
        if not doc.startswith("One job:") and name not in LEFT:
            out.append(f"{name} ({text.count(chr(10))} lines)")
    return out


def test_each_file_is_one_job():
    assert oversized() == []


def test_left_names_only_files_still_over():
    """An entry of LEFT whose file is gone or back under LINES is stale."""
    for name in LEFT:
        path = REPO / name
        assert path.is_file() and path.read_text(encoding="utf-8").count("\n") > LINES, name
