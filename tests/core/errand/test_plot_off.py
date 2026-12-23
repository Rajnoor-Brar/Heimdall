"""Plotting's off switch (round 49, design 23 P3): plot and stats are on by default, and each documented form leaves
them out: `[errand] stages`, a configuration's own `stages`, `heimdall run --stages`; stats alone off; a run without
them still writes its plot document and says how to draw it (docs/stable/guide/plots.md)."""

from __future__ import annotations

import pytest

from core.errand import config
from core.primitives import paths
from core.tools import graph
from core.tools import planning as session_plan
from core.tools.request import RunRequest
from work_stub import Work

ERRAND = '''[errand]
name = "off"
assignment = "Demo"
configuration = "one"
events = 10
threads = 1
{errand}

[cfgs.one]
serial = 1
points = "q"
chain  = ["make"]
{cfg}

[tools.make]
uses       = "exec"
executable = "/bin/true"
arguments  = ["{{partial:output}}"]
consumes   = ["q"]
output     = "x.txt"

[quantities.q]
points = [{{ tag = "a", value = 1 }}]
'''

OFF = '["pre", "points", "combine", "post"]'


@pytest.fixture
def work(scratch, monkeypatch):
    root = scratch / "w"
    (root / "configs" / "Demo").mkdir(parents=True)
    (root / "heimdall.toml").write_text('[work]\nname = "t"\n', encoding="utf-8")
    for var, value in (("HEIMDALL_WORK", root), ("HEIMDALL_RECORDS", root / "records"), ("HEIMDALL_CACHE", root / "cache"),
                       ("HEIMDALL_RESULTS", root / "results")):
        monkeypatch.setenv(var, str(value))
    monkeypatch.delenv("HEIMDALL_CONFIGS", raising=False)
    paths.reset()
    yield root
    paths.reset()


def stages_of(work, errand: str = "", cfg: str = "", given: str | None = None) -> frozenset:
    path = work / "configs" / "Demo" / "off.toml"
    path.write_text(ERRAND.format(errand=errand, cfg=cfg), encoding="utf-8")
    return session_plan.stages_of(RunRequest(config=str(path), stages=given), config.load(str(path)).pick(None))


def test_plot_and_stats_are_on_by_default(work):
    assert {"plot", "stats"} <= stages_of(work) and "report" not in stages_of(work)


@pytest.mark.parametrize("errand, cfg, given", [
    (f"stages = {OFF}", "", None),                       # for every configuration of the file
    ("", f"stages = {OFF}", None),                       # for one configuration
    ("", "", "pre,points,combine,post"),                 # for one job
])
def test_each_documented_form_leaves_plot_and_stats_out(work, errand, cfg, given):
    assert stages_of(work, errand, cfg, given) == frozenset({"pre", "points", "combine", "post"})


def test_stats_alone_off(work):
    names = stages_of(work, 'stages = ["pre", "points", "combine", "post", "plot"]')
    assert "plot" in names and "stats" not in names


def _document_tasks(work, errand: str, given: str | None = None) -> list:
    path = work / "configs" / "Demo" / "off.toml"
    path.write_text(ERRAND.format(errand=errand, cfg=""), encoding="utf-8")
    request = RunRequest(config=str(path), stages=given)
    planned = session_plan.build_plans(request, None)
    built = graph.build(planned, session_plan.stages_of(request, planned.configuration), aer="Demo/off/01_one")
    return [(t.name, t.stage, t.spec.argv[-1]) for t in built.tasks if t.stage in ("stats", "plot", "report")]


@pytest.mark.parametrize("errand, given, tasks", [
    (f"stages = {OFF}", None, [("document", "plot", "--document")]),                  # none of them: the document
    ("", None, [("stats", "stats", "Demo/off/01_one"), ("plot", "plot", "Demo/off/01_one")]),
    ("", "points", []),                                                                 # no post: nothing (today's)
    ('library = "fill_only"\n' + f"stages = {OFF}", None, []),                         # a fill_only run: nothing
])
def test_a_run_of_points_and_post_without_them_has_its_document_task(work, errand, given, tasks):
    """Today's `stages.say_not_drawn` (round 65 P10d5): its rule is the graph's `document` task's."""
    assert _document_tasks(work, errand, given) == tasks


def test_a_run_without_them_draws_nothing_writes_its_document_and_says_how_to_draw(scratch):
    """Today's case through the stages, on the new staff (round 65 P10d5): the launch says how to draw, the `document`
    task writes plot.toml and draws nothing."""
    w = Work(scratch, cluster_lines='time = "00:10:00"\n\n[plot]\ndraw = ["totality"]\n')
    done = w.heimdall("run", "P/c", "--stages", "pre,points,combine,post", "--wait")
    assert done.returncode == 0, done.stdout[-3000:] + done.stderr[-3000:]
    assert "  plot: not drawn (no plot stage): heimdall draw P/c/01_three draws it" in done.stdout.splitlines()
    results = w.root / "results" / "P" / "c" / "01_three"
    assert (results / "plot.toml").is_file()
    assert not [p for p in results.rglob("*") if p.suffix in (".pdf", ".png", ".svg")]
    again = w.heimdall("run", "P/c/01_three", "--why")          # the Run named: its snapshot read from configs/
    assert again.returncode == 0, again.stdout[-3000:] + again.stderr[-3000:]
    assert f"as it ran ({w.root / 'records' / 'P' / 'c' / '01_three' / 'configs'})" in again.stderr
