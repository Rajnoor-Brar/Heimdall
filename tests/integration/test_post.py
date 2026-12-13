"""The post stage (P3 S3 row 3, V15) on fake complete points: a custom post tool is handed
points.json and the points' products, runs once, is skipped when nothing changed, and does not run
over a subset.
"""

from __future__ import annotations

import io
import json
import shutil
import sys
from pathlib import Path

import pytest

from runner import fileio, post, quantities, record, stopping, sweep, tools
from runner import identity
from runner.errors import HeimdallError
from runner.events import Bus
from runner.watch import PlainView

from support import apps  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tests" / "runner"))
from helpers import parse, raw  # noqa: E402

SCRIPT = """
import json, os, sys
manifest, output, *inputs = sys.argv[1:]
data = json.load(open(manifest))
results = data["roots"]["results"]                    # a product's path is relative to the results Run folder
points = data["points"]
json.dump({"inputs": inputs, "points": [{"name": p["name"], "pdf": p["values"]["pdf"]["tag"],
                                           "products": {k: os.path.join(results, v) for k, v in p["products"].items()},
                                           "complete": p["complete"]} for p in points]},
          open(output, "w"))
"""


def stage(scratch, name="poststage", **changes):
    script = scratch / "summary.py"
    script.write_text(SCRIPT, encoding="utf-8")
    changes = {"errand__name": name, "errand__cfgs__one__sweeps": ["pdf"], "errand__cfgs__one__post": ["summary"],
               "tools__summary": {"tool": "exec", "executable": sys.executable, "input": "jets.yoda",
                                  "output_file": "summary.json",
                                  "arguments": [str(script), "{points}", "{partial:output}", "{inputs}"]},
               **changes}
    data = raw(**{k: v for k, v in changes.items() if not k.startswith("tools__summary__")})
    for key, value in changes.items():
        if key.startswith("tools__summary__"):
            data["tools"]["summary"][key.removeprefix("tools__summary__")] = value
    errand = parse(data, scratch)
    configuration = errand.pick(None)
    master = quantities.load_master(errand.assignment, errand.master_toml)
    plans = []
    for point in sweep.points(errand, configuration):
        plan = tools.plan_point(errand, configuration, point, master)
        plan.identity = identity.identity(plan)
        plans.append(plan)
    shutil.rmtree(plans[0].folders.results, ignore_errors=True)
    shutil.rmtree(plans[0].folders.record, ignore_errors=True)
    return errand, configuration, master, plans


def complete(plans, errand, configuration):
    for plan in plans:
        product = next(i.path for i in plan.interfaces.values() if i.kind == "product")
        product.parent.mkdir(parents=True, exist_ok=True)
        product.write_text(f"yoda of {plan.point.name}\n", encoding="utf-8")
        record.complete_marker(plan).parent.mkdir(parents=True, exist_ok=True)
        record.complete_marker(plan).write_text(plan.identity + "\n", encoding="utf-8")
    fileio.write_atomic(record.manifest_file(plans), json.dumps(record.points_manifest(plans, errand, configuration), default=str))


def run_post(post_plan, plans, errand, configuration, rerun=False):
    out = io.StringIO()
    view, bus = PlainView(stream=out), Bus()
    bus.subscribe(view)
    ok = post.run(post_plan, plans, errand, configuration, bus=bus, stopper=stopping.Stopper(), rerun=rerun, say=bus.say)
    view.flush()                                                       # the view writes on its own thread (V32)
    return ok, out.getvalue()


def test_a_post_tool_gets_every_point_and_its_products(scratch):
    errand, configuration, master, plans = stage(scratch)
    complete(plans, errand, configuration)
    post_plan = post.plan(errand, configuration, master, plans)
    ok, said = run_post(post_plan, plans, errand, configuration)
    assert ok, said
    got = json.loads((post_plan.res / "summary.json").read_text(encoding="utf-8"))
    products = [str(next(i.path for i in p.interfaces.values() if i.kind == "product")) for p in plans]
    assert got["inputs"] == products                                  # {inputs}: every point, in point order
    assert [p["pdf"] for p in got["points"]] == ["MSTW08lo", "NNPDF23lo"]
    assert [p["products"]["jets.yoda"] for p in got["points"]] == products
    assert all(p["complete"] for p in got["points"])
    assert post_plan.res == plans[0].folders.results / "post" and record.is_complete(post_plan)


