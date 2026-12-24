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
from core.watcher import find, record as recorded, view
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


def test_a_stop_does_not_wait_for_a_prepare_another_run_makes_nor_starts_one(gens):
    """The three entries' locks held, as another Run integrating holds them: the stop ends at once, each prepare back in
    the queue at no try; and the locks free, a relaunch makes each once."""
    import fcntl

    from core.tools import planning
    from core.tools.request import RunRequest
    planned = planning.build_plans(RunRequest(config="P/s", configuration="one"), "one")
    entries = {str(step.prepare_dir) for p in planned.every for s in p.shards for step in s.rendered.values()}
    assert len(entries) == 3
    held = []
    for entry in sorted(entries):
        Path(entry).parent.mkdir(parents=True, exist_ok=True)
        handle = open(f"{entry}.lock", "w", encoding="utf-8")
        fcntl.flock(handle, fcntl.LOCK_EX)
        held.append(handle)
    run = subprocess.Popen([str(HEIMDALL3), "run", "P/s", "--wait", "--stages", "points", "--runs", json.dumps(FAST)],
                           cwd=gens, env={**os.environ, "PY3": sys.executable}, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, text=True, encoding="utf-8")
    try:
        end = time.monotonic() + 40
        while True:                                    # all three workers wait
            found = list((gens / "records").glob("P/s/*/live/overseer.state"))
            if found and sum(state == "running" for state, _ in tasks(gens).values()) == 3:
                break
            assert time.monotonic() < end and run.poll() is None, run.stdout.read()
            time.sleep(0.2)
        while True:                                    # and say so, by the entry they wait for
            seen = view.watch(found[0].parent.parent, find.Reader())
            rows = [t for f in seen.foremen for w in f.workers for t in w.tools] if seen else []
            if len(rows) == 3 and {t.phase for t in rows} == {"waiting"} and "3 prepares" in seen.eta.method:
                break
            assert time.monotonic() < end and run.poll() is None, (rows, seen and seen.eta)
            time.sleep(0.2)
        assert all(t.tag.endswith(":prepare") and "another Run" in t.line for t in rows)
        aer = found[0].parent.parent.relative_to(gens / "records").as_posix()
        subprocess.run([str(HEIMDALL3), "runs", "-s", aer], cwd=gens, env={**os.environ, "PY3": sys.executable},
                       check=True, capture_output=True)
        run.wait(timeout=30)
    finally:
        for handle in held:
            handle.close()
        if run.poll() is None:
            run.kill()
    assert not (gens / "said.log").exists()           # none was begun
    assert {state for name, (state, _) in tasks(gens).items() if "/prepare/" in name} == {"ready"}
    conn = recorded.db(found[0].parent.parent)
    try:                                               # what waited cost no try
        assert conn.execute("SELECT DISTINCT tries FROM tasks").fetchall() == [(0,)]
        assert conn.execute("SELECT DISTINCT verdict FROM tries").fetchall() == [("busy",)]
    finally:
        conn.close()
    done = go(gens)
    assert done.returncode == 0, done.stdout + done.stderr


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


def test_a_prepares_lines_are_read_by_its_tools_filters_and_shown(gens):
    """A tool's own rules read its prepare too; `heimdall log` on the tool gives its prepare's lines with its own."""
    (gens / "tools" / "gen" / "filters.toml").write_text("""[[rule]]
match = '^step (?P<done>[0-9]+) of (?P<total>[0-9]+)'
emit  = "progress"
phase = "integrating"
""", encoding="utf-8")
    make = gens / "make.py"
    text = make.read_text(encoding="utf-8")
    make.write_text(text.replace('    say("prepare", x, "began")\n',
                                 '    say("prepare", x, "began")\n    print("step 2 of 7", flush=True)\n    print("a line of the prepare", flush=True)\n'
                                 '    time.sleep(3)\n', 1), encoding="utf-8")
    run = subprocess.Popen([str(HEIMDALL3), "run", "P/s", "--wait", "--stages", "points", "--log-intensity", "5", "--runs", json.dumps(FAST)],
                           cwd=gens, env={**os.environ, "PY3": sys.executable}, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, text=True, encoding="utf-8")
    seen, end = set(), time.monotonic() + 60
    while run.poll() is None and time.monotonic() < end:
        for state in (gens / "records").glob("P/s/*/live/overseer.state"):
            now = view.watch(state.parent.parent, find.Reader())
            seen |= {(t.phase, t.count, t.total, t.line) for f in (now.foremen if now else ()) for w in f.workers
                     for t in w.tools if t.tag.endswith(":prepare")}
        time.sleep(0.2)
    out = run.communicate(timeout=60)[0]
    assert run.returncode == 0, out
    assert ("integrating", 2, 7, "a line of the prepare") in seen, seen
    record = next((gens / "records").glob("P/s/*/logs")).parent
    points = [p.name for p in (record / "logs" / "001" / "points").iterdir()]
    lines = [line for point in points for line in recorded.tool_lines(record, point, "make")]
    assert any("a line of the prepare" in line for line in lines), lines[:5]
