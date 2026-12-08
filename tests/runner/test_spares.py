"""Spare shards (round 54, V592): `spares = K` beside a plain split runs K more shards of the same size, and the first N
complete are merged. P1: the setting and the shards; P2: identity and --plan; P3: the quorum run directly; P4: on Slurm;
P5: the counts and records."""

from __future__ import annotations

import pytest

from runner.errors import HeimdallError

from helpers import parse, raw
from test_shards_plan import merged_plans


def configuration(scratch, **changes):
    return parse(raw(**changes), scratch).pick(None)


# ── P1: the setting and the shards ───────────────────────────────────────────────────────────────

def test_setting_spares_beside_a_split_keeps_the_events(scratch):
    conf = configuration(scratch, errand__event_count=12, errand__cfgs__one__shard_events=4, errand__cfgs__one__spares=2)
    assert (conf.events, conf.shards, conf.shard_events, conf.spares) == (12, 3, 4, 2)


def test_setting_spares_are_inherited_from_the_errand(scratch):
    conf = configuration(scratch, errand__event_count=12, errand__cfgs__one__shards=3, errand__spares=1)
    assert conf.spares == 1


def test_setting_no_spares_is_zero(scratch):
    assert configuration(scratch, errand__cfgs__one__shards=2).spares == 0


@pytest.mark.parametrize("changes, message", [
    ({"errand__cfgs__one__spares": 2}, "spares need a plain split"),
    ({"errand__cfgs__one__shards": 3, "errand__cfgs__one__spares": 1}, "shards of one size: 10 events in 3 shards"),
    ({"errand__cfgs__one__shard_events": 4, "errand__cfgs__one__spares": 1}, "shards of one size: 10 events in shards of 4"),
    ({"errand__cfgs__one__shards": 2, "errand__cfgs__one__spares": -1}, "spares"),
])
def test_setting_what_cannot_have_spares_is_refused(scratch, changes, message):
    with pytest.raises(HeimdallError, match=message):
        configuration(scratch, **changes)


def test_setting_spares_where_the_events_fit_one_shard_take_its_size(scratch):
    """An errand's shard_events and spares, inherited by a configuration whose events fit in one shard: one shard, of
    one size, and its spares of that size."""
    from runner import sweep, tools
    errand = parse(raw(errand__event_count=3, errand__shard_events=4, errand__spares=2), scratch)
    conf = errand.pick(None)
    assert (conf.events, conf.shards, conf.spares) == (3, 1, 2)
    (unit,) = tools.units(errand, conf, sweep.points(errand, conf))
    assert unit.events == [3] * 3 and unit.quorum == 1


@pytest.mark.parametrize("changes, hint", [
    ({"errand__event_count": 10, "errand__cfgs__one__shard_events": 4}, "events = 8 or 12 splits evenly"),
    ({"errand__event_count": 10, "errand__cfgs__one__shards": 3}, "events = 9 or 12 splits evenly"),
])
def test_setting_uneven_spares_hint_events_that_split_evenly(scratch, changes, hint):
    with pytest.raises(HeimdallError) as caught:
        configuration(scratch, errand__cfgs__one__spares=1, **changes)
    assert hint in caught.value.hint and "spares = 0" in caught.value.hint


def test_shards_the_spares_follow_the_split_each_of_its_size(scratch):
    from runner import sweep, tools
    errand = parse(raw(errand__event_count=12, errand__cfgs__one__shard_events=4, errand__cfgs__one__spares=2), scratch)
    conf = errand.pick(None)
    (unit,) = tools.units(errand, conf, sweep.points(errand, conf))
    assert [p.name for p in unit.shards] == [f"point/shards/shard{k}" for k in range(1, 6)]
    assert unit.events == [4] * 5 and unit.index == [1, 2, 3, 4, 5] and unit.quorum == 3


def test_shards_each_spare_is_seeded_as_a_shard(scratch):
    _, _, (point,) = merged_plans(raw(errand__event_count=12, errand__cfgs__one__shard_events=4,
                                      errand__cfgs__one__spares=2), scratch)
    assert [s.rendered["pythia"].identity_parts.get("replica") for s in point.shards] == [None, [2], [3], [4], [5]]
    assert len({s.seed for s in point.shards}) == 5


# ── P2: identity, the merges for a set, --plan ───────────────────────────────────────────────────

