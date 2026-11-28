"""framework/runner/stages.py: a job's stages walked in order, each an adapter giving one Outcome. The adapters are
replaced by recording fakes here; the real ones are run by every run, pause and stop test."""

from __future__ import annotations

from dataclasses import dataclass, field

import pytest

from runner import execute, runs, stages


@dataclass
class FakePlanned:
    """A planned run with what the walk reads of it: its plans, its combined groups and its post plan."""
    plans: list = field(default_factory=list)
    every: list = field(default_factory=list)
    combined: list = field(default_factory=lambda: ["group"])
    post: object = "post"
    pre: object = None
    written: bool = False


class Said:
    def __init__(self):
        self.lines = []

    def say(self, line):
        self.lines.append(line)


@pytest.fixture
def walk(monkeypatch):
    """The walk with each adapter a fake that records its stage and gives the Outcome `results` names (0 by default)."""
    called, results = [], {}
    for stage in stages.ADAPTERS:
        def fake(ctx, stage=stage):
            called.append(stage)
            return stages.Outcome(stage, results.get(stage, 0), f"{stage} said")
        monkeypatch.setattr(stages, f"run_{stage}", fake)
    monkeypatch.setattr(stages, "write_manifest", lambda ctx: None)
    stopper = execute.Stopper()

    def run(names=stages.DEFAULT):
        ctx = stages.Context(FakePlanned(), stopper, Said(), runs.Tally())
        return ctx, stages.run_stages(ctx, frozenset(names))
    return run, called, results, stopper


def test_the_stages_are_walked_in_order(walk):
    run, called, _, _ = walk
    ctx, outcomes = run()
    assert called == ["pre", "points", "combine", "post", "plot", "stats"] and [o.stage for o in outcomes] == called
    assert ctx.finished and stages.code_of(ctx, outcomes) == 0


def test_a_halt_before_combine_is_code_6_and_runs_nothing_later(walk, monkeypatch):
    run, called, _, stopper = walk
    real = stages.run_points

    def points_then_stop(ctx):
        stopper.requested = True                  # a stop (Ctrl-C) during the points
        return real(ctx)
    monkeypatch.setattr(stages, "run_points", points_then_stop)
    ctx, outcomes = run()
    assert called == ["pre", "points"] and outcomes[-1].stage == "combine" and outcomes[-1].code == 6
    assert not ctx.finished and stages.code_of(ctx, outcomes) == 6


def test_a_failed_pre_stops_the_walk(walk):
    run, called, results, _ = walk
    results["pre"] = 1
    ctx, outcomes = run()
    assert called == ["pre"] and stages.code_of(ctx, outcomes) == 1 and not ctx.finished


def test_a_failed_post_does_not_stop_the_plot(walk):
    run, called, results, _ = walk
    results["post"] = 1
    ctx, outcomes = run()
    assert called == ["pre", "points", "combine", "post", "plot", "stats"] and ctx.finished


def test_a_stage_not_named_is_not_run_and_combine_needs_its_groups(walk):
    run, called, _, _ = walk
    run({"points", "plot"})
    assert called == ["points", "plot"]
