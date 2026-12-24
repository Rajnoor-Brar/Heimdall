"""Spare shards (round 54, V596): `spares = K` beside a plain split runs K more shards of the same size, and the first N
complete are merged. P1: the setting and the shards; P2: identity and --plan; P3: the quorum run directly, by the new
staff (round 65 P10d5: the overseer spares, where today's worker stopped its own; P4's worker cases are in
tests/LEDGER.toml); P5: the counts."""

from __future__ import annotations

import pytest

from core.primitives.errors import HeimdallError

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
    from core.errand import sweep
    from core.tools import tools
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
    from core.errand import sweep
    from core.tools import tools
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


#: The work dir's Rivet plugin as the pins below were taken with it (tests/'s scratch build): each test tree builds its own,
#: and a build's bytes are not the same, so the plugin is hashed as that build was (round 65 P10d5).
PINNED = {"Rivet_photo_eic.so": "c6c1ae02e904770294bc37283fd630e445628e29ca9b1ada4e686332eda0bc56",
          "App_Pythia.exe": "67ead2192983b2a0d6fe5372ec0c56125032042361ed4a240655dec0a2e89537"}


def test_identity_without_spares_is_as_it_was(scratch, monkeypatch):
    """Taken at 8cca4b2, before this round touched identity: a split's, a combine's and a plain point's."""
    from core.tools import tools_argv
    from test_shards_plan import replicas, unsharded
    real = tools_argv.sha256_file
    monkeypatch.setattr(tools_argv, "sha256_file",
                        lambda path: PINNED.get(Path(path).name) or real(path))
    _, _, (split,) = merged_plans(raw(errand__cfgs__one__shards=3), scratch)
    _, _, combined = merged_plans(replicas(), scratch)
    assert split.identity == "56fb0bad055dac0e8b17b1237d95ec4013ec5c78f212dd37fca5b789c60bc2f6"
    assert [s.identity[:16] for s in split.shards] == ["083673e74b4ef7c4", "25cf2dfbe7eb764e", "a13c252f917fb657"]
    assert combined[0].identity == "e363e95fe8e3301a990c6400c8d9d005cd5282a6ae96282012d078232ccdfee7"
    assert unsharded(raw(), scratch, 0, 10) == "b124d78a640ca1049593ac4f26d76fe82495e2abc6633dde361e70a5695a4143"
    assert "spares" not in __import__("core.tools.identity", fromlist=["x"]).identity_parts(split) and split.quorum == 0


def test_identity_with_spares_holds_every_shard_and_their_count(scratch):
    from core.tools.identity import identity_parts
    _, _, (point,) = spared(scratch)
    _, _, (plain,) = merged_plans(raw(errand__event_count=12, errand__cfgs__one__shard_events=4), scratch)
    parts = identity_parts(point)
    assert parts["spares"] == 2 and len(parts["shards"]) == 5 and point.quorum == 3
    assert point.events == 12                                             # the merged point holds the N's events
    assert [s.identity for s in point.shards[:3]] == [s.identity for s in plain.shards]
    assert point.identity != plain.identity


def test_merges_for_a_set_read_only_its_shards_and_keep_the_identity(scratch):
    from core.tools.quorum import merged_for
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
    from core.tools.quorum import merged_for
    _, _, (point,) = merged_plans(raw(errand__cfgs__one__shards=3), scratch)
    assert merged_for(point, point.shards).rendered["rivet.append"].argv == point.rendered["rivet.append"].argv


def test_plan_text_says_the_quorum_and_marks_the_spares(scratch, capsys):
    from core.ui.printers.plan import print_plan
    errand, conf, plans = spared(scratch)
    print_plan(errand, conf, plans)
    out = capsys.readouterr().out
    assert "12 events, 5 shards (append shard), 3 of them merged: the first 3 complete of 5 (2 spares, waiting)" in out
    assert "  shard shard4" in out and "(spare: library " in out.split("  shard shard4", 1)[1].split("\n", 1)[0]
    assert "spare" not in out.split("  shard shard3", 1)[1].split("\n", 1)[0]


# ── P3: the quorum, run directly ─────────────────────────────────────────────────────────────────
# A real `heimdall run` of a split with spares: a producer of events that writes its shard's tag, sleeps until killed
# where the test leaves a `slow_<shard>` file (a real hang, not a flag) and fails where it leaves `fail_<shard>`.

import json
import os
import subprocess
import sys
import time
from pathlib import Path

from core.primitives import paths
from shard_stub import CAT, CAT_TOML
from support import HEIMDALL3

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
library = false

[local]
workers = 5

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


FAST = {"beat_min": 0.1, "beat_max": 0.5, "state_every": 0.5, "publish_every": 1.0, "lost_after": 5.0,
        "kill_grace": 2.0, "start_every": 0}              # all five at once: the spares run as the quorum is made