def spared(scratch, **changes):
    """A point of 3 shards of 4 events and 2 spares, planned as session_plan plans it."""
    return merged_plans(raw(**{"errand__event_count": 12, "errand__cfgs__one__shard_events": 4,
                               "errand__cfgs__one__spares": 2, **changes}), scratch)


def test_identity_without_spares_is_as_it_was(scratch):
    """Taken at 8cca4b2, before this round touched identity: a split's, a combine's and a plain point's."""
    from test_shards_plan import replicas, unsharded
    _, _, (split,) = merged_plans(raw(errand__cfgs__one__shards=3), scratch)
    _, _, combined = merged_plans(replicas(), scratch)
    assert split.identity == "56fb0bad055dac0e8b17b1237d95ec4013ec5c78f212dd37fca5b789c60bc2f6"
    assert [s.identity[:16] for s in split.shards] == ["083673e74b4ef7c4", "25cf2dfbe7eb764e", "a13c252f917fb657"]
    assert combined[0].identity == "e363e95fe8e3301a990c6400c8d9d005cd5282a6ae96282012d078232ccdfee7"
    assert unsharded(raw(), scratch, 0, 10) == "b124d78a640ca1049593ac4f26d76fe82495e2abc6633dde361e70a5695a4143"
    assert "spares" not in __import__("runner.identity", fromlist=["x"]).identity_parts(split) and split.quorum == 0


def test_identity_with_spares_holds_every_shard_and_their_count(scratch):
    from runner.identity import identity_parts
    _, _, (point,) = spared(scratch)
    _, _, (plain,) = merged_plans(raw(errand__event_count=12, errand__cfgs__one__shard_events=4), scratch)
    parts = identity_parts(point)
    assert parts["spares"] == 2 and len(parts["shards"]) == 5 and point.quorum == 3
    assert point.events == 12                                             # the merged point holds the N's events
    assert [s.identity for s in point.shards[:3]] == [s.identity for s in plain.shards]
    assert point.identity != plain.identity


def test_merges_for_a_set_read_only_its_shards_and_keep_the_identity(scratch):
    from runner.quorum import merged_for
    _, _, (point,) = spared(scratch)
    used = [point.shards[k] for k in (0, 2, 4)]
    chosen = merged_for(point, used)
    merge = chosen.rendered["rivet.append"]
    assert merge.argv[4:] == [str(s.res / "jets.yoda") for s in used]
    (source,) = [i for i in merge.inputs if i.kind == "points"]
    assert source.paths == [s.res / "jets.yoda" for s in used] and source.names == ["shard1", "shard3", "shard5"]
    assert chosen.used == ["shard1", "shard3", "shard5"] and chosen.identity == point.identity
    assert chosen.tree == point.tree and point.rendered["rivet.append"].argv[4:] == [
        str(s.res / "jets.yoda") for s in point.shards]                   # the plan itself untouched


def test_merges_for_every_shard_are_the_plans_own(scratch):
    from runner.quorum import merged_for
    _, _, (point,) = merged_plans(raw(errand__cfgs__one__shards=3), scratch)
    assert merged_for(point, point.shards).rendered["rivet.append"].argv == point.rendered["rivet.append"].argv


def test_plan_text_says_the_quorum_and_marks_the_spares(scratch, capsys):
    from runner.session_plan import print_plan
    errand, conf, plans = spared(scratch)
    print_plan(errand, conf, plans)
    out = capsys.readouterr().out
    assert "12 events, 5 shards (append shard), 3 of them merged: the first 3 complete of 5 (2 spare)" in out
    assert "  shard shard4" in out and "(spare: library " in out.split("  shard shard4", 1)[1].split("\n", 1)[0]
    assert "spare" not in out.split("  shard shard3", 1)[1].split("\n", 1)[0]


# ── P3: the quorum, run directly ─────────────────────────────────────────────────────────────────
# A real `heimdall run` of a split with spares: a producer of events that writes its shard's tag, sleeps until killed
# where the test leaves a `slow_<shard>` file (a real hang, not a flag) and fails where it leaves `fail_<shard>`.

import json
import os
import subprocess
import time
from pathlib import Path

from runner import paths
from support import HEIMDALL
from test_shards_run import CAT, CAT_TOML

