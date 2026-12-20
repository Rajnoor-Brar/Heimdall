"""The plot stage's failure logs (V204): a failure's output, cleaned and digested, in records/<run>/logs/plot/;
nothing written when no drawing is under way (heimdall u-res overlay FILE). Since round 24 no program is run, so nothing in
the stage writes one (Implementation_Issues)."""

from __future__ import annotations


import pytest


from plots import plot_data
from core.ui.printers import plan as session_plan
from core.tools.request import RunRequest


@pytest.fixture
def logs(scratch):
    """A drawing under way, its log folder in the scratch."""
    folder = scratch / "records" / "logs" / "plot"
    token = plot_data._LOGS.set(folder)
    yield folder
    plot_data._LOGS.reset(token)


def test_no_drawing_under_way_no_log(scratch):
    assert plot_data.failure_log("x", "text", {}) is None


def test_a_failure_log_is_cleaned_and_digested_in_the_drawings_folder(logs):
    log = plot_data.failure_log("spectra", "\x1b[31mloading\x1b[0m pages\nError in <x>: bad\n", {"tag": "t", "exit": 1})
    assert log == logs / "spectra.log"
    text = log.read_text(encoding="utf-8")
    assert text.startswith("# tag t · exit 1 · ") and "\x1b" not in text and "Error in <x>: bad" in text


