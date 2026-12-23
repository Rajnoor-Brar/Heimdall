"""A prepare as a task of its own (design 36, P2 and P3), by real `heimdall run`s of a fake generator whose prepare is
slow: 3 points of 3 shards on 3 workers. Its prepare and its shards write when they began and ended in the work dir's
`said.log`; the prepare fails, or is killed with its worker, where the test leaves a file that says so."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from core.primitives import paths
from core.watcher import record as recorded
from shard_stub import CAT, CAT_TOML
from support import HEIMDALL3

GEN = '''[tool]
category        = "custom"
status          = "none"
produces_events = true

[card]
style = "append"
ext   = "txt"
line  = "{key} = {value}"

[command]
argv = ["{exe}", "make", "{card}", "{prepared}/ready", "{partial:output}"]

[prepare]
argv   = ["{exe}", "prepare", "{card}", "{prepared}/ready"]
marker = "ready"

[outputs]
event_count = "json:events"

[shard]
handler = "cat"
append  = {}
'''
MAKE = '''#!/usr/bin/env python3
import json, os, sys, time
work = os.environ["HEIMDALL_WORK"]
def say(*words):
    with open(os.path.join(work, "said.log"), "a") as out:
        out.write(" ".join(map(str, (*words, time.time()))) + "\\n")
kind, card, ready = sys.argv[1:4]
x = next(l.split("=")[1].strip() for l in open(card) if l.startswith("x"))
if kind == "prepare":
    assert os.path.isfile(os.environ["HEIMDALL_CONTEXT"])
    say("prepare", x, "began")
    if os.path.exists(os.path.join(work, "fail_" + x)):
        sys.exit(3)
    once = os.path.join(work, "kill_" + x)
    if os.path.exists(once):                       # its worker killed under it, once
        os.unlink(once)
        os.kill(int(next(l.split()[1] for l in open(f"/proc/{os.getppid()}/status") if l.startswith("Pid"))), 9)
        time.sleep(600)
    time.sleep(1.5)
    open(ready, "w").write(x)
    say("prepare", x, "ended")
else:
    assert open(ready).read() == x or os.path.exists(os.path.join(work, "one_entry"))
    say("shard", x, "began")
    time.sleep(0.1)
    open(sys.argv[4], "w").write(x + "\\n")
    json.dump({"events": 2}, open(sys.argv[4].replace(".partial", "") + ".json", "w"))
    say("shard", x, "ended")
'''
ERRAND = '''[errand]
name = "s"
assignment = "P"
configuration = "one"
events = 6
threads = 1
library = false

[local]
workers = 3

[cfgs.one]
points       = { q = "all" }
shard_events = 2
chain        = ["make"]

[tools.make]
uses        = "gen"
executable  = "WORK/make.py"
card        = "base.txt"
output      = "x.txt"

[quantities.q]
to     = { "make" = "x" }
points = [{ tag = "a", value = 1 }, { tag = "b", value = 2 }, { tag = "c", value = 3 }]
'''
FAST = {"beat_min": 0.1, "beat_max": 0.5, "state_every": 0.5, "publish_every": 1.0, "lost_after": 5.0,
        "kill_grace": 2.0}


@pytest.fixture
def gens(scratch, monkeypatch):
    root = scratch / "w"
    (root / "configs" / "P").mkdir(parents=True)
    (root / "heimdall.toml").write_text('[work]\nname = "t"\n', encoding="utf-8")
    for name, text, script in (("gen", GEN, None), ("cat", CAT_TOML, CAT)):
        (root / "tools" / name).mkdir(parents=True)
        (root / "tools" / name / "tool.toml").write_text(text, encoding="utf-8")
        if script:
            (root / "tools" / name / "cat.py").write_text(script, encoding="utf-8")
            (root / "tools" / name / "cat.py").chmod(0o755)
    (root / "make.py").write_text(MAKE, encoding="utf-8")
    (root / "make.py").chmod(0o755)
    (root / "configs" / "P" / "base.txt").write_text("y = 0\n", encoding="utf-8")
    (root / "configs" / "P" / "s.toml").write_text(ERRAND.replace("WORK", str(root)), encoding="utf-8")
    for var, value in (("HEIMDALL_WORK", root), ("HEIMDALL_RECORDS", root / "records"), ("HEIMDALL_CACHE", root / "cache"),
                       ("HEIMDALL_RESULTS", root / "results")):
        monkeypatch.setenv(var, str(value))
    paths.reset()
    yield root
    paths.reset()


def go(work: Path, *more: str, env: dict | None = None) -> subprocess.CompletedProcess:
    return subprocess.run([str(HEIMDALL3), "run", "P/s", "--stages", "points", "--wait", "--runs", json.dumps(FAST),
                           *more], cwd=work, capture_output=True, text=True, encoding="utf-8", timeout=90,
                          env={**{k: v for k, v in os.environ.items() if k != "HEIMDALL_CONFIGS"}, "PY3": sys.executable,
                               **(env or {})})


def said(work: Path) -> dict[tuple[str, str, str], list[float]]:
    """`said.log`: (prepare or shard, its x, began or ended) → when."""
    out: dict = {}
    for line in (work / "said.log").read_text(encoding="utf-8").splitlines():
        *what, at = line.split()
        out.setdefault(tuple(what), []).append(float(at))
    return out


def tasks(work: Path) -> dict[str, tuple[str, int]]:
    """Each task's state and how many tries it had."""
    (live,) = (work / "records").glob("P/s/*/live")
    conn = recorded.db(live.parent)
    try:
        return {n: (s, k) for n, s, k in conn.execute(
            "SELECT name, state, (SELECT count(*) FROM tries WHERE tries.task = tasks.task) FROM tasks")}
    finally:
        conn.close()


