"""stats/chain.py (round 42 P4, S-10 to S-13): the ranking as a chain of registry means over a stat set's cube,
held to today's ranking (tests/runner/legacy_ranking.py, frozen at P3's end) to the last bit."""

from __future__ import annotations

import re
from pathlib import Path

import legacy_ranking

FRAMEWORK = Path(__file__).resolve().parents[2] / "framework"


def test_legacy_imports_and_the_framework_never_imports_it():
    """P4.1: the frozen ranking loads with the live registry, and no framework file names it."""
    assert callable(legacy_ranking.rank) and callable(legacy_ranking.settings_of)
    named = [str(p.relative_to(FRAMEWORK)) for p in FRAMEWORK.rglob("*.py")
             if re.search(r"\blegacy_ranking\b", p.read_text(encoding="utf-8"))]
    assert not named, named

