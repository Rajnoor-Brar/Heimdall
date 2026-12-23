"""The task graph (round 61 P2e) against today's plans (tests/fixtures/plans.json): its units, shards with their
quorum, merges and stages are the recorded ones, and each chain task's argv the recorded argv."""

from __future__ import annotations

import json

import msgspec
import pytest

from golden import summary
from conftest import REPO, SCRATCH
from core.primitives import paths
from core.primitives.spec import TaskSpec, decode_spec, encode
from core.tools import graph, planning
from core.tools.request import RunRequest

RECORDED = json.loads((REPO / "tests" / "fixtures" / "plans.json").read_text(encoding="utf-8"))
PLANS = RECORDED["configurations"]
CONFIGURATIONS = sorted(k for k, v in PLANS.items() if "refusal" not in v)


def _graph(entry: str, **kw):
    name, key = entry.split("|")
    request = RunRequest(config=name, configuration=key, plan=True)
    paths.forget_work()
    planned = planning.build_plans(request, key)
    return planned, graph.build(planned, planning.stages_of(request, planned.configuration), aer="A/E/R", **kw)


def _argv(spec: TaskSpec, plan) -> list:
    """A spec's chain as the recorder writes a plan's groups: [[tag, argv]], paths as an identity writes them and
    the plan's own seed as {seed} (it follows the identity, so the programs' build)."""
    write = summary._text(paths.identity_texts(), str(SCRATCH), plan.seed)
    return [[[s.tag, [write(a) for a in s.argv]] for s in group] for group in spec.chain]


@pytest.mark.parametrize("entry", CONFIGURATIONS)
def test_the_graph_holds_the_recorded_units_shards_merges_and_stages(entry, work_built):
    kept = summary.mapped(PLANS[entry])          # each {out} where it is now (round 62 P5d)
    planned, built = _graph(entry)
    tasks = built.by_name()
    stages = set(kept["stages"])
    for stage in ("pre", "post"):
        if stage in stages and kept[stage] is not None:
            assert tasks[stage].stage == stage and tasks[stage].kind == "chain"
            assert _argv(tasks[stage].spec, getattr(planned, stage)) == kept[stage]["groups"], stage
        else:
            assert stage not in tasks
    for stage in ("stats", "plot", "report"):
        assert (stage in tasks) == (stage in stages), stage
    if "points" not in stages:
        return
    assert [r.point for r in built.points] == [u["name"] for u in kept["units"]]
    same_build = summary.build_digest(SCRATCH / "work") == RECORDED["build_digest"]
    for unit, row, plan in zip(kept["units"], built.points, planned.every):
        assert row.identity == unit["identity"] or not same_build, unit["name"]
        if "shards" not in unit:
            task = tasks[unit["name"]]
            assert (task.stage, task.shard, task.priority) == ("points", None, 0)
            assert _argv(task.spec, plan) == unit["groups"], unit["name"]
            continue
        assert (row.quorum, row.shards) == (unit["quorum"] or len(unit["shards"]), len(unit["shards"]))
        shards = [tasks[f"{unit['name']}/shards/{s['name'].rsplit('/', 1)[1]}"] for s in unit["shards"]]
        for task, shard, part in zip(shards, unit["shards"], plan.shards):
            assert (task.stage, task.point) == ("points", unit["name"])
            assert _argv(task.spec, part) == shard["groups"], shard["name"]
        merge = tasks[f"{unit['name']}/merge"]
        assert (merge.stage, merge.priority, merge.kind) == ("combine", graph.MERGE_PRIORITY, "chain")
        assert sorted(merge.needs) == sorted(t.name for t in shards) and set(merge.rules.values()) == {"quorum"}
        assert _argv(merge.spec, plan) == unit["groups"], unit["name"]
        tree = [m["tag"] for level in unit["tree"] for m in level["merges"]]
        assert set(tree) <= {s.tag for group in merge.spec.chain for s in group}


def test_kinds_places_and_order(work_built):
    entry = next(k for k in CONFIGURATIONS if PLANS[k]["post"] is not None)
    _, built = _graph(entry, overseer_cpus=2)
    for task in built.tasks:
        assert (task.kind == "internal") == (task.stage in {"stats", "plot", "report", "pack", "sync"})
        if task.point is None:
            assert task.place == ("overseer" if task.cores <= 1 else "stage"), task.name
        else:
            assert task.place == "foremen"
    names = [t.name for t in built.tasks]
    for task in built.tasks:                       # every need comes earlier: the graph is in order, and acyclic
        assert all(names.index(n) < names.index(task.name) for n in task.needs), task.name
    post = built.by_name()["post"]
    assert set(post.needs) >= {t.name for t in built.tasks if t.stage == "combine" or t.stage == "points" and not t.shard}


