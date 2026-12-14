"""framework/runner/stages.py: a job's stages walked in order, each an adapter giving one Outcome. The adapters are
replaced by recording fakes here; the real ones are run by every run, pause and stop test."""

from __future__ import annotations

from dataclasses import dataclass, field

import pytest

from runner.request import RunRequest
from runner import cli_parse, cli_plot, fileio, runs_recorder, session_plan, stages, stopping


@dataclass
class FakePlanned:
    """A planned run with what the walk reads of it: its plans, its combined groups and its post plan."""
    plans: list = field(default_factory=list)
    every: list = field(default_factory=list)
    combined: list = field(default_factory=lambda: ["group"])
    post: object = "post"
    pre: object = None
    written: bool = False


class Said:
    def __init__(self):
        self.lines = []

    def say(self, line):
        self.lines.append(line)


@pytest.fixture
def walk(monkeypatch):
    """The walk with each adapter a fake that records its stage and gives the Outcome `results` names (0 by default)."""
    called, results = [], {}
    for stage in stages.ADAPTERS:
        def fake(ctx, stage=stage):
            called.append(stage)
            return stages.Outcome(stage, results.get(stage, 0), f"{stage} said")
        monkeypatch.setattr(stages, f"run_{stage}", fake)
    monkeypatch.setattr(stages, "write_manifest", lambda ctx: None)
    stopper = stopping.Stopper()

    def run(names=stages.DEFAULT):
        ctx = stages.Context(FakePlanned(), stopper, Said(), runs_recorder.Tally())
        return ctx, stages.run_stages(ctx, frozenset(names))
    return run, called, results, stopper


def test_the_stages_are_walked_in_order(walk):
    run, called, _, _ = walk
    ctx, outcomes = run()
    assert called == ["pre", "points", "combine", "post", "stats", "plot"] and [o.stage for o in outcomes] == called
    assert ctx.finished and stages.code_of(ctx, outcomes) == 0


def test_a_halt_before_combine_is_code_6_and_runs_nothing_later(walk, monkeypatch):
    run, called, _, stopper = walk
    real = stages.run_points

    def points_then_stop(ctx):
        stopper.requested = True                  # a stop (Ctrl-C) during the points
        return real(ctx)
    monkeypatch.setattr(stages, "run_points", points_then_stop)
    ctx, outcomes = run()
    assert called == ["pre", "points"] and outcomes[-1].stage == "combine" and outcomes[-1].code == 6
    assert not ctx.finished and stages.code_of(ctx, outcomes) == 6


def test_a_failed_pre_stops_the_walk(walk):
    run, called, results, _ = walk
    results["pre"] = 1
    ctx, outcomes = run()
    assert called == ["pre"] and stages.code_of(ctx, outcomes) == 1 and not ctx.finished


def test_a_failed_post_does_not_stop_the_plot(walk):
    run, called, results, _ = walk
    results["post"] = 1
    ctx, outcomes = run()
    assert called == ["pre", "points", "combine", "post", "stats", "plot"] and ctx.finished


def test_a_stage_not_named_is_not_run_and_combine_needs_its_groups(walk):
    run, called, _, _ = walk
    run({"points", "plot"})
    assert called == ["points", "plot"]


def test_the_verdict_names_what_ran_never_what_was_asked(monkeypatch):
    """No pre or post tools and no combined group: nothing ran, said so, never `pre, post done`."""
    monkeypatch.setattr(stages, "write_manifest", lambda ctx: None)
    ctx = stages.Context(FakePlanned(combined=[], post=None), stopping.Stopper(), Said(), runs_recorder.Tally())
    outcomes = stages.run_stages(ctx, frozenset({"pre", "combine", "post"}))
    assert [(o.stage, o.ran) for o in outcomes] == [("pre", False), ("post", False)]
    assert ctx.verdict == "nothing to run: pre, combine, post have no work here" and ctx.finished


# ── heimdall u-res stats, and the targets plot, stats and report take ───────────────────────────────────

@pytest.fixture
def results(scratch, monkeypatch):
    """A scratch results tree: an errand's two Runs, each with its plot document, and the errand's own document."""
    for var, name in (("HEIMDALL_RECORDS", "records"), ("HEIMDALL_CACHE", "cache"), ("HEIMDALL_RESULTS", "results")):
        monkeypatch.setenv(var, str(scratch / name))
    for folder in ("Demo/jets/01_pdf", "Demo/jets/02_energies", "Demo/jets"):
        (scratch / "results" / folder).mkdir(parents=True, exist_ok=True)
        (scratch / "results" / folder / "plot.toml").write_text("", encoding="utf-8")
    (scratch / "records" / "Demo" / "jets").mkdir(parents=True)
    return scratch / "results"


def test_stats_is_a_command_of_targets(results):
    args = cli_parse.parse(["u-res", "stats", "Demo/jets/01_pdf", "Demo/jets", "--sets", "a,b", "--restat"])
    assert (args.command, args.targets, args.draw_sets, args.restat) == ("stats", ["Demo/jets/01_pdf", "Demo/jets"], "a,b", True)


def test_each_target_form_names_its_documents(results):
    from runner import cli_plot
    run, other, own = (results / f / "plot.toml" for f in ("Demo/jets/01_pdf", "Demo/jets/02_energies", "Demo/jets"))
    assert cli_plot.plot_documents(["Demo/jets/01_pdf"]) == [run]
    assert cli_plot.plot_documents(["Demo/jets"]) == [run, other]                       # each of its Runs, in serial order
    assert cli_plot.plot_documents(["Demo/jets/across"]) == [own]
    assert cli_plot.plot_documents([str(run.parent)]) == [run.resolve()]                # a folder holding a plot.toml
    assert cli_plot.plot_documents(["Demo/jets/02_energies", "Demo/jets"]) == [other, run]   # each once, in order named