def go(work: Path, *more: str) -> subprocess.CompletedProcess:
    """The new staff's run of the split (round 65 P10d5: today's `heimdall run --plain`, the quorum the overseer's)."""
    return subprocess.run([str(HEIMDALL3), "run", "P/s", "--stages", "points", "--wait", "--runs", json.dumps(FAST),
                           *more], cwd=work, capture_output=True, text=True, encoding="utf-8", timeout=300,
                          env={**{k: v for k, v in os.environ.items() if k != "HEIMDALL_CONFIGS"}, "PY3": sys.executable})


def records_of(work: Path) -> Path:
    (found,) = (work / "records").glob("P/s/*/points/a")
    return found


def shard_state(work: Path, shard: str) -> str:
    """A shard's task's state in the Run's work.db: the new staff's account of a spare, `spared` while queued and
    `cancelled` while running at its point's quorum, where today's wrote an attempt stopped with cause `spare` in the
    shard's attempts.jsonl."""
    from core.watcher import record as recorded
    conn = recorded.db(records_of(work).parents[1])
    try:
        (state,) = conn.execute("SELECT state FROM tasks WHERE name = ?", (f"a/shards/{shard}",)).fetchone()
    finally:
        conn.close()
    return state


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
        assert shard_state(split, shard) == "cancelled"          # running at the quorum: cancelled (01 § End)
        assert not (record / "shards" / shard / ".complete").exists()


def test_quorum_a_hung_shard_is_passed_over_for_a_spare(split):
    (split / "slow_shard2").write_text("", encoding="utf-8")
    done = go(split)
    assert done.returncode == 0, done.stdout + done.stderr
    merged = json.loads((records_of(split) / "merge.json").read_text(encoding="utf-8"))
    assert len(merged["used"]) == 3 and "shard2" not in merged["used"] and merged["count"] == 6.0
    assert shard_state(split, "shard2") == "cancelled"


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


# ── P5: the counts ─────────────────────────────────────────────────────────────────────────────────

def test_status_counts_the_spares_within_the_shards(scratch, monkeypatch):
    from core.ui.printers import house as house_status
    _, _, plans = spared(scratch)
    monkeypatch.setattr(house_status, "state_of", lambda s: ("complete", ""))
    assert house_status.shards_said(plans) == "; 1 points (5 shards, 2 spares): 5 shards done"


@pytest.mark.parametrize("states, said", [
    (["to run"] * 5, "2 spares, waiting"),
    (["failed", "running", "to run", "to run", "to run"], "2 spares, 1 waiting"),     # one steps in for the failed
    (["failed", "failed", "running", "running", "running"], "2 spares"),
])
def test_status_says_how_many_spares_wait(scratch, monkeypatch, states, said):
    from core.ui.printers import house as house_status
    _, _, plans = spared(scratch)
    by_name = {s.point.name: state for s, state in zip(plans[0].shards, states)}
    monkeypatch.setattr(house_status, "state_of", lambda s: (by_name[s.point.name], ""))
    assert f"(5 shards, {said})" in house_status.shards_said(plans)


def test_the_graph_marks_the_shards_past_the_quorum(scratch):
    from types import SimpleNamespace
    from core.tools import graph
    _, conf, plans = spared(scratch)
    planned = SimpleNamespace(configuration=conf, plans=plans, every=plans, pre=None, post=None)

    def marked(done=()):
        built = graph.build(planned, ("points",), aer="A/E/R", done=lambda p: p in done)
        return [t.shard for t in built.tasks if t.spare], len(built.tasks)
    assert marked() == (["shard4", "shard5"], 6)
    assert marked([plans[0].shards[4]]) == (["shard3", "shard4"], 5)      # one complete: two of the four are needed


@pytest.mark.parametrize("marks, states", [
    ((), {"done", "spared", "cancelled"}),                                  # as every Run with spares ends
    (("slow_shard4", "slow_shard5"), {"done", "cancelled"}),                # running at the quorum
    (("fail_shard1",), {"done", "failed", "spared", "cancelled"}),          # one lost, and covered
])
def test_quorum_the_stages_after_the_points_run(split, marks, states):
    """Each of these Runs waited for ever after its points: its stats and plots needed every shard done, the spares'
    too (a real study's three Runs, 2026-12-23)."""
    for mark in marks:
        (split / mark).write_text("", encoding="utf-8")
    done = subprocess.run([str(HEIMDALL3), "run", "P/s", "--stages", "points,stats", "--wait", "--runs", json.dumps(FAST)],
                          cwd=split, capture_output=True, text=True, encoding="utf-8", timeout=120,
                          env={**{k: v for k, v in os.environ.items() if k != "HEIMDALL_CONFIGS"}, "PY3": sys.executable})
    assert done.returncode == 0, done.stdout + done.stderr
    from core.watcher import record as recorded
    conn = recorded.db(records_of(split).parents[1])
    try:
        assert conn.execute("SELECT state FROM tasks WHERE name = 'stats'").fetchone() == ("done",)
        assert {s for (s,) in conn.execute("SELECT state FROM tasks WHERE stage = 'points'")} <= states
    finally:
        conn.close()
    assert json.loads((records_of(split).parents[1] / "points.json").read_text(encoding="utf-8"))["points"][0]["complete"]