def test_the_post_stage_counts_its_tools_to_their_total(scratch):
    errand, configuration, master, plans = stage(scratch)
    complete(plans, errand, configuration)
    post_plan = post.plan(errand, configuration, master, plans)
    bus, events = Bus(), []
    bus.subscribe(lambda event: events.append(event) if event.get("k") == "step" else None)
    assert post.run(post_plan, plans, errand, configuration, bus=bus, stopper=stopping.Stopper(), rerun=False, say=bus.say)
    started = [e for e in events if e["name"] == "tools" and e["state"] == "started"]
    counted = [e["done"] for e in events if e["name"] == "tools" and e["state"] == "counted"]
    assert [(e["stage"], e["total"]) for e in started] == [("post", 1)] and counted == [1]
    assert events[-1]["name"] == "" and events[-1]["state"] == "ended" and events[-1]["line"] == "ok"   # the stage's block


def test_post_is_skipped_when_nothing_changed_and_reruns_when_a_point_did(scratch):
    errand, configuration, master, plans = stage(scratch)
    complete(plans, errand, configuration)
    first = post.plan(errand, configuration, master, plans)
    assert run_post(first, plans, errand, configuration)[0]
    ok, said = run_post(post.plan(errand, configuration, master, plans), plans, errand, configuration)
    assert ok and "skipped" in said
    plans[0].identity = "changed"
    assert post.plan(errand, configuration, master, plans).identity != first.identity


def test_post_does_not_run_over_a_subset(scratch):
    errand, configuration, master, plans = stage(scratch)
    complete(plans, errand, configuration)
    record.complete_marker(plans[1]).unlink()
    post_plan = post.plan(errand, configuration, master, plans)
    ok, said = run_post(post_plan, plans, errand, configuration)
    assert ok and "1 point(s) incomplete" in said
    assert not (post_plan.res / "summary.json").exists()


def test_a_post_tool_may_not_overwrite_the_points_product(scratch):
    errand, configuration, master, plans = stage(scratch, tools__summary__output_file="jets.yoda")
    with pytest.raises(HeimdallError, match="points' product"):
        post.plan(errand, configuration, master, plans)


def test_no_post_tools_no_post_plan(scratch):
    errand, configuration, master, plans = stage(scratch, errand__cfgs__one__post=[])
    assert post.plan(errand, configuration, master, plans) is None


# ── the pre stage ─────────────────────────────────────────────────────────────────────────────

PRE_SCRIPT = """
import sys
open(sys.argv[1], "w").write("made before every point\\n")
"""


def pre_stage(scratch, marker="first"):
    script = scratch / "pre.py"
    script.write_text(PRE_SCRIPT, encoding="utf-8")
    data = raw(errand__name="prestage", errand__cfgs__one__sweeps=["pdf"], errand__cfgs__one__pre=["fetch"],
               errand__cfgs__one__tools=[["pythia", "rivet"], "use"],
               tools__fetch={"tool": "exec", "executable": sys.executable, "output_file": "shared.txt",
                             "arguments": [str(script), "{partial:output}", marker]},
               tools__use={"tool": "exec", "executable": sys.executable, "input": "shared.txt",
                           "arguments": ["-c", "pass", "{input}"]})
    errand = parse(data, scratch)
    configuration = errand.pick(None)
    master = quantities.load_master(errand.assignment, errand.master_toml)
    points = sweep.points(errand, configuration)
    pre = post.plan_pre(errand, configuration, master, points)
    plans = [tools.plan_point(errand, configuration, point, master, pre=pre) for point in points]
    for plan in plans:
        plan.identity = identity.identity(plan)
    return errand, configuration, pre, plans


def test_a_pre_product_is_an_input_every_point_may_name(scratch):
    errand, configuration, pre, plans = pre_stage(scratch)
    shared = pre.interfaces["shared.txt"].path
    assert shared == pre.res / "shared.txt" and pre.res.name == "pre" and pre.point.index == -1
    for plan in plans:
        assert plan.rendered["use"].argv[-1] == str(shared) and plan.upstream == [pre.identity]
    other = pre_stage(scratch, marker="second")[3]
    assert other[0].identity != plans[0].identity                     # a changed pre reruns the points
    shutil.rmtree(pre.res, ignore_errors=True)
    shutil.rmtree(pre.out, ignore_errors=True)
    shutil.rmtree(record.record_dir(pre), ignore_errors=True)
    ok = post.run_pre(pre, errand, configuration, stopper=stopping.Stopper(), rerun=False)
    assert ok and shared.read_text(encoding="utf-8") == "made before every point\n" and record.is_complete(pre)


