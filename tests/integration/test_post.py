"""The pre and post stages (design 23 P2), ported onto the staff (round 65 P10d5): a post tool reads every point's
products and points.json, once the points are complete, and is not run again for the same identity; a pre tool's
product is an input every point may name, and a failing pre stops the Run. The planning cases read
`planning.plan_post`/`plan_pre` directly."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from core.errand import config, quantities, sweep
from core.primitives import errors, paths
from core.primitives.errors import HeimdallError
from core.tools import identity, planning, tools
from support import HEIMDALL3 as HEIMDALL

HEAD = """#!/usr/bin/env python3
import json, os, sys
args = [a for a in sys.argv[1:] if a and not a.endswith(".toml")]      # exec hands a tool its config first
"""

MAKE = HEAD + """
out = args[-1]
if os.path.exists(os.path.join(os.environ["HEIMDALL_WORK"], "fail")):
    sys.exit(3)
extra = open(args[0]).read() if len(args) > 1 else ""
open(out, "w").write("made\\n" + extra)
"""

SUMMARY = HEAD + """
manifest, output, count, *inputs = args
open(count, "a").write("ran\\n")
data = json.load(open(manifest))
points = data["points"]
json.dump({"inputs": inputs, "points": [p["name"] for p in points], "complete": [p["complete"] for p in points]},
          open(output, "w"))
"""

FETCH = HEAD + """
if args[1] == "fail":
    raise SystemExit(3)