SLOW = '''#!/usr/bin/env python3
import json, os, sys, time
args = [a for a in sys.argv[1:] if a]
out = args[-1]
shard = out.split("/shards/")[1].split("/")[0]
work = os.environ["HEIMDALL_WORK"]
open(os.path.join(work, "made.log"), "a").write(shard + "\\n")
if os.path.exists(os.path.join(work, "fail_" + shard)):
    sys.exit(3)
if os.path.exists(os.path.join(work, "slow_" + shard)):
    time.sleep(600)
open(out, "w").write(shard + "\\n")
json.dump({"events": 2}, open(out.replace(".partial", "") + ".json", "w"))
'''
SPLIT_GEN = '''[tool]
category        = "custom"
config_file     = true
status          = "none"
produces_events = true

[card]
style = "none"

[command]
argv = ["{exe}", "{config}", "{seed}", "{arguments}"]

[outputs]
event_count = "json:events"

[shard]
handler = "cat"
append  = {}
'''
SPLIT_ERRAND = '''[errand]
name = "s"
assignment = "P"
configuration = "one"
events = 6
threads = 1
parallelism = 5
library = false

[cfgs.one]
points       = { q = "all" }
shard_events = 2
spares       = 2
chain        = ["make"]

[tools.make]
uses        = "gen"
executable  = "WORK/make.py"
arguments   = ["{partial:output}"]
consumes    = ["q"]
output      = "x.txt"

[quantities.q]
points = [{ tag = "a", value = 1 }]
'''


@pytest.fixture
def split(scratch, monkeypatch):
    """A work dir of the test's own: a split of 3 shards of 2 events and 2 spares, its producer the SLOW script."""
    root = scratch / "w"
    (root / "configs" / "P").mkdir(parents=True)
    (root / "heimdall.toml").write_text('[work]\nname = "t"\n', encoding="utf-8")
    for name, text, script in (("gen", SPLIT_GEN, None), ("cat", CAT_TOML, CAT)):
        (root / "tools" / name).mkdir(parents=True)
        (root / "tools" / name / "tool.toml").write_text(text, encoding="utf-8")
        if script:
            (root / "tools" / name / "cat.py").write_text(script, encoding="utf-8")
            (root / "tools" / name / "cat.py").chmod(0o755)
    (root / "make.py").write_text(SLOW, encoding="utf-8")
    (root / "make.py").chmod(0o755)
    (root / "configs" / "P" / "s.toml").write_text(SPLIT_ERRAND.replace("WORK", str(root)), encoding="utf-8")
    for var, value in (("HEIMDALL_WORK", root), ("HEIMDALL_RECORDS", root / "records"), ("HEIMDALL_CACHE", root / "cache"),
                       ("HEIMDALL_RESULTS", root / "results")):
        monkeypatch.setenv(var, str(value))
    paths.reset()
    yield root
    paths.reset()


def go(work: Path, *more: str) -> subprocess.CompletedProcess:
    return subprocess.run([str(HEIMDALL), "run", "P/s", "--plain", "--stages", "points", *more], cwd=work,
                          capture_output=True, text=True, encoding="utf-8", timeout=300,
                          env={k: v for k, v in os.environ.items() if k != "HEIMDALL_CONFIGS"})


def records_of(work: Path) -> Path:
    (found,) = (work / "records").glob("P/s/*/points/a")
    return found


def attempt(work: Path, shard: str) -> dict:
    return json.loads((records_of(work) / "shards" / shard / "attempts.jsonl").read_text(encoding="utf-8").splitlines()[-1])


def test_quorum_the_first_three_merge_and_the_hung_spares_stop(split):
    for shard in ("shard4", "shard5"):
        (split / f"slow_{shard}").write_text("", encoding="utf-8")
    began = time.monotonic()
    done = go(split)
    assert done.returncode == 0, done.stdout + done.stderr
    assert time.monotonic() - began < 120                                  # not the sleepers' 600 s
    record = records_of(split)
    merged = json.loads((record / "merge.json").read_text(encoding="utf-8"))
    assert (merged["quorum"], merged["used"]) == (3, ["shard1", "shard2", "shard3"]) and merged["count"] == 6.0
    assert [s["merged"] for s in merged["shards"]] == [True, True, True, False, False]
    provenance = json.loads((record / "provenance.json").read_text(encoding="utf-8"))
    assert (provenance["shards_merged"], provenance["spares"]) == (["shard1", "shard2", "shard3"], ["shard4", "shard5"])
    results = next((split / "results").glob("P/s/*/points/a"))
    assert sorted((results / "x.txt").read_text(encoding="utf-8").split()) == ["shard1", "shard2", "shard3"]
    for shard in ("shard4", "shard5"):
        said = attempt(split, shard)
        assert (said["verdict"], said["cause"]) == ("stopped", "spare"), said
        assert not (record / "shards" / shard / ".complete").exists()


