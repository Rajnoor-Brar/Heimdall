"""Views of merged points (design 22 P5, round 46 P6): a Run's record read as merged points with their shards, an old
Run's combined groups read as before; the plot document's shards and its stacked quantities, `@events` said per
component under stack; a set's `<point>/<shard>` naming one shard. The Runs are written in the test's scratch, as the
runner writes them; no generator runs (tests/integration/test_gates_combine.py draws a real one)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from runner import config, paths, plot_data, plotdoc, sweep_sets, tools
from runner.errors import HeimdallError
from runner.tools_point import run_folders

ERRAND = '''[errand]
name = "seeds"
assignment = "Demo"
configuration = "one"
events = 1000
threads = 1

[cfgs.one]
serial  = 1
points  = {{ pdf = "all", replica = "all" }}
combine = {combine}
chain   = ["make"]

[tools.make]
uses       = "gen"
executable = "/bin/true"
output     = "jets.yoda"
consumes   = ["pdf", "replica"]

[quantities.pdf]
points = [{{ tag = "A", value = 1 }}, {{ tag = "B", value = 2 }}]

[quantities.replica]
points = [{{ tag = "s1", value = 1 }}, {{ tag = "s2", value = 2 }}]
'''


GEN = """[tool]
category = "custom"
status   = "none"

[card]
style = "none"

[command]
argv = ["{exe}", "{partial:output}"]

[outputs]
products = ["yoda"]