open(args[0], "w").write("made before every point\\n")
"""

ERRAND = '''[errand]
name = "stages"
assignment = "Demo"
configuration = "one"
events = 10
threads = 1

[cfgs.one]
serial = 1
points = "q"
chain = {chain}

[tools.make]
uses       = "exec"
executable = "{make}"
arguments  = [{make_args}"{{partial:output}}"]
consumes   = ["q"]
output     = "x.txt"
{make_input}

[tools.summary]
uses       = "exec"
executable = "{summary}"
input      = "x.txt"
arguments  = ["{{points}}", "{{partial:output}}", "{count}", "{{inputs}}"]
output     = "{post_output}"

[tools.fetch]
uses       = "exec"
executable = "{fetch}"
arguments  = ["{{partial:output}}", "{fetch_mode}"]
output     = "shared.txt"

[quantities.q]
points = [{{ tag = "{first}", value = 1 }}, {{ tag = "b", value = 2 }}]
'''


@pytest.fixture
def work(scratch, monkeypatch):
    root = scratch / "w"
    (root / "configs" / "Demo").mkdir(parents=True)
    (root / "heimdall.toml").write_text('[work]\nname = "t"\n', encoding="utf-8")
    for name, text in (("make", MAKE), ("summary", SUMMARY), ("fetch", FETCH)):
        (root / f"{name}.py").write_text(text, encoding="utf-8")
        (root / f"{name}.py").chmod(0o755)
    for var, value in (("HEIMDALL_WORK", root), ("HEIMDALL_RECORDS", root / "records"), ("HEIMDALL_CACHE", root / "cache"),
                       ("HEIMDALL_RESULTS", root / "results")):
        monkeypatch.setenv(var, str(value))
    monkeypatch.delenv("HEIMDALL_CONFIGS", raising=False)
    monkeypatch.setattr(errors, "_SAID", set())
    paths.reset()
    yield root
    paths.reset()


def write(work: Path, chain: str = '["make", { after = ["summary"] }]', *, pre: bool = False, fetch_mode: str = "ok",
          post_output: str = "summary.json", first: str = "a") -> Path:
    path = work / "configs" / "Demo" / "stages.toml"
    path.write_text(ERRAND.format(
        chain=chain, make=work / "make.py", summary=work / "summary.py", fetch=work / "fetch.py",
        count=work / "post.count", fetch_mode=fetch_mode, post_output=post_output, first=first,
        make_args='"{input}", ' if pre else "", make_input='input      = "shared.txt"' if pre else ""), encoding="utf-8")
    return path


def run(work: Path, *more: str) -> subprocess.CompletedProcess:
    return subprocess.run([str(HEIMDALL), "run", "Demo/stages", "--wait", *more], cwd=work, capture_output=True, text=True,
                          encoding="utf-8", timeout=300,
                          env={**{k: v for k, v in os.environ.items() if k != "HEIMDALL_CONFIGS"}, "PY3": sys.executable})


def found(work: Path, pattern: str) -> Path:
    (hit,) = (work / "results").glob(f"Demo/stages/*/{pattern}")
    return hit


def planned(path: Path):
    errand = config.load(str(path))
    configuration = errand.pick(None)
    master = quantities.load_master(errand.assignment, errand.master_toml)
    points = sweep.points(errand, configuration)
    plans = [tools.plan_point(errand, configuration, point, master) for point in points]
    for plan in plans:
        plan.identity = identity.identity(plan)
    return errand, configuration, master, points, plans


def test_a_post_tool_gets_every_point_and_runs_once_for_its_identity(work):
    write(work)
    done = run(work)
    assert done.returncode == 0, done.stdout + done.stderr
    got = json.loads(found(work, "post/summary.json").read_text(encoding="utf-8"))
    products = [str(found(work, f"points/{name}/x.txt")) for name in ("a", "b")]
    assert got["inputs"] == products                                  # {inputs}: every point, in point order
    assert got["points"] == ["a", "b"] and all(got["complete"])
    assert run(work).returncode == 0                                  # nothing changed: post is not run again
    assert (work / "post.count").read_text(encoding="utf-8").split() == ["ran"]


def test_post_does_not_run_over_points_that_failed(work):
    write(work)
    (work / "fail").touch()
    done = run(work)
    assert done.returncode != 0 and "stage post failed" in done.stdout
    assert not (work / "post.count").exists()


def test_a_changed_point_changes_posts_identity(work):
    errand, configuration, master, _, plans = planned(write(work))
    first = planning.plan_post(errand, configuration, master, plans)
    plans[0].identity = "changed"
    assert planning.plan_post(errand, configuration, master, plans).identity != first.identity


def test_a_post_tool_may_not_overwrite_the_points_product(work):
    errand, configuration, master, _, plans = planned(write(work, post_output="x.txt"))
    with pytest.raises(HeimdallError, match="points' product"):
        planning.plan_post(errand, configuration, master, plans)


def test_no_post_tools_no_post_plan(work):
    errand, configuration, master, _, plans = planned(write(work, chain='["make"]'))
    assert planning.plan_post(errand, configuration, master, plans) is None


def test_a_pre_product_is_an_input_every_point_may_name(work):
    write(work, chain='[{ before = ["fetch"] }, "make"]', pre=True)
    done = run(work)
    assert done.returncode == 0, done.stdout + done.stderr
    shared = found(work, "pre/shared.txt")
    assert shared.read_text(encoding="utf-8") == "made before every point\n"
    assert found(work, "points/a/x.txt").read_text(encoding="utf-8") == "made\nmade before every point\n"
    errand = config.load(str(write(work, chain='[{ before = ["fetch"] }, "make"]', pre=True)))
    configuration = errand.pick(None)
    master = quantities.load_master(errand.assignment, errand.master_toml)
    points = sweep.points(errand, configuration)
    pre = planning.plan_pre(errand, configuration, master, points)
    plans = [tools.plan_point(errand, configuration, point, master, pre=pre) for point in points]
    assert pre.point.index == -1 and all(plan.upstream == [pre.identity] for plan in plans)


def test_a_failing_pre_stops_the_run(work):
    write(work, chain='[{ before = ["fetch"] }, "make"]', pre=True, fetch_mode="fail")
    done = run(work)
    assert done.returncode != 0
    assert not list((work / "results").glob("Demo/stages/*/points/*/x.txt"))           # no point ran


def test_a_point_may_not_be_named_pre(work):
    with pytest.raises(HeimdallError, match="named 'pre'"):                # sweep.points refuses it before planning
        planned(write(work, chain='[{ before = ["fetch"] }, "make"]', pre=True, first="pre"))


# ── plotmerge: one file for a sweep ───────────────────────────────────────────────────────────

LEGACY = Path(__file__).resolve().parents[2] / "tests" / "reference" / "legacy_run"

COPY = HEAD + """
import shutil
shutil.copy(args[0], args[-1])
"""

PLOTMERGE = '''[errand]
name = "stages"
assignment = "Demo"
configuration = "one"
events = 10
threads = 1

[cfgs.one]
serial = 1
points = "q"
chain = ["make", {{ after = ["bundle"] }}]

[tools.make]
uses       = "exec"
executable = "{copy}"
arguments  = ["{source}", "{{partial:output}}"]
consumes   = ["q"]
output     = "jets.yoda"

[tools.bundle]
uses   = "plotmerge"
input  = "jets.yoda"
output = "{target}"

[quantities.q]
points = [{{ tag = "a", value = 1 }}, {{ tag = "b", value = 2 }}]
'''


@pytest.mark.parametrize("target", ["sweep.root", "sweep.yoda"])
def test_plotmerge_puts_every_point_in_one_file(work, target):
    from support import apps
    if not (apps() / "App_yd2rt.exe").exists():
        pytest.skip("heimdall utils build --framework")
    (work / "copy.py").write_text(COPY, encoding="utf-8")         # named as the stdlib's: the staff runs with -P
    (work / "copy.py").chmod(0o755)
    (work / "configs" / "Demo" / "stages.toml").write_text(PLOTMERGE.format(
        copy=work / "copy.py", source=LEGACY / "mini_27x920_ep_MSTW.yoda", target=target), encoding="utf-8")
    done = run(work)
    assert done.returncode == 0, done.stdout + done.stderr
    merged = found(work, f"post/{target}")
    if target.endswith(".root"):
        uproot = pytest.importorskip("uproot")
        with uproot.open(merged) as f:
            assert {k.split("/")[0] for k in f.keys() if "/" in k} == {"a", "b"}
            assert f["a/photo_eic/d01-x01-y01"].values().sum() > 0 and "points.json;1" in f.keys()
    else:
        text = merged.read_text(encoding="utf-8")
        assert "/a/photo_eic/d01-x01-y01" in text and "/b/photo_eic/d01-x01-y01" in text