def test_quorum_a_hung_shard_is_passed_over_for_a_spare(split):
    (split / "slow_shard2").write_text("", encoding="utf-8")
    done = go(split)
    assert done.returncode == 0, done.stdout + done.stderr
    merged = json.loads((records_of(split) / "merge.json").read_text(encoding="utf-8"))
    assert len(merged["used"]) == 3 and "shard2" not in merged["used"] and merged["count"] == 6.0
    assert attempt(split, "shard2")["cause"] == "spare"


def test_quorum_failures_the_spares_cover_merge_and_more_fail_the_point(split):
    for shard in ("shard1", "shard3"):
        (split / f"fail_{shard}").write_text("", encoding="utf-8")
    done = go(split)
    assert done.returncode == 0, done.stdout + done.stderr
    assert json.loads((records_of(split) / "merge.json").read_text(encoding="utf-8"))["used"] == ["shard2", "shard4", "shard5"]
    for name in ("records", "results"):
        for found in (split / name).glob("P"):
            import shutil
            shutil.rmtree(found)
    for shard in ("shard1", "shard2", "shard3"):
        (split / f"fail_{shard}").write_text("", encoding="utf-8")
    failed = go(split)
    assert failed.returncode != 0 and not (records_of(split) / ".complete").exists()


def test_quorum_a_point_merged_runs_none_of_its_spares_again(split):
    (split / "slow_shard5").write_text("", encoding="utf-8")
    assert go(split).returncode == 0
    before = (split / "made.log").read_text(encoding="utf-8").split()
    (split / "slow_shard5").unlink()
    again = go(split)
    assert again.returncode == 0, again.stdout + again.stderr
    assert (split / "made.log").read_text(encoding="utf-8").split() == before


# ── P4: another process merged it (a Slurm worker's case) ────────────────────────────────────────

