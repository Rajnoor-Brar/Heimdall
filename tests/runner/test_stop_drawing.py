"""A run's stop reaches its drawing (round 42 P0.2): `stages.run_plot` and `run_stats` hand the pool the run's
`Stopper`, so a stop or a pause during a drawing ends it as it ends the points: the whole sets kept and stamped, the
others named in the stop's line and left unstamped, the stage halted."""

from __future__ import annotations

import shutil
from types import SimpleNamespace

import pytest

from draw import pool
from runner import events, measure, plot, plot_data, progress, runs_recorder, stages, statstable, stopping

from test_mpl_drawing import curve, histogram, page
from test_stages import FakePlanned
from test_stats_graph import SETS, numbered, stamps, three_sets


def stopped_after(monkeypatch, stopper: stopping.Stopper, jobs: int, pause: bool = False, whole: bool = False) -> None:
    """The pool's every pass sets `stopper` (a stop, or a pause) once `jobs` jobs are done, as a Ctrl-C or a `p` would;
    with `whole`, once the jobs of a stat set (`stats:<set>:…`) are all done and `jobs` with them."""
    real, done = pool.run, []

    def run(graph, **given):
        told = given.get("say_done")
        of = lambda i: i.split(":")[1]                                                       # noqa: E731

        def said(job, state):
            if told:
                told(job, state)
            if state == "done":
                done.append(job.id)
            some = not whole or any(all(i in done for i in graph.jobs if of(i) == of(d)) for d in done)
            if len(done) >= jobs and some:
                stopper.pausing = stopper.paused = True if pause else stopper.pausing
                stopper.requested = stopper.requested or not pause
        return real(graph, **{**given, "say_done": said})
    monkeypatch.setattr(pool, "run", run)


@pytest.fixture
def run_of(scratch, monkeypatch):
    """A Context for one Run (its document's stages listed by `listed`), with a real Stopper and Bus: (ctx, lines)."""
    monkeypatch.setattr(stages.tools_point, "run_dir", lambda errand, configuration: "A/E/R")
    monkeypatch.setattr(plot_data, "say_left", lambda doc, say: None)

    def make(errand, names):
        bus, lines = events.Bus(), []
        bus.subscribe(lambda event: lines.append(event["msg"]) if event.get("k") == "say" else None)
        planned = FakePlanned()
        planned.errand = planned.configuration = None
        ctx = stages.Context(planned, stopping.Stopper(), bus, runs_recorder.Tally(), names=frozenset(names))
        ctx.document = (errand, scratch / "doc" / "plot.toml", None, [])
        return ctx, lines
    return make


def two_page_sets(scratch) -> list:
    todo = []
    for set_ in ("A", "B"):
        (scratch / set_).mkdir()
        for i in range(3):
            made = page(scratch, f"{set_}/p{i}", [curve(histogram(scratch, f"{set_}{i}", [5.0, 3.0, 4.0, float(i)]))])
            made.set, made.root = set_, scratch / set_
            todo.append(made)
    return todo


def test_a_stop_during_the_plot_stage_ends_its_drawing(scratch, run_of, monkeypatch):
    """A stop after the 3rd page of two sets of three, at one worker: set A drawn whole, set B named in the stop's
    line and not drawn; the stage halted (code 6), and the run's walk ends there."""
    errand = SimpleNamespace(plot={"workers": 1})
    todo = two_page_sets(scratch)
    monkeypatch.setattr(plot, "listed", lambda doc, configuration, members, say, **_:
                        plot.Stage([plot._listed(doc, todo, "t", say)]))
    ctx, lines = run_of(errand, {"plot"})
    stopped_after(monkeypatch, ctx.stopper, 3)
    outcome = stages.run_plot(ctx)
    assert outcome.code == 6 and outcome.stage == "plot"
    assert (scratch / "A" / "p2.png").is_file() and not (scratch / "B" / "p0.png").exists()
    assert ctx.verdict == "stopped: half drawn, their folders cleared: A/E/R/B; heimdall plot A/E/R draws them again"
    assert ctx.verdict in lines


def test_a_stop_during_the_stats_stage_stamps_only_the_whole_sets(scratch, run_of, monkeypatch):
    drawer = statstable.summary()
    real = shutil.which
    monkeypatch.setattr(drawer.engine.shutil, "which", lambda tool: None if tool in ("pdflatex", "lualatex", "latexmk") else real(tool))
    errand, groups, outcomes = three_sets(scratch, ["png"])

    def listed(doc, configuration, members, say, **_):
        drawn, _ = measure._tables(errand, numbered(errand, groups, outcomes), say)
        return plot.Stage([drawn])
    monkeypatch.setattr(measure, "listed", listed)
    ctx, lines = run_of(errand, {"stats"})
    stopped_after(monkeypatch, ctx.stopper, 4, whole=True)    # a set's views among its jobs (round 44 P5.1)
    outcome = stages.run_stats(ctx)
    assert outcome.code == 6 and outcome.stage == "stats"
    whole = {s for s, stamped in stamps(scratch).items() if stamped}
    assert whole and whole != set(SETS)
    named = sorted(f"A/E/R/{s}" for s in set(SETS) - whole)
    assert ctx.verdict == f"stopped: half drawn, their folders cleared: {', '.join(named)}; heimdall u-res stats A/E/R draws them again"


def test_a_pause_during_the_plot_stage_leaves_it_to_run_again(scratch, run_of, monkeypatch):
    """A pause halts the stage as `halted` gives it: its verdict says the plot stage is not run, so a resume runs it."""
    errand = SimpleNamespace(plot={"workers": 1})
    todo = two_page_sets(scratch)
    monkeypatch.setattr(plot, "listed", lambda doc, configuration, members, say, **_:
                        plot.Stage([plot._listed(doc, todo, "t", say)]))
    ctx, lines = run_of(errand, {"plot"})
    stopped_after(monkeypatch, ctx.stopper, 3, pause=True)
    outcome = stages.run_plot(ctx)
    assert outcome.code == 6 and ctx.verdict.startswith("paused: ") and ctx.verdict.endswith("not run: plot")
    assert "plot: half drawn, their folders cleared: A/E/R/B; heimdall plot A/E/R draws them again" in lines


def test_a_bare_drawing_keeps_no_stop_of_its_own(scratch, monkeypatch):
    """`heimdall plot` and `stats` hand the pool no stop (Ctrl-C is theirs): on_document's default draws everything."""
    import inspect
    assert inspect.signature(stages.on_document).parameters["should_stop"].default is None
    assert inspect.signature(stages._drawn).parameters["should_stop"].default is None
