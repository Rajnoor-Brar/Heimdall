"""Progress (round 62 P8a; design 31 · 04), its worked examples as cases: 50.0 % at 500 of 1,000 under the defaults;
spares beyond the quorum add nothing; a configuration without `pre` renormalises; `pack` and `sync` weigh 0; the
method names the weights used after renormalising."""

from __future__ import annotations

import pytest

from core.logging.progress import (Fraction, Group, Unit, compute_fraction, point_progress, run_progress,
                                   stage_fraction, task_progress)
from core.primitives.spec import Weights

STAGES = {"pre": 0.05, "points": 0.85, "combine": 0.03, "post": 0.03, "stats": 0.02, "plot": 0.02, "report": 0.0,
          "pack": 0.0, "sync": 0.0}
#: 04's two-group chain: pythia and rivet together, then yoda2root (flash_fast, weight 0)
CHAIN = [1.0, 0.0]


def _at(x: int, rivet: int | None = None) -> list[Group]:
    return [Group(("pythia", "rivet"), counts=((x, 1000), (x if rivet is None else rivet, 1000))), Group(("yoda2root",))]


def test_half_the_events_under_the_defaults_is_half():
    compute = compute_fraction(_at(500), CHAIN)
    assert compute.value == 0.5
    task = task_progress("compute", Weights(), compute)
    assert task.value == pytest.approx(0.5, abs=1e-15)
    assert task.method.startswith("compute; task .05/.9/.05; chain pythia+rivet 1, yoda2root 0")


def test_a_group_reads_its_slowest_counted_tool_and_an_uncounted_one_waits():
    assert compute_fraction(_at(800, rivet=300), CHAIN).value == 0.3
    uncounted = [Group(("a",), counts=((5, None),)), Group(("b",), counts=((1, 2),))]
    assert compute_fraction(uncounted, [1, 1]).value == 0.25
    ended = [Group(("a",), ended=True), Group(("b",), counts=((1, 4),))]
    assert compute_fraction(ended, [1, 3]).value == pytest.approx((1 + 3 * 0.25) / 4)
    assert compute_fraction([Group(("a",), counts=((9, 4),))], [1]).value == 1.0      # clamped


def test_every_chain_weight_zero_counts_the_groups_equally():
    equal = compute_fraction([Group(("a",), ended=True), Group(("b",))], [0, 0])
    assert equal.value == 0.5 and "every weight 0: equal" in equal.method


@pytest.mark.parametrize("phase, value", [("queued", 0), ("leased", 0), ("prep", 0.025), ("wrap", 0.95),
                                          ("committing", 0.95), ("done", 1)])
def test_each_phase(phase, value):
    assert task_progress(phase).value == pytest.approx(value)


def test_spares_beyond_the_quorum_add_nothing():
    two = point_progress([0.5, 0.5], 2)
    assert point_progress([0.5, 0.5, 0.1, 0.0], 2).value == two.value == 0.5
    assert "2 spare add nothing" in point_progress([0.5, 0.5, 0.1, 0.0], 2).method
    assert point_progress([1, 1, 0.9], 2).value == 1.0
    assert point_progress([0.2, 0.1], 2, merged=True).value == 1.0


def test_a_stage_weighs_by_events_and_leaves_out_what_will_not_be_done():
    units = [Unit(1000, 1.0, "done"), Unit(3000, 0.5), Unit(5000, 0.0, "failed"), Unit(0, 0.0, "spared")]
    stage = stage_fraction(units)
    assert stage.value == pytest.approx((1000 + 1500) / 4000)
    assert "2 failed, spared or cancelled left out" in stage.method
    assert stage_fraction([Unit(0, 1.0, "done"), Unit(0, 0.0)]).value == 0.5        # no events: 1 each


def test_a_configuration_without_pre_renormalises():
    stages = {s: Fraction(value=1.0 if s == "points" else 0.0, method="") for s in ("points", "combine", "post")}
    run = run_progress(stages, STAGES)
    assert run.value == pytest.approx(0.85 / 0.91)
    assert run.method == "events-weighted; stages points .934 combine .033 post .033 (pre, stats, plot not run)"


def test_pack_and_sync_weigh_zero():
    stages = {"points": Fraction(value=1.0, method=""), "pack": Fraction(value=0.0, method=""),
              "sync": Fraction(value=0.0, method="")}
    run = run_progress(stages, STAGES)
    assert run.value == 1.0 and "(pack, sync weigh 0)" in run.method


def test_the_method_names_the_weights_used():
    stages = {"pre": Fraction(value=1.0, method=""), "points": Fraction(value=0.5, method="")}
    run = run_progress(stages, STAGES, task=Weights(), chain="pythia+rivet 1, yoda2root 0")
    assert run.value == pytest.approx((0.05 + 0.85 * 0.5) / 0.90)
    assert run.method == ("events-weighted; stages pre .056 points .944 (combine, post, stats, plot not run); "
                          "task .05/.9/.05; chain pythia+rivet 1, yoda2root 0")
