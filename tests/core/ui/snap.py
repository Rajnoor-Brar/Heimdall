"""Our own snapshot helper (round 63 Q1 a): an app rendered under `run_test` at a size, exported as SVG, compared
with the one kept in `tests/core/ui/snapshots/<name>.svg`. `HEIMDALL_WRITE_SNAPSHOTS=1` writes them from the code;
a person reads them before they are committed. (pytest-textual-snapshot pins pytest below 9; the base has 9.1.)"""

from __future__ import annotations

import difflib
import os
import re
from pathlib import Path

import pytest

SNAPSHOTS = Path(__file__).parent / "snapshots"


@pytest.fixture(autouse=True)
def color_mode(monkeypatch):
    """Saved snapshots have a fixed color mode; monochrome regressions opt in explicitly."""
    monkeypatch.delenv("NO_COLOR", raising=False)


async def svg_of(app, size: tuple[int, int], *, before=None) -> str:
    async with app.run_test(size=size) as pilot:
        await pilot.pause()
        if before is not None:
            await before(pilot)
            await pilot.pause()
        return app.export_screenshot(title=app.TITLE)


def compare(name: str, svg: str) -> None:
    path = SNAPSHOTS / f"{name}.svg"
    if os.environ.get("HEIMDALL_WRITE_SNAPSHOTS") == "1":
        SNAPSHOTS.mkdir(parents=True, exist_ok=True)
        path.write_text(svg, encoding="utf-8")
    assert path.is_file(), f"no snapshot {path.name}: HEIMDALL_WRITE_SNAPSHOTS=1 writes it"
    kept = path.read_text(encoding="utf-8")
    # Rich hashes raw segments for this namespace, before callers mask scratch paths. It is not a visual.
    namespace = r'(?<=[#".])terminal-\d+(?=-)'
    svg, kept = (re.sub(namespace, "terminal", text) for text in (svg, kept))
    if svg != kept:
        diff = "\n".join(list(difflib.unified_diff(kept.splitlines(), svg.splitlines(), lineterm=""))[:40])
        raise AssertionError(f"{name} differs from its snapshot:\n{diff}")