def test_a_failing_pre_stops_the_run(scratch):
    errand, configuration, pre, plans = pre_stage(scratch)
    pre.rendered["fetch"].argv = [sys.executable, "-c", "raise SystemExit(3)"]
    shutil.rmtree(pre.out, ignore_errors=True)
    shutil.rmtree(record.record_dir(pre), ignore_errors=True)
    out = io.StringIO()
    view, bus = PlainView(stream=out), Bus()
    bus.subscribe(view)
    assert not post.run_pre(pre, errand, configuration, bus=bus, stopper=stopping.Stopper(), rerun=True)
    view.flush()
    assert "── pre (before every point) ── FAILED [fetch]" in out.getvalue()


def test_a_point_may_not_be_named_pre(scratch):
    data = raw(errand__cfgs__one__sweeps=["pdf"], errand__cfgs__one__pre=["fetch"], quantities__pdf__tags=["pre", "x"],
               tools__fetch={"tool": "exec", "executable": sys.executable, "arguments": ["-c", "pass"]})
    errand = parse(data, scratch)
    configuration = errand.pick(None)
    with pytest.raises(HeimdallError, match="named 'pre'"):
        post.plan_pre(errand, configuration, quantities.load_master(errand.assignment, errand.master_toml),
                      sweep.points(errand, configuration))


def test_a_merger_in_post_is_refused_naming_combine_and_a_set(scratch):
    """One merge a job: combine merges the points in the record, a set's merge at drawing; post merges none."""
    errand, configuration, master, plans = stage(scratch, name="postmerge", errand__cfgs__one__post=["m"],
                                                 tools__m={"tool": "merge", "input": "jets.yoda", "output_file": "m.yoda"})
    with pytest.raises(HeimdallError, match=r"\[tools.m\] is merge, a merger, in post") as refused:
        post.plan(errand, configuration, master, plans)
    assert "combine = " in refused.value.hint and 'how = "combine"' in refused.value.hint


# ── plotmerge: one file for a sweep ───────────────────────────────────────────────────────────

LEGACY = REPO / "tests" / "reference" / "legacy_run"


@pytest.mark.skipif(not (apps() / "App_yd2rt.exe").exists(), reason="heimdall utils build --framework")
@pytest.mark.parametrize("target", ["sweep.root", "sweep.yoda"])
def test_plotmerge_puts_every_point_in_one_file(scratch, target):
    errand, configuration, master, plans = stage(scratch, name=f"plotmerge_{target.split('.')[1]}", errand__cfgs__one__post=["bundle"],
                                                 tools__bundle={"tool": "plotmerge", "input": "jets.yoda", "output_file": target})
    complete(plans, errand, configuration)
    for plan, name in zip(plans, ("mini_27x920_ep_MSTW.yoda", "mini_27x920_ep_NNLO.yoda")):
        shutil.copy(LEGACY / name, next(i.path for i in plan.interfaces.values() if i.kind == "product"))
    post_plan = post.plan(errand, configuration, master, plans)
    assert post_plan.rendered["bundle"].argv[3:5] == [f"{p.point.name}={next(i.path for i in p.interfaces.values() if i.kind == 'product')}"
                                                     for p in plans]
    ok, said = run_post(post_plan, plans, errand, configuration)
    assert ok, said
    merged = post_plan.res / target
    if target.endswith(".root"):
        uproot = pytest.importorskip("uproot")
        with uproot.open(merged) as f:
            assert {k.split("/")[0] for k in f.keys() if "/" in k} == {"MSTW08lo", "NNPDF23lo"}
            assert f["MSTW08lo/photo_eic/d01-x01-y01"].values().sum() > 0 and "points.json;1" in f.keys()
    else:
        text = merged.read_text(encoding="utf-8")
        assert "/MSTW08lo/photo_eic/d01-x01-y01" in text and "/NNPDF23lo/photo_eic/d01-x01-y01" in text
