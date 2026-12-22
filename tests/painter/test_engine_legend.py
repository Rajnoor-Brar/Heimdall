"""The engine's `auto` legend place (round 23 P1.6), as Transform.hh `autoLegend`: every golden's; `best` is
matplotlib's own (Q7), so the engine says "best"."""

from __future__ import annotations

import pytest

from paint_goldens import answers, page_of
from painter.engine import load, page

DRAWN = {n: g for n, g in answers().items() if "error" not in (g["ranges"] or {}) and not (g["ranges"] or {}).get("heatmap")}


@pytest.mark.parametrize("name", sorted(n for n, g in DRAWN.items() if g["style"].get("legend", {}).get("position", "auto") == "auto"))
def test_auto_is_paints_place(name):
    assert page.numbers(page_of(DRAWN[name]), load.Reader()).legend == DRAWN[name]["ranges"]["legend"]


@pytest.mark.parametrize("name", sorted(n for n, g in DRAWN.items() if g["style"].get("legend", {}).get("position") == "best"))
def test_best_is_left_to_matplotlib(name):
    assert page.numbers(page_of(DRAWN[name]), load.Reader()).legend == "best"