def test_the_prepares_go_at_once_each_once_and_no_shard_waits_in_a_slot(gens):
    done = go(gens)
    assert done.returncode == 0, done.stdout + done.stderr
    times = said(gens)
    began, ended = ([times[("prepare", x, w)] for x in "123"] for w in ("began", "ended"))
    assert [len(one) for one in began + ended] == [1] * 6
    assert max(b for (b,) in began) < min(e for (e,) in ended)                  # all three at once
    found = tasks(gens)
    assert {n for n in found if "/prepare/" in n} == {"a/prepare/make", "b/prepare/make", "c/prepare/make"}
    assert set(found.values()) == {("done", 1)} and len(found) == 3 + 9 + 3
    (live,) = (gens / "records").glob("P/s/*/live")
    conn = recorded.db(live.parent)
    held = conn.execute("""SELECT max(ended - began) FROM tries JOIN tasks USING (task) WHERE stage = 'points'""").fetchone()[0]
    conn.close()
    assert held < 1500                                                          # a shard's own work, no prepare in it
    # nothing of the prepare is left in a point's folder, and its cards are the entry's
    (entry, *_) = (gens / "cache").rglob(".prepared")
    assert (entry.parent / "given").is_dir() and not list((gens / "records").rglob("prepare"))
    again = go(gens, "--rerun")                                                 # its entries filled: no prepare
    assert again.returncode == 0, again.stdout + again.stderr
    assert len(said(gens)[("prepare", "1", "began")]) == 1


def test_a_prepare_that_fails_fails_once_with_all_that_needs_it_and_the_rest_goes_on(gens):
    (gens / "fail_2").write_text("", encoding="utf-8")
    done = go(gens)
    assert done.returncode != 0
    found = tasks(gens)
    assert found["b/prepare/make"] == ("failed", 1)
    assert {found[f"b/{n}"] for n in ("shards/shard1", "shards/shard2", "shards/shard3", "merge")} == {("failed", 0)}
    assert found["a/merge"] == found["c/merge"] == ("done", 1)
    (run,) = (gens / "records").glob("P/s/*/live")
    (one,) = recorded.attempts(run.parent, "b")
    assert (one["task"], one["verdict"]) == ("b/prepare/make", "failed")
    (gens / "fail_2").unlink()                                                  # and the next launch makes it
    again = go(gens)
    assert again.returncode == 0, again.stdout + again.stderr
    assert tasks(gens)["b/merge"][0] == "done"


def test_a_prepare_whose_process_group_is_killed_is_made_again(gens):
    (gens / "kill_1").write_text("", encoding="utf-8")
    began = time.monotonic()
    done = go(gens)
    assert done.returncode == 0, done.stdout + done.stderr
    assert time.monotonic() - began < 80
    assert len(said(gens)[("prepare", "1", "began")]) == 2 and len(said(gens)[("prepare", "1", "ended")]) == 1
    assert tasks(gens)["a/merge"][0] == "done"


def test_points_of_one_card_share_one_prepare(gens):
    """Points whose cards the entry's key tells not apart: one entry, named for the first of them, which every shard of
    all three needs."""
    folder = gens / "tools" / "gen" / "tool.toml"
    folder.write_text(folder.read_text(encoding="utf-8").replace("[prepare]\n", '[prepare]\nignore = ["x"]\n'), encoding="utf-8")
    (gens / "one_entry").write_text("", encoding="utf-8")
    done = go(gens)
    assert done.returncode == 0, done.stdout + done.stderr
    assert [n for n in tasks(gens) if "/prepare/" in n] == ["a/prepare/make"]
    assert [k[1] for k in said(gens) if k[0] == "prepare"] == ["1", "1"]
    assert all(len(said(gens)[("shard", x, "ended")]) == 3 for x in "123")


@pytest.mark.parametrize("kind", ["sequential", "point_balanced"])
def test_the_other_orders_finish_the_same_run(gens, kind):
    done = go(gens, "-D", f'local.task_order="{kind}"')
    assert done.returncode == 0, done.stdout + done.stderr
    assert set(tasks(gens).values()) == {("done", 1)}
    (live,) = (gens / "records").glob("P/s/*/live")
    conn = recorded.db(live.parent)
    assert conn.execute("SELECT value FROM meta WHERE key = 'task_order'").fetchone() == (kind,)
    conn.close()


def test_an_order_that_is_none_is_refused(gens):
    done = go(gens, "-D", 'local.task_order="point_balance"')
    assert done.returncode != 0 and "point_balanced" in done.stdout + done.stderr
