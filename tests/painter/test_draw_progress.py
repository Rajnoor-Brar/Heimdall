"""The `draw` row (round 41 P2.3, W2): a pass's jobs counted on one step, its note by kind; no `plot (mpl)` step left."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from painter.draw import pool
from painter.draw.graph import Call, Graph, Job
from plots import plot
from plots import progress

from test_mpl_drawing import curve, histogram, page


class Bus:
    def __init__(self):
        self.events, self.lines = [], []

    def emit(self, of, name, event):
        self.events.append(event)

    def say(self, text):
        self.lines.append(text)


def test_a_pass_counts_the_draw_step_to_its_total_with_its_kinds(scratch):
    todo = []
    (scratch / "s").mkdir()
    for i in range(4):
        made = page(scratch, f"s/p{i}", [curve(histogram(scratch, f"h{i}", [5.0, 3.0, 4.0, 2.0 + i]))])
        made.set, made.root = "s", scratch / "s"
        todo.append(made)
    bad = todo[-1]
    bad.style = {**bad.style, "output": {**bad.style["output"], "font": object()}}      # nothing mpl can set
    bus = Bus()
    say = progress.Reporter(bus=bus, of="A/E/R")
    assert plot._draw(SimpleNamespace(plot={"workers": 1}), todo, "t", say) == 1
    steps = [e for e in bus.events if e.get("k") == "step" and e.get("name")]
    assert {e["name"] for e in steps} == {"draw"}
    started = next(e for e in steps if e["state"] == "started")
    assert (started["total"], started["unit"]) == (4, "page")
    counted = [e for e in steps if e["state"] == "counted"]
    assert [e["done"] for e in counted] == [1, 2, 3, 4]
    assert counted[-1]["extra"]["note"] == "pages 3/4 · 1 failed"
    assert any(e["state"] == "ended" for e in steps)


def test_kinds_names_each_kind_and_what_failed():
    assert progress.kinds({"page": 212, "bar": 31}, {"page": 340, "bar": 48, "view": 6, "summary": 3}, 4) == \
        "pages 212/340 · bars 31/48 · views 0/6 · summaries 0/3 · 4 failed"
    assert progress.kinds({"page": 2}, {"page": 2}) == "pages 2/2"


@pytest.mark.parametrize("workers", [1, 2])
def test_a_job_of_many_pages_counts_each_as_it_is_drawn(scratch, workers):
    """A view's pages are one job: with the job alone counted, a stage of one view says nothing until its end."""
    jobs = [Job("v", "py", Call("draw_jobs", "paged", (5, 0.3)), writes=(scratch / "v",), label="view", pages=5),
            Job("s", "py", Call("draw_jobs", "content", ("x",)), writes=(scratch / "s",), label="summary", needs=("v",))]
    bus = Bus()
    said = progress.Drawn(progress.Reporter(bus=bus), jobs)
    assert not pool.run(Graph(jobs), workers=workers, say_done=said).failed
    done = [e["done"] for e in bus.events]
    assert done == sorted(done) and done[-1] == 6
    assert len({d for d in done if 0 < d < 5}) >= 3        # most pages said before the view's end
    assert bus.events[-1]["extra"]["note"] == "views 1/1 · summaries 1/1"
