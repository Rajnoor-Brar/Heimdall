"""Run logging (V195): what a run saves is clean text, what Sherpa says mid-line is read, a stall says
where it stopped, and the views keep a message's own brackets."""

from __future__ import annotations

import re



from core.cli import commands as cli
from core.execution import point as execute
from core.primitives import hepfiles
from core.tools import planning as session_plan
from core.tools import tools_check
from core.primitives.textlog import clean, clean_text

from helpers import plans



# ── clean text ─────────────────────────────────────────────────────────────────────────────────────────

def test_captured_output_is_cleaned_line_by_line():
    assert clean("\x1b[33m\x1b[1mWARNING\x1b[0m: x\x08") == "WARNING: x"
    assert clean_text("50%\r100%\r\nnext\x1b[0m\n") == "100%\nnext\n"


# ── what Sherpa says ───────────────────────────────────────────────────────────────────────────────────

# ── a stall ────────────────────────────────────────────────────────────────────────────────────────────

# ── the views and the title ────────────────────────────────────────────────────────────────────────────

# ── where a rendered card's lines come from ────────────────────────────────────────────────────────────

def test_a_rendered_card_says_who_set_each_key():
    p = plans("Demo/sherpa", "pdf")[0]
    shown = {line.split(":", 1)[0].strip(): line.rsplit("←", 1)[-1].strip()
             for line in tools_check.card_view(p, "sherpa")[1:] if "←" in line and re.match(r"  [A-Z_]+:", line)}
    assert shown["PDF_SET"].startswith("[quantities.pdf] = ")
    assert shown["MPI_PDF_SET"].startswith("PDF_SET's ([quantities.pdf] = ")
    assert shown["EVENTS"] == "built-in events"
    assert shown["RANDOM_SEED"] == "the plan"
    assert "the base card" in shown.values()


# ── an analysis that filled nothing ────────────────────────────────────────────────────────────────────

HISTO = """BEGIN YODA_HISTO1D_V3 /RAW/A/{name}
Path: /RAW/A/{name}
Type: Histo1D
---
Edges(A1): [0.000000e+00, 1.000000e+00]
# sumW       	sumW2        	sumW(A1)     	sumW2(A1)    	numEntries
0.000000e+00 	0.000000e+00 	0.000000e+00 	0.000000e+00 	0.000000e+00
{w} 	{w} 	{w} 	{w} 	{w}
0.000000e+00 	0.000000e+00 	0.000000e+00 	0.000000e+00 	0.000000e+00
END YODA_HISTO1D_V3
"""
COUNTER = """BEGIN YODA_COUNTER_V3 /RAW/_EVTCOUNT
Path: /RAW/_EVTCOUNT
Type: Counter
---
# sumW       	sumW2        	numEntries
1.000000e+04 	1.000000e+04 	1.000000e+04
END YODA_COUNTER_V3
"""


def test_the_histograms_with_entries_are_counted(scratch):
    path = scratch / "a.yoda"
    path.write_text(HISTO.format(name="d01", w="0.0") + HISTO.format(name="d02", w="3.0") + COUNTER, encoding="utf-8")
    assert hepfiles.filled(path) == (1, 2)                      # the counter is not a histogram
    assert hepfiles.filled(scratch / "missing.yoda") is None


def test_a_rivet_that_filled_nothing_says_so():
    p = plans("Demo/jets")[0]
    rivet = next(s for s in p.rendered.values() if s.folder.name == "rivet")
    final = next(f for f, _ in rivet.products if f.suffix == ".yoda")
    final.parent.mkdir(parents=True, exist_ok=True)
    final.write_text(HISTO.format(name="d01", w="0.0") + COUNTER, encoding="utf-8")
    try:
        assert execute.empty_analyses([rivet]) == [(rivet.tag, f"no histogram filled (0 of 1) in {final.name}: "
                                                               "every event was vetoed")]     # a warning (V200)
        final.write_text(HISTO.format(name="d01", w="2.0") + COUNTER, encoding="utf-8")
        assert execute.empty_analyses([rivet]) == []
    finally:
        final.unlink()


def test_the_plan_counts_totalitys_own_pages(capsys, monkeypatch):
    """Its batches (sweep_sets.set_batches), never plot_points' fallback, which once hid a stale name."""

    def fallback(*_, **__):
        raise AssertionError("the count fell back to sweep.pages")
    monkeypatch.setattr(session_plan.sweep, "pages", fallback)
    assert cli.main(["run", "Demo/sherpa", "pdf", "--plan"]) == 0
    assert re.search(r"plot: 1 page\(s\) per object in totality", capsys.readouterr().out)