@pytest.mark.slow
def test_worker_a_shard_another_process_merged_without_stops_as_a_spare(split):
    """Run A holds shards 1 and 2, hung; run B (another process, as another worker) runs 3, 4 and 5 and merges the
    point on them. A sees the point's marker within SPARE_POLL and stops its two as spares."""
    from runner.quorum import SPARE_POLL
    errand = split / "configs" / "P" / "s.toml"
    errand.write_text(errand.read_text(encoding="utf-8").replace("parallelism = 5", "parallelism = 2"), encoding="utf-8")
    for shard in ("shard1", "shard2"):
        (split / f"slow_{shard}").write_text("", encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if k != "HEIMDALL_CONFIGS"}
    first = subprocess.Popen([str(HEIMDALL), "run", "P/s", "--plain", "--stages", "points"], cwd=split, env=env,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
    try:
        log = split / "made.log"
        deadline = time.monotonic() + 60
        while time.monotonic() < deadline and not (log.exists() and {"shard1", "shard2"} <= set(log.read_text().split())):
            time.sleep(0.2)
        errand.write_text(errand.read_text(encoding="utf-8").replace("parallelism = 2", "parallelism = 5"), encoding="utf-8")
        second = go(split)
        assert second.returncode == 0, second.stdout + second.stderr
        merged = json.loads((records_of(split) / "merge.json").read_text(encoding="utf-8"))
        assert merged["used"] == ["shard3", "shard4", "shard5"]
        began = time.monotonic()
        out, _ = first.communicate(timeout=SPARE_POLL + 60)
        assert time.monotonic() - began < SPARE_POLL + 30
    finally:
        if first.poll() is None:
            first.kill()
    assert first.returncode == 0, out
    for shard in ("shard1", "shard2"):
        assert attempt(split, shard)["cause"] == "spare"


def test_worker_unwanted_asks_at_most_every_poll_and_holds_once_true(scratch, monkeypatch):
    from runner import quorum
    _, _, (point,) = spared(scratch)
    _, _, (plain,) = merged_plans(raw(errand__cfgs__one__shards=3), scratch)
    complete = []
    monkeypatch.setattr(quorum, "is_complete", lambda plan: plan is point and bool(complete))
    monkeypatch.setattr(quorum, "SPARE_POLL", 3600.0)
    clock = [1000.0]
    monkeypatch.setattr(quorum.time, "monotonic", lambda: clock[0])
    ask = quorum.unwanted(point, rerun=False)
    assert ask() is False                                    # asked at once
    complete.append(True)
    assert ask() is False                                    # not asked again within the poll
    clock[0] += 3600.0
    assert ask() is True and ask() is True
    assert quorum.unwanted(plain, rerun=False) is None       # no spares: never asked


def test_worker_a_point_stop_turns_spare_and_says_its_cause():
    from runner.stopping import PointStop, Stopper, cause_of
    asked = [False]
    stop = PointStop(Stopper(), unwanted=lambda: asked[0])
    assert not stop.requested and cause_of(stop, "make") == "make"
    asked[0] = True
    assert stop.requested and stop.halted and stop.spared and cause_of(stop, "make") == "spare"
    assert not stop.run.requested                            # the run goes on
    assert cause_of(Stopper(), "make") == "make"


def test_progress_counts_the_merged_shards_and_says_the_spares(scratch):
    import tomli_w
    from runner import cluster, cluster_watch
    run = scratch / "run"
    folder = run / "cluster" / "20261208-000000"
    folder.mkdir(parents=True)
    units = {f"a/shards/shard{k}": 2 for k in range(1, 6)}
    (folder / cluster.RECORD).write_text(tomli_w.dumps({"units": units, "spares": ["a/shards/shard4", "a/shards/shard5"],
                                                        "points": ["a"]}), encoding="utf-8")
    for k in (1, 3, 4, 5):
        (run / "points" / "a" / "shards" / f"shard{k}").mkdir(parents=True)
        (run / "points" / "a" / "shards" / f"shard{k}" / ".complete").write_text("x\n", encoding="utf-8")
    seen = cluster_watch.progress(folder, running=False)
    assert (seen.shards, seen.shards_total, seen.spares) == (3, 3, 2)
    assert (seen.events, seen.events_total) == (6, 6)
    assert "3/3 shards (+2 spare)" in seen.said()


def test_status_counts_the_spares_within_the_shards(scratch, monkeypatch):
    from runner import house_status
    _, _, plans = spared(scratch)
    monkeypatch.setattr(house_status, "state_of", lambda s: ("complete", ""))
    assert house_status.shards_said(plans) == "; 1 points (5 shards, 2 spare): 5 shards done"


def test_watch_a_spare_ends_as_a_spare_never_failed():
    """`heimdall runs -w`, on Slurm as here: a spare's end is its own block and group, not FAILED."""
    from runner import watch_reducer
    from runner.quorum import SPARE
    state = watch_reducer.State()
    state.apply({"k": "point", "point": "a/shards/shard4", "state": "started", "index": 4, "t": 1.0})
    (said,) = state.apply({"k": "point", "point": "a/shards/shard4", "state": "spare", "cause": "", "msg": SPARE,
                           "index": 4, "t": 2.0})
    assert said[0] == "block" and said[2] == "spare"
    assert state.ended == {"spare": 1}
    assert [word for word, _, _ in watch_reducer.groups_of([{"point": "a/shards/shard4", "state": "spare"}])] == ["spare"]


@pytest.mark.parametrize("ok, stopped, cause, state", [(False, True, "spare", "spare"), (False, False, "make", "failed")])
def test_a_points_end_says_its_state_whatever_its_tools_repeated(scratch, ok, stopped, cause, state):
    from runner import execute
    _, _, (point,) = spared(scratch)
    events = []

    class Heard:
        def emit(self, name, tool, message):
            events.append(message)
            return message

    tools = {"make": execute.ToolResult("make", 0 if stopped else 1, 1.0)}
    tools["make"].repeats = {"warn": {"a warning": 4}}
    execute._finished(point.shards[3], execute.PointResult(ok, stopped=stopped, cause=cause, message="m", tools=tools),
                      Heard())
    (ended,) = [e for e in events if e.get("k") == "point"]
    assert ended["state"] == state and ended["repeats"] == {"warn": {"make": {"a warning": 4}}}