def test_a_later_stage_needs_a_points_merge_and_none_of_its_shards(work_built):
    """A spare is spared or cancelled, never done, and a shard may fail and be covered: what needed each of them never
    began (a real study's Runs, 2026-12-23)."""
    entry = next(k for k in CONFIGURATIONS if any("shards" in u for u in PLANS[k]["units"]))
    planned, _ = _graph(entry)
    built = graph.build(planned, {"points", "stats", "plot"}, aer="A/E/R", sync=True)
    shards = {t.name for t in built.tasks if t.shard}
    merges = {t.name for t in built.tasks if t.stage == "combine"}
    assert shards and merges
    for name in ("stats", "plot", "sync"):
        assert merges <= set(built.by_name()[name].needs) and not shards & set(built.by_name()[name].needs), name
    sync = built.by_name()["sync"]
    assert sync.rules == {n: "ended" for n in sync.needs} and not built.by_name()["stats"].rules


def test_a_direct_launch_runs_every_run_level_task_in_f00(work_built):
    entry = next(k for k in CONFIGURATIONS if PLANS[k]["post"] is not None)
    _, built = _graph(entry)
    assert {t.place for t in built.tasks if t.point is None} == {"overseer"}


def test_what_is_complete_gets_no_task(work_built):
    entry = next(k for k in CONFIGURATIONS if any("shards" in u for u in PLANS[k]["units"]))
    planned, everything = _graph(entry)
    first = planned.every[0]
    _, rest = _graph(entry, done=lambda plan: plan.point.name == first.point.name)
    assert not [t for t in rest.tasks if t.point == first.point.name]
    assert {r.point: r.state for r in rest.points}[first.point.name] == "complete"
    assert len(rest.tasks) < len(everything.tasks)
    shard = first.shards[0]
    _, part = _graph(entry, done=lambda plan: plan.point.name == shard.point.name)
    names = {t.name for t in part.tasks}
    assert f"{first.point.name}/merge" in names and f"{first.point.name}/shards/{shard.point.name.rsplit('/', 1)[1]}" not in names


def test_a_spec_round_trips_through_msgpack(work_built):
    _, built = _graph(CONFIGURATIONS[0])
    for task in built.tasks:
        assert decode_spec(encode(task.spec)) == task.spec
    with pytest.raises(msgspec.ValidationError):
        decode_spec(encode({"kind": "chain"}))


def test_the_overseers_cpus_default_is_run_tomls():
    from core.execution import initiator
    assert initiator.overseer_cpus({}) == 2
    assert initiator.overseer_cpus({"overseer": {"cpus": 6}}) == 6


def test_a_one_core_post_is_placed_by_the_overseers_cpus(work_built):
    """f00 has cpus − 1 slots (round 61's review, R3): at cpus = 1 every run-level task goes to a stage foreman."""
    entry = next(k for k in CONFIGURATIONS if PLANS[k]["post"] is not None)
    _, one = _graph(entry, overseer_cpus=1)
    _, four = _graph(entry, overseer_cpus=4)
    assert one.by_name()["post"].cores == 1
    assert one.by_name()["post"].place == "stage"
    assert {t.place for t in one.tasks if t.point is None} == {"stage"}
    assert four.by_name()["post"].place == "overseer"


def test_a_specs_progress_weights_are_the_configurations(work_built):
    """P8a: a chain spec's task weights are `[errand.task_weights]` as shares, its group weights each group's first
    tool's in `[errand.chain_weights]`, else 0 for a flash_fast tool and 1 for another (04)."""
    planned, built = _graph(CONFIGURATIONS[0])
    conf = planned.configuration
    assert conf.task_weights == {"prep": 0.05, "compute": 0.90, "wrap": 0.05} and conf.chain_weights == {}
    for task in built.tasks:
        if task.kind == "chain":
            assert task.spec.weights == graph.task_weights(conf.task_weights)
            assert task.spec.group_weights == [0.0 if g[0].flash_fast else 1.0 for g in task.spec.chain]
    first = msgspec.structs.replace(built.tasks[0].spec.chain[0][0], tag="pythia", flash_fast=False)
    assert graph.group_weight(first, {"pythia": 3}) == 3.0
    assert graph.group_weight(msgspec.structs.replace(first, flash_fast=True), {}) == 0.0
    assert graph.task_weights({"prep": 1, "compute": 2, "wrap": 1}) == graph.Weights(prep=0.25, compute=0.5, wrap=0.25)


def test_sync_is_a_separate_stage_after_all_late_stages(work_built):
    planned, _ = _graph(CONFIGURATIONS[0])
    built = graph.build(planned, {"points", "stats", "plot", "report"}, aer="Demo/E/R", sync=True)
    sync = built.by_name()["sync"]
    assert sync.kind == "internal" and sync.place == "stage"
    assert {"stats", "plot", "report"} <= set(sync.needs)
    assert sync.spec.argv == ["heimdall", "stage", "sync", "Demo/E/R"]