[shard]
handler = "merge"
append  = { equivalent = true }
stack   = { equivalent = false }
"""


@pytest.fixture
def work(scratch, monkeypatch):
    root = scratch / "w"
    (root / "configs" / "Demo").mkdir(parents=True)
    (root / "heimdall.toml").write_text('[work]\nname = "t"\n', encoding="utf-8")
    (root / "tools" / "gen").mkdir(parents=True)
    (root / "tools" / "gen" / "tool.toml").write_text(GEN, encoding="utf-8")
    for var, value in (("HEIMDALL_WORK", root), ("HEIMDALL_RECORDS", root / "records"), ("HEIMDALL_CACHE", root / "cache"),
                       ("HEIMDALL_RESULTS", root / "results")):
        monkeypatch.setenv(var, str(value))
    monkeypatch.delenv("HEIMDALL_CONFIGS", raising=False)
    paths.reset()
    yield root
    paths.reset()


def loaded(work: Path, combine: str = '["replica"]'):
    path = work / "configs" / "Demo" / "seeds.toml"
    path.write_text(ERRAND.format(combine=combine), encoding="utf-8")
    errand = config.load(str(path))
    return errand, errand.pick(None)


def recorded_run(errand, configuration, names: list[str], complete: list[str]) -> None:
    """A Run's record as the runner leaves it: points.json naming `names`, a YODA and a .complete for each of
    `complete` (a point, a shard <point>/shards/<tag> or an old combined group)."""
    here = run_folders(errand, configuration)
    here.record.mkdir(parents=True)
    entries = [{"name": n, "index": i, "identity": f"id-{n}", "products": {"jets": f"points/{n}/jets.yoda"}}
               for i, n in enumerate(names, 1)]
    here.manifest.write_text(json.dumps({"format": 3, "points": entries}), encoding="utf-8")
    for name in complete:
        (here.points / name).mkdir(parents=True, exist_ok=True)
        (here.points / name / ".complete").write_text(f"id-{name}\n", encoding="utf-8")
        (here.products / name).mkdir(parents=True, exist_ok=True)
        (here.products / name / "jets.yoda").write_text("", encoding="utf-8")


def test_merged_a_runs_record_is_its_merged_points_and_their_shards(work):
    errand, conf = loaded(work)
    recorded_run(errand, conf, ["A", "B"], ["A", "A/shards/s1", "A/shards/s2", "B", "B/shards/s1"])
    members = plot_data.recorded(errand, conf)
    assert [m.point.name for m in members] == ["A", "B"] and all(m.point.stage != "combined" for m in members)
    assert [s.point.name for s in members[0].shards] == ["A/shards/s1", "A/shards/s2"]
    shard = members[1].shards[1]                                  # B's s2: no marker, so not drawn
    assert shard.recorded is None and plot_data.drawable(members[1].shards)[0] == [members[1].shards[0]]
    assert members[0].shards[0].yoda == run_folders(errand, conf).products / "A" / "shards" / "s1" / "jets.yoda"


def test_old_a_runs_combined_groups_are_read_as_before(work):
    errand, conf = loaded(work)
    recorded_run(errand, conf, ["A_s1", "A_s2", "B_s1", "B_s2"], ["A_s1", "A_s2", "A"])   # V35's: the group A merged
    members = plot_data.recorded(errand, conf)
    assert [(m.point.name, m.point.stage) for m in members] == [("A", "combined"), ("B", "combined")]
    assert plot_data.drawable(members)[0] == [members[0]] and members[0].shards == []


def test_merged_the_document_keeps_each_shard_and_reads_it_back(work):
    from runner.stages import write_documents
    errand, conf = loaded(work)
    recorded_run(errand, conf, ["A", "B"], ["A", "A/shards/s1", "A/shards/s2", "B"])
    target, _ = write_documents(errand, conf, plot_data.recorded(errand, conf))
    written = plotdoc.load(target)
    _, _, members = written
    assert [m.point.name for m in members] == ["A", "B"] and members[1].shards[0].recorded is None
    (one, two) = members[0].shards
    assert (one.point.name, one.point.choice, one.recorded) == ("A/shards/s1", {"pdf": 0, "replica": 0}, "id-A/shards/s1")
    assert two.values["replica"] == 1 and two.yoda.name == "jets.yoda"
    assert "[members.A.shards" not in target.read_text(encoding="utf-8")       # inline, in its member's table


def test_merged_stack_writes_its_stacked_quantities(work):
    errand, conf = loaded(work, '{ replica = "stack" }')
    assert plotdoc._stacked(conf) == ["replica"]
    errand, conf = loaded(work)
    assert plotdoc._stacked(conf) == []


def test_shard_curve_a_selector_with_a_slash_names_shards_and_no_other_does(work):
    errand, conf = loaded(work)
    recorded_run(errand, conf, ["A", "B"], ["A", "A/shards/s1", "A/shards/s2", "B"])
    members = plot_data.recorded(errand, conf)
    pool = [*members, *(s for m in members for s in m.shards)]
    assert [m.point.name for m in sweep_sets.chosen_points(errand, pool, "A/s1", "sets")] == ["A/shards/s1"]
    assert [m.point.name for m in sweep_sets.chosen_points(errand, pool, "A/*", "sets")] == ["A/shards/s1", "A/shards/s2"]
    assert [m.point.name for m in sweep_sets.chosen_points(errand, pool, "all", "sets")] == ["A", "B"]   # never a shard
    with pytest.raises(HeimdallError, match="'C/s1', which matches no shard"):
        sweep_sets.chosen_points(errand, pool, "C/s1", "sets")


def test_shard_curve_checked_at_plan_time_against_the_configurations_shards(work):
    from runner import plot_checks
    from runner.sweep import points
    errand, conf = loaded(work)
    made = points(errand, conf)
    shards = plot_checks._shards(errand, conf, made)
    assert [s.name for s in shards] == ["A/shards/s1", "A/shards/s2", "B/shards/s1", "B/shards/s2"]
    assert tools.sharded(conf)


def test_merged_events_said_per_component_under_stack_across_runs(work):
    """`@events` across Runs: a stacking Run's count is each component's (design 22: stack gives each its own)."""
    from runner.stages import write_documents
    path = work / "configs" / "Demo" / "seeds.toml"
    for serial, combine, events in ((1, '{ replica = "stack" }', 1000), (2, '["replica"]', 2000)):
        path.write_text(ERRAND.format(combine=combine).replace("serial  = 1", f"serial  = {serial}")
                        .replace("events = 1000", f"events = {events}"), encoding="utf-8")
        errand = config.load(str(path))
        conf = errand.pick(None)
        recorded_run(errand, conf, ["A", "B"], ["A", "B"])
        for name in ("A", "B"):                                      # as the runner records a merged point's
            (run_folders(errand, conf).points / name / "provenance.json").write_text(
                json.dumps({"format": 3, "events": events}), encoding="utf-8")
        write_documents(errand, conf, plot_data.recorded(errand, conf))
    across = run_folders(errand, conf).results.parent / plotdoc.FILE
    doc, _, _ = plotdoc.load_across(across, {"from": {"runs": ["*"]}})
    assert doc.quantities["@events"].labels == ["1k events per component", "2k events"]


def test_status_counts_shards_within_points(work):
    from runner import house_status, session_plan
    from runner.request import RunRequest
    errand, conf = loaded(work)
    plans = session_plan.build_plans(RunRequest(config=str(work / "configs" / "Demo" / "seeds.toml")), None).plans
    assert house_status.shards_said(plans) == "; 2 points (4 shards): 0 shards done"
    shard = plans[0].shards[0]
    from runner.record import complete_marker
    complete_marker(shard).parent.mkdir(parents=True, exist_ok=True)
    complete_marker(shard).write_text(shard.identity + "\n", encoding="utf-8")
    assert house_status.shards_said(plans) == "; 2 points (4 shards): 1 shards done"


def test_status_the_registry_counts_shards_apart_from_points():
    from runner.runs_recorder import Recorder
    recorder = Recorder()
    recorder.event({"k": "run", "state": "started", "run": "", "points": 2, "shards": 4})
    for name in ("A/shards/s1", "A/shards/s2"):
        recorder.event({"k": "point", "run": "", "point": name, "state": "started"})
        recorder.event({"k": "point", "run": "", "point": name, "state": "done"})
    recorder.event({"k": "point", "run": "", "point": "A", "state": "done"})          # merged by the last
    progress = recorder.progress()
    assert (progress["points_completed"], progress["points_total"]) == (1, 2)
    assert (progress["shards_completed"], progress["shards_total"]) == (2, 4) and progress["active_parallel_points"] == 0