def test_a_target_that_is_no_run_is_refused_with_the_way_on(results):
    from runner.errors import HeimdallError
    with pytest.raises(HeimdallError, match="Demo/none has no Runs under results/") as caught:
        cli_plot.plot_documents(["Demo/none"])
    assert caught.value.hint == "heimdall run Demo/none makes one"
    with pytest.raises(HeimdallError, match="is not a Run") as caught:
        cli_plot.plot_documents(["points/a/jets.yoda"])
    assert "heimdall u-res overlay" in caught.value.hint
    with pytest.raises(HeimdallError, match="is not a Run"):
        cli_plot.plot_documents(["Demo"])


def test_a_mistyped_run_is_no_run_and_its_nearest_are_named(results):
    from runner.errors import HeimdallError
    with pytest.raises(HeimdallError, match="no Run Demo/jets/01_pfd") as caught:
        cli_plot.plot_documents(["Demo/jets/01_pfd"])
    assert caught.value.hint == "did you mean 'Demo/jets/01_pdf'?"
    with pytest.raises(HeimdallError, match="no Run Demo/jets/09_zzzzzzzz") as caught:
        cli_plot.plot_documents(["Demo/jets/09_zzzzzzzz"])
    assert caught.value.hint == "its Runs: Demo/jets/01_pdf, Demo/jets/02_energies"
    missing = results / "Demo/jets/01_pfd/plot.toml"                                    # a document path that names nothing
    with pytest.raises(HeimdallError, match="no Run Demo/jets/01_pfd"):
        cli_plot.plot_documents([str(missing)])
    with pytest.raises(HeimdallError, match="is not there, and not a Run's"):
        cli_plot.plot_documents([str(results.parent / "elsewhere" / "plot.toml")])


# ── --stages on run, plot and stats ───────────────────────────────────────────────────────────────

def test_each_command_runs_its_own_stage_unless_stages_names_others(results):
    from runner.errors import HeimdallError
    assert cli_plot.document_stages(cli_parse.parse(["plot", "Demo/jets/01_pdf"])) == {"plot"}
    assert cli_plot.document_stages(cli_parse.parse(["u-res", "stats", "Demo/jets/01_pdf"])) == {"stats"}
    assert cli_plot.document_stages(cli_parse.parse(["plot", "Demo/jets/01_pdf", "--stages", "stats,plot"])) == {"plot", "stats"}
    assert cli_plot.document_stages(cli_parse.parse(["u-res", "report", "Demo/jets/01_pdf"])) == {"report"}
    assert cli_plot.document_stages(cli_parse.parse(["u-res", "report", "Demo/jets/01_pdf", "--stages", "plot,stats,report"])) == \
        {"plot", "stats", "report"}
    assert session_plan.stages_of(RunRequest.of(cli_parse.parse(["run", "Demo/jets"]))) == stages.DEFAULT
    assert session_plan.stages_of(RunRequest.of(cli_parse.parse(["run", "Demo/jets", "--stages", "post"]))) == {"post"}
    with pytest.raises(HeimdallError, match="points is not a stage of a plot document"):
        cli_plot.document_stages(cli_parse.parse(["plot", "Demo/jets/01_pdf", "--stages", "points"]))
    with pytest.raises(HeimdallError, match="this job's stages have no stats"):
        cli_plot.document_stages(cli_parse.parse(["plot", "Demo/jets/01_pdf", "--restat"]))
    for gone in ("--only", "--no-plot", "--no-stats"):
        with pytest.raises(SystemExit):
            cli_parse.parse(["run", "Demo/jets", gone, *(["post"] if gone == "--only" else [])])
    for gone in ("--stats-only", "--no-stats", "--replot"):
        with pytest.raises(SystemExit):
            cli_parse.parse(["plot", "Demo/jets/01_pdf", gone])


def test_an_old_jobs_command_line_that_no_longer_parses_is_refused_untranslated():
    from runner import cli_runs
    from runner.errors import HeimdallError
    with pytest.raises(HeimdallError, match=r"job \[1\] r1 was started by an older Heimdall: its command line no longer "
                                            r"parses \(unrecognized arguments: --no-plot\)") as caught:
        cli_runs.unparsed(["run", "Demo/jets", "--no-plot"], "[1] r1")
    assert caught.value.hint == "run it anew: heimdall run Demo/jets"
    cli_runs.unparsed(["run", "Demo/jets", "--stages", "post"], "[1] r1")


def test_the_across_document_the_cluster_scripts_and_a_sets_stamp_are_written_whole():
    """V444: each of these writers goes through a temporary file and a rename (fileio.write_atomic),
    and a set's stamp is taken out before the set is measured, put in last. Read from their source: their tests run
    them, and these say how they write."""
    import inspect
    from runner import cluster, measure, plotdoc
    across = inspect.getsource(plotdoc.write_across)
    assert "fileio.write_atomic(target" in across and "target.write_text" not in across
    assert "write_text(" not in inspect.getsource(cluster)
    tables = inspect.getsource(measure._tables)
    assert "fileio.write_atomic(numbers / statstable.STAMP" in tables and ".write_text(" not in tables
    assert tables.index("stamped.unlink(missing_ok=True)") < tables.index("plot._clear(numbers)") \
        < tables.index("statstable.set_tables(") < tables.index("fileio.write_atomic(numbers")
