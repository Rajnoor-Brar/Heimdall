"""The plot stage's failure logs (V204): a failure's output, cleaned and digested, in records/<run>/logs/plot/;
nothing written when no drawing is under way (heimdall u-res overlay FILE). Since round 24 no program is run, so nothing in
the stage writes one (Implementation_Issues)."""

from __future__ import annotations


import pytest


from plots import plot_data
from core.tools import planning as session_plan
from core.offices import clean as house_clean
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


def test_a_drawings_logs_are_its_records_and_clean_keeps_them(scratch, monkeypatch):
    for var, name in (("HEIMDALL_RECORDS", "records"), ("HEIMDALL_CACHE", "cache"), ("HEIMDALL_RESULTS", "results")):
        monkeypatch.setenv(var, str(scratch / name))
    p = session_plan.build_plans(RunRequest(config="Demo/jets"), "single")
    assert plot_data.logs_of(p.every) == p.every[0].folders.drawing_logs and plot_data.logs_of([]) is None
    assert "plot" in house_clean.KEEP_NAMES
