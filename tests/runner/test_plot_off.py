"""Plotting's off switch (round 49, design 23 P3): plot and stats are on by default, and each documented form leaves
them out: `[errand] stages`, a configuration's own `stages`, `heimdall run --stages`; stats alone off; a run without
them still writes its plot document and says how to draw it (docs/stable/guide/plots.md)."""

from __future__ import annotations

import pytest

from runner import config, paths, runs_recorder, session_plan, stages, stopping
from runner.request import RunRequest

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


class _Said:
    def __init__(self):
        self.lines = []

    def say(self, line):
        self.lines.append(line)


def test_a_run_without_them_draws_nothing_writes_its_document_and_says_how_to_draw(work, monkeypatch):
    called, written = [], []
    for stage in stages.ADAPTERS:
        monkeypatch.setattr(stages, f"run_{stage}", lambda ctx, stage=stage: called.append(stage) or stages.Outcome(stage, 0, ""))
    monkeypatch.setattr(stages, "write_manifest", lambda ctx: None)
    monkeypatch.setattr(stages, "_document", lambda ctx: written.append(True) or "plot.toml")
    path = work / "configs" / "Demo" / "off.toml"
    path.write_text(ERRAND.format(errand=f"stages = {OFF}", cfg=""), encoding="utf-8")
    planned = session_plan.build_plans(RunRequest(config=str(path)), None)
    said = _Said()
    ctx = stages.Context(planned, stopping.Stopper(), said, runs_recorder.Tally())
    stages.run_stages(ctx, session_plan.stages_of(RunRequest(config=str(path)), planned.configuration))
    assert "plot" not in called and "stats" not in called and written
    assert any(line.startswith("plot: not drawn (no plot stage): heimdall plot Demo/off/") for line in said.lines)
