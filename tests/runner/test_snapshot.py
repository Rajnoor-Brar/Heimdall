"""A run's snapshot and its record (V158): records/<run>/config/ holds the config a run ran with; a record names
where a config goes (`heimdall run|plot|status <P>/<run>/<NN_cfg>`), plans to the identities its points ran with,
and its pages are drawn as it recorded them, whatever the config says today."""

from __future__ import annotations

import argparse
import json
import os
import tomllib

import pytest


from runner import (
    cli, library, paths, plot_checks, plot_data, record, record_snapshot, session, session_plan, stages)
from runner import cli_parse, cli_plot, fileio
from runner.request import RunRequest
from runner.errors import HeimdallError


@pytest.fixture
def trees(scratch, monkeypatch):
    monkeypatch.setenv("HEIMDALL_RECORDS", str(scratch / "records"))
    monkeypatch.setenv("HEIMDALL_CACHE", str(scratch / "cache"))
    monkeypatch.setenv("HEIMDALL_RESULTS", str(scratch / "results"))
    monkeypatch.delenv("HEIMDALL_CONFIGS", raising=False)
    return scratch


def planned(name: str, key: str, sets=()):
    return session_plan.build_plans(RunRequest(config=name, overrides=tuple(sets)), key)


def finished(plan) -> None:
    """A point as a completed run leaves it: its YODA and its records (a pooled point's in its entry, which the Run links)."""
    if plan.library:
        library.link(plan)
    plan.res.mkdir(parents=True, exist_ok=True)
    plot_data.yoda_of(plan).write_text("# a YODA\n", encoding="utf-8")
    fileio.write_atomic(record.complete_marker(plan), record.marker_text(plan) + "\n")


def recorded_run(name: str, key: str, sets=()):
    """A configuration run and recorded: its points.json, its points complete, its snapshot."""
    p = planned(name, key, sets)
    for plan in p.every:
        finished(plan)
    fileio.write_atomic(record.manifest_file(p.every), json.dumps(record.points_manifest(p.every, p.errand, p.configuration)))
    record_snapshot.write_snapshot(p.errand, p.configuration, p.every)
    return p


def documented(p) -> None:
    """A recorded configuration's plot document, written as a run writes it."""
    stages.write_documents(p.errand, p.configuration, plot_data.recorded(p.errand, p.configuration))


def snapshot_part(folder, pattern="*") -> list[str]:
    """config/'s snapshot: snapshot.toml and the config files under their Assignment, not what the Run was given."""
    given = {record_snapshot.BASELINE, *(d.name for d in folder.iterdir() if (d / record_snapshot.POINT).is_file())}
    return sorted(str(rel) for f in folder.rglob(pattern) if f.is_file()
                  and (rel := f.relative_to(folder)).parts[0] not in given and ".base." not in rel.name)


def test_a_snapshot_holds_what_the_run_read(trees):
    p = recorded_run("Demo/jets", "pdf", ["errand.events=300"])
    folder = p.every[0].folders.config
    assert snapshot_part(folder) == [".presets/default.toml", "Demo/ep.cmnd", "Demo/jets.toml", "snapshot.toml"]
    meta = tomllib.loads((folder / record_snapshot.SNAPSHOT).read_text(encoding="utf-8"))
    assert meta["snapshot"]["config"] == "Demo/jets" and meta["snapshot"]["configuration"] == "pdf"
    assert meta["snapshot"]["sets"] == ["errand.events=300"] and set(meta["files"]) == {"Demo/jets.toml", "Demo/ep.cmnd", ".presets/default.toml"}
    assert (folder / "Demo" / "jets.toml").read_bytes() == p.errand.path.read_bytes()


def test_a_record_plans_to_the_identities_its_points_ran_with(trees, monkeypatch):
    """The snapshot's cards are where configs/ was: Pythia's argv names them, and the identity reads them as
    {work}/configs/… (identity_texts), so `heimdall run RECORD` finds every point complete."""
    p = recorded_run("Demo/jets", "pdf", ["errand.events=300"])
    rel = str(p.every[0].folders.record.relative_to(paths.records_root()))
    args = argparse.Namespace(command="run", config=rel, configuration=None, overrides=[])
    monkeypatch.setenv("HEIMDALL_CONFIGS", os.environ.get("HEIMDALL_CONFIGS", ""))      # opened() sets it: undone after
    assert cli.opened(args) == p.every[0].folders.record
    assert (args.config, args.configuration, args.overrides) == ("Demo/jets", "pdf", ["errand.events=300"])
    assert paths.configs_root() == p.every[0].folders.config
    again = planned(args.config, args.configuration, args.overrides)
    assert again.errand.path.is_relative_to(p.every[0].folders.config)
    assert [plan.identity for plan in again.every] == [plan.identity for plan in p.every]
    assert all(record.is_complete(plan) for plan in again.every)
    assert record_snapshot.write_snapshot(again.errand, again.configuration, again.every) is None  # its own: nothing written


def test_a_record_is_named_by_its_folder_or_a_path(trees):
    p = recorded_run("Demo/jets", "pdf")
    folder = p.every[0].folders.record
    rel = str(folder.relative_to(paths.records_root()))
    assert record_snapshot.record_of(rel) == folder
    assert record_snapshot.record_of(str(p.every[0].folders.results)) == folder                  # results/'s twin
    assert record_snapshot.record_of(str(folder / "points")) == folder
    assert record_snapshot.record_of("Demo/jets") is None and record_snapshot.record_of("Demo/x/y.toml") is None
    (folder / "config" / record_snapshot.SNAPSHOT).unlink()
    with pytest.raises(HeimdallError, match="has no snapshot") as refused:
        record_snapshot.record_of(rel)
    assert refused.value.hint == "run its errand file again: the Run it makes keeps one"


def test_a_record_is_drawn_as_it_was_recorded(trees):
    """plot_data.recorded: points.json's points, complete when their .complete holds the identity it names; no
    tool is planned. A point since run with other inputs is not the record's."""
    p = recorded_run("Demo/jets", "pdf")
    members = plot_data.recorded(p.errand, p.configuration)
    assert [m.point.name for m in members] == [plan.point.name for plan in p.every]
    assert [m.yoda for m in members] == [plot_data.yoda_of(plan) for plan in p.every]
    assert plot_data.drawable(members) == (members, [])
    fileio.write_atomic(record.complete_marker(p.every[1]), "another identity\n")
    assert [m.point.name for m in plot_data.drawable(plot_data.recorded(p.errand, p.configuration))[0]] == \
        [plan.point.name for plan in p.every if plan is not p.every[1]]


def test_the_live_config_draws_recorded_points_and_names_those_that_changed(trees):
    """A point complete with another identity than today's plan (a card changed, a stack rebuilt) is drawn
    as recorded, and named; one never complete is not drawn."""
    recorded_run("Demo/jets", "pdf")
    now = planned("Demo/jets", "pdf", ["errand.events=999"])                 # another identity for every point
    (now.every[0].folders.points / now.every[0].point.name / ".complete").unlink()   # through the Run's link, if pooled
    drawn, other = plot_data.drawable(now.every)
    assert [p.point.name for p in drawn] == [p.point.name for p in now.every[1:]] and other == drawn


def test_a_snapshot_holds_every_file_the_run_imports(scratch, monkeypatch):
    """An import with no [errand] of its own (a project's common.toml) is copied too, with what it imports:
    found on a real study's work dir, whose snapshot missed its common.toml at first."""
    work = scratch / "w"
    (work / "configs" / "P").mkdir(parents=True)
    (work / "heimdall.toml").write_text('[work]\nname = "t"\n', encoding="utf-8")
    for var, value in (("HEIMDALL_WORK", work), ("HEIMDALL_RECORDS", work / "records"), ("HEIMDALL_CACHE", work / "cache"),
                       ("HEIMDALL_RESULTS", work / "results")):
        monkeypatch.setenv(var, str(value))
    monkeypatch.delenv("HEIMDALL_CONFIGS", raising=False)
    paths.reset()
    try:
        configs = work / "configs" / "P"
        (configs / "base.toml").write_text('[file]\n\n[quantities.q]\npoints = [{ tag = "a", value = 1 }, '
                                           '{ tag = "b", value = 2 }]\n', encoding="utf-8")
        (configs / "common.toml").write_text('[file]\nimport = ["base"]\n\n[tools.x]\nuses = "exec"\n'
                                             'executable = "path:true"\nconsumes = ["q"]\n', encoding="utf-8")
        (configs / "run.toml").write_text('[file]\nimport = ["common"]\n\n[errand]\nname = "r"\nassignment = "P"\n'
                                          'configuration = "c"\nevents = 1\nchain = ["x"]\n\n'
                                          '[cfgs.c]\npoints = "q"\n', encoding="utf-8")
        from runner import config
        errand = config.load("P/run")
        assert errand.imported == [(configs / "common.toml").resolve(), (configs / "base.toml").resolve()]
        p = planned("P/run", "c")
        folder = record_snapshot.write_snapshot(p.errand, p.configuration, p.every)
        assert snapshot_part(folder, "*.toml") == [".presets/default.toml", "P/base.toml", "P/common.toml", "P/run.toml", "snapshot.toml"]
    finally:
        paths.reset()



def test_an_errand_file_given_by_path_takes_what_is_beside_it(scratch, monkeypatch):
    """An errand file outside configs/ (./elsewhere/run.toml) goes into its snapshot under its assignment, and the
    files beside it it read (its import) beside it, so a run from the record finds them where it did."""
    work = scratch / "w"
    elsewhere = work / "elsewhere"
    elsewhere.mkdir(parents=True)
    (work / "configs").mkdir()
    (work / "heimdall.toml").write_text('[work]\nname = "t"\n', encoding="utf-8")
    for var, value in (("HEIMDALL_WORK", work), ("HEIMDALL_RECORDS", work / "records"), ("HEIMDALL_CACHE", work / "cache"),
                       ("HEIMDALL_RESULTS", work / "results")):
        monkeypatch.setenv(var, str(value))
    monkeypatch.delenv("HEIMDALL_CONFIGS", raising=False)
    paths.reset()
    try:
        (elsewhere / "common.toml").write_text('[file]\n\n[quantities.q]\npoints = [{ tag = "a", value = 1 }]\n\n'
                                               '[tools.x]\nuses = "exec"\nexecutable = "path:true"\nconsumes = ["q"]\n',
                                               encoding="utf-8")
        (elsewhere / "run.toml").write_text('[file]\nimport = ["common"]\n\n[errand]\nname = "r"\nassignment = "P"\n'
                                            'configuration = "c"\nevents = 1\nchain = ["x"]\n\n[cfgs.c]\npoints = "q"\n', encoding="utf-8")
        p = planned(str(elsewhere / "run.toml"), "c")
        folder = record_snapshot.write_snapshot(p.errand, p.configuration, p.every)
        assert snapshot_part(folder, "*.toml") == [".presets/default.toml", "P/common.toml", "P/run.toml", "snapshot.toml"]
    finally:
        paths.reset()

def test_heimdall_plot_takes_a_run_or_an_errand_to_its_documents(trees, capsys):
    """V165: a Run without a plot document gets one, from its snapshot, the first time it is drawn; then the Run, and
    its errand (each of its Runs), name that document."""
    from runner import plotdoc
    p = recorded_run("Demo/jets", "pdf")
    rel = str(p.every[0].folders.record.relative_to(paths.records_root()))
    (target,) = cli_plot.plot_documents([rel])
    assert target == p.every[0].folders.results / plotdoc.FILE and "from its snapshot" in capsys.readouterr().err
    assert plotdoc.find(rel) == target and plotdoc.find(str(p.every[0].folders.results)) == target
    assert target in cli_plot.plot_documents(["Demo/jets"])
    doc, kept, members = plotdoc.load(target)
    assert kept.key == "pdf" and len(members) == len(p.every) and plot_data.drawable(members)[0] == members


def test_plot_plan_on_a_run_without_a_document_writes_nothing(trees, capsys):
    """--plan draws nothing and writes nothing: a Run with no plot document says the document it would write, and its
    results/ folder is left as it was (round 08's dry run wrote 42 files this way)."""
    from runner import plotdoc
    p = recorded_run("Demo/jets", "pdf")
    rel = str(p.every[0].folders.record.relative_to(paths.records_root()))
    results = p.every[0].folders.results
    before = sorted(results.rglob("*")) if results.exists() else []
    assert cli_plot.plot_documents([rel], plan=True) == []
    assert cli.main(["plot", rel, "--plan", "--plain"]) == 0
    assert (sorted(results.rglob("*")) if results.exists() else []) == before
    assert not (results / plotdoc.FILE).exists()
    err = capsys.readouterr().err
    assert f"would write {results / plotdoc.FILE}" in err and "wrote" not in err.replace("would write", "")


def test_style_sync_takes_the_configs_plot_into_the_documents(trees, capsys):
    """V166: `heimdall plot <A>/<E>/<R> --with CONFIG --keep style`: the document's [plot] becomes the config's, what
    the run knows untouched; --plan writes nothing; <A>/<E> keeps it in each of its Runs."""
    import tomllib
    from runner import plotdoc
    p = recorded_run("Demo/jets", "pdf")
    rel = str(p.every[0].folders.record.relative_to(paths.records_root()))
    documented(p)
    target = p.every[0].folders.results / plotdoc.FILE
    plotdoc.write_chosen(target, {**plotdoc.load(target)[0].plot, "titles": {"top_center": "mine"}}, {})
    members = tomllib.loads(target.read_text(encoding="utf-8"))["members"]
    capsys.readouterr()
    args = cli_parse.parse(["plot", rel, "--with", "Demo/jets", "--keep", "style", "--plan"])
    assert cli_plot.keep_styles(args) == 0
    assert f"would keep {rel}: [plot].titles" in capsys.readouterr().out and plotdoc.load(target)[0].plot["titles"] == {"top_center": "mine"}
    args.plan = False
    assert cli_plot.keep_styles(args) == 0 and "titles" not in plotdoc.load(target)[0].plot
    assert tomllib.loads(target.read_text(encoding="utf-8"))["members"] == members
    capsys.readouterr()
    assert cli_plot.keep_styles(cli_parse.parse(["plot", "Demo/jets", "--with", "Demo/jets", "--keep", "style"])) == 0
    assert f"same    {rel}" in capsys.readouterr().out
    with pytest.raises(cli.HeimdallError, match="--keep style keeps a --with file's style"):
        cli_plot.cmd_plot(cli_parse.parse(["plot", rel, "--keep", "style"]))


def test_style_sync_takes_the_configs_ranking(trees, capsys):
    """A document's [ranking] is the config's after --keep style, as its [plot] and [stats] are, and --plan names it."""
    from runner import plotdoc
    p = recorded_run("Demo/jets", "pdf")
    rel = str(p.every[0].folders.record.relative_to(paths.records_root()))
    documented(p)
    target = p.every[0].folders.results / plotdoc.FILE
    doc = plotdoc.load(target)[0]
    plotdoc.write_chosen(target, plotdoc.unpreset(doc, "plot", doc.plot), plotdoc.unpreset(doc, "stats", doc.stats),
                         ranking={"over_objects": "linear"})                    # its own tables, as a sync writes them
    assert plotdoc.ranking_chosen(plotdoc.load(target)[0]) == {"over_objects": "linear"}          # its own; the preset's under it
    capsys.readouterr()
    args = cli_parse.parse(["plot", rel, "--with", "Demo/jets", "--keep", "style", "--plan"])
    assert cli_plot.keep_styles(args) == 0
    assert f"would keep {rel}: [ranking]" in capsys.readouterr().out and plotdoc.ranking_chosen(plotdoc.load(target)[0]) == {"over_objects": "linear"}
    args.plan = False
    assert cli_plot.keep_styles(args) == 0 and plotdoc.ranking_chosen(plotdoc.load(target)[0]) == {}


def test_a_document_names_its_presets_and_is_read_with_them_as_they_are_now(trees, monkeypatch, tmp_path):
    """A plot document keeps its config's own choices and names its presets ([source] presets); it is read with them
    laid under, as they are in the checkout. A document with no such key reads as the default's; false, none. The
    record's snapshot keeps the presets the run read, and a run from it reads that copy."""
    import tomllib
    from runner import config, config_imports, plotdoc
    from stats import presets
    p = recorded_run("Demo/jets", "pdf")
    documented(p)
    target = p.every[0].folders.results / plotdoc.FILE
    data = tomllib.loads(target.read_text(encoding="utf-8"))
    assert data["source"]["presets"] == ["heimdall:default"] and "metrics" not in data.get("stats", {})
    doc = plotdoc.load(target)[0]
    assert doc.stats["metrics"] == list(presets.stats_metrics()) and doc.included["stats.metrics"] == "heimdall:default"

    now = tmp_path / "presets_now"                                # the preset as it is in the checkout now
    now.mkdir()
    (now / "default.toml").write_text('[stats]\nmetrics = ["chi2"]\n', encoding="utf-8")
    monkeypatch.setattr(config_imports, "presets_root", lambda: now)
    assert plotdoc.load(target)[0].stats["metrics"] == ["chi2"]
    monkeypatch.undo()

    def written(presets_key):
        source = {k: v for k, v in data["source"].items() if k != "presets"}
        fileio.write_atomic(target, plotdoc.tomli_w.dumps({**data, "source": {**source, **presets_key}}))
        return plotdoc.load(target)[0]
    assert written({}).stats["metrics"] == list(presets.stats_metrics())          # written before presets were
    off = written({"presets": False})
    assert "metrics" not in off.stats and off.included == {}

    folder = p.every[0].folders.config
    kept = folder / config_imports.SNAPSHOT_PRESETS / "default.toml"
    assert kept.read_bytes() == (config_imports.presets_root() / "default.toml").read_bytes()
    with paths.configs_at(folder):
        assert config_imports.preset_path("heimdall:default", "here") == kept


def test_an_event_count_is_a_tag():
    from runner.config_model import count_name
    assert [count_name(n) for n in (10_000_000, 100_000, 10_000, 1_500_000, 2_000_000_000, 500, 1234)] == \
        ["10M", "100k", "10k", "1.5M", "2G", "500", "1.23k"]               # one tag: a folder's and a document's


def test_a_sync_keeps_a_runs_own_totality(trees, capsys):
    """V167, V171 (found moving a real study): --keep style takes the config's [plot] and picks, but the totality
    set is the run's own, from its document's axes (the plot_points it ran with), not today's config's."""
    import tomllib
    import tomli_w
    from runner import plotdoc, sweep_sets
    p = recorded_run("Demo/jets", "pdf")
    rel = str(p.every[0].folders.record.relative_to(paths.records_root()))
    documented(p)
    target = p.every[0].folders.results / plotdoc.FILE
    data = tomllib.loads(target.read_text(encoding="utf-8"))
    data["axes"]["plot_points"] = ["pdf"]                       # as if it had run with other plot_points
    target.write_text(tomli_w.dumps(data), encoding="utf-8")
    assert cli_plot.keep_styles(cli_parse.parse(["plot", rel, "--with", "Demo/jets", "--keep", "style"])) == 0
    doc, kept, members = plotdoc.load(target)
    assert "titles" not in doc.plot and doc.plot["sets"]["totality"] == sweep_sets.totality(kept, members) == {"pages": {"pdf": "all"}}


def test_a_documents_members_name_their_values_by_tag_so_its_points_may_move(trees):
    """A member names each value by its tag, and [axes].fixed too: reordering [quantities.<q>].points leaves every
    member's value as it was, and a point taken out leaves its members out of the drawing, said, the rest drawn."""
    import tomllib
    import tomli_w
    from runner import plotdoc
    from runner.sweep import label_of
    p = recorded_run("Demo/jets", "pdf")
    documented(p)
    target = p.every[0].folders.results / plotdoc.FILE
    data = tomllib.loads(target.read_text(encoding="utf-8"))
    tags = [row["tag"] for row in data["quantities"]["pdf"]["points"]]
    assert len(tags) > 1 and all(m["values"]["pdf"] in tags and m["choice"]["pdf"] in tags for m in data["members"].values())
    assert data["axes"]["fixed"] and all(isinstance(v, str) for v in data["axes"]["fixed"].values())   # pdf fixes its energies
    doc, _, members = plotdoc.load(target)
    before = {m.point.name: label_of(doc.quantities["pdf"], m.values["pdf"]) for m in members}
    data["quantities"]["pdf"]["points"].reverse()
    target.write_text(tomli_w.dumps(data), encoding="utf-8")
    doc, _, members = plotdoc.load(target)
    assert {m.point.name: label_of(doc.quantities["pdf"], m.values["pdf"]) for m in members} == before and not doc.left
    gone = data["quantities"]["pdf"]["points"].pop(0)["tag"]
    target.write_text(tomli_w.dumps(data), encoding="utf-8")
    doc, _, members = plotdoc.load(target)
    left = {n for n, m in data["members"].items() if m["values"]["pdf"] == gone}
    assert left and set(doc.left) == left and f"its pdf {gone} is not in [quantities.pdf]" in doc.left[min(left)]
    assert {m.point.name for m in members} == set(before) - left
    assert {m.point.name: label_of(doc.quantities["pdf"], m.values["pdf"]) for m in members} == \
        {n: l for n, l in before.items() if n not in left}
    said = []
    plot_data.say_left(doc, said.append)
    assert said and f"{len(left)} member(s) left out" in said[0]


def test_a_documents_quantities_are_points_and_the_parallel_lists_are_unknown_keys(trees, capsys):
    """V172: [quantities.<q>] points = [{ tag, value, label }], as a run TOML's; a document with the parallel lists
    (values, tags, labels) is refused, naming the key."""
    import tomllib
    import tomli_w
    from runner import plotdoc
    p = recorded_run("Demo/jets", "pdf")
    documented(p)
    target = p.every[0].folders.results / plotdoc.FILE
    text = target.read_text(encoding="utf-8")
    assert "[[quantities." not in text and '\npoints = [\n  { tag = "MSTW08lo", value = ' in text      # inline, a point a line
    headers = [line for line in text.splitlines() if line.startswith("[")]
    assert not any(h.endswith((".choice]", ".values]", ".texts]")) or h.startswith("[plot.sets.totality.") for h in headers)
    assert "[plot.sets.totality]" in headers and headers[-1].startswith("[members.")                   # V173: members last
    assert "\nchoice = { pdf = " in text and "\nvalues = { " in text
    member = text[text.index("[members."):].split("\n\n")[0].splitlines()
    keys = [line.split(" = ")[0] for line in member[1:]]
    assert keys[:3] == ["index", "identity", "complete"] and keys.index("yoda") < keys.index("choice") < keys.index("values")
    data = tomllib.loads(text)
    rows = data["quantities"]["pdf"]["points"]
    assert all(set(r) <= {"tag", "value", "label", "style"} for r in rows) and [r["tag"] for r in rows][:1] == ["MSTW08lo"]
    before = plotdoc.load(target)[0].quantities["pdf"]
    data["quantities"]["pdf"] = {"values": [r["value"] for r in rows], "tags": [r["tag"] for r in rows],
                                 "labels": [r["label"] for r in rows]}
    target.write_text(tomli_w.dumps(data), encoding="utf-8")                # the lists, and every table a header
    with pytest.raises(HeimdallError, match="unknown key 'values'") as caught:
        plotdoc.load(target)
    assert "[quantities.pdf]" in caught.value.where and "migrate" not in (caught.value.hint or "")


def test_a_document_loaded_into_other_folders_reads_its_own_and_draws_there(trees, capsys, monkeypatch):
    """plotdoc.load(path, folders) gives members that draw into those folders, each still with its YODA
    and its completeness from the document's own (the report draws a source's pages without writing to it)."""
    from runner import plotdoc
    from runner.tools_point import RunFolders
    p = recorded_run("Demo/jets", "pdf")
    rel = str(p.every[0].folders.record.relative_to(paths.records_root()))
    (target,) = cli_plot.plot_documents([rel])
    elsewhere = RunFolders("Demo", trees / "away" / "records", trees / "away" / "results", trees / "away" / "cache")
    _, _, own = plotdoc.load(target)
    _, _, moved = plotdoc.load(target, folders=elsewhere)
    assert [m.yoda for m in moved] == [m.yoda for m in own] and all(m.yoda.is_file() for m in moved)
    assert [m.recorded for m in moved] == [m.recorded for m in own] == [m.identity for m in own]
    assert {m.folders for m in moved} == {elsewhere} and {m.folders for m in own} == {p.every[0].folders}


def test_heimdall_plot_draws_under_the_runs_lock_and_is_refused_while_another_draws_it(trees, capsys, monkeypatch):
    from runner import house_status, plotdoc
    from test_plot import held_by_another_process
    monkeypatch.setattr(house_status, "live_runs", lambda *a, **k: [])
    p = recorded_run("Demo/jets", "pdf")
    documented(p)
    target = p.every[0].folders.results / plotdoc.FILE
    drawn = []

    def draw(*args, **kwargs) -> int:                        # plot's and stats' one pass (round 41 P4.2)
        drawn.append(target.parent in stages._DRAWING)
        return 0

    monkeypatch.setattr(stages, "_drawn", draw)
    monkeypatch.setattr(plot_checks, "check_texts", lambda doc, members: None)
    rel = str(p.every[0].folders.record.relative_to(paths.records_root()))
    args = cli_parse.parse(["plot", rel])
    assert cli_plot.cmd_plot(args) == 0 and drawn == [True] and target.parent not in stages._DRAWING
    child = held_by_another_process(target.parent)
    try:
        with pytest.raises(HeimdallError, match=f"is being drawn by pid {child.pid}"):
            cli_plot.cmd_plot(args)
    finally:
        child.kill()
        child.wait()
    assert drawn == [True]


# ── what a Run was given: config/'s own files (auto-serial) ────────────────────────────────────────

def test_a_run_records_what_it_was_given_before_any_point_runs_or_links(trees, monkeypatch):
    """config/ holds baseline.toml, the base card and a folder a point (point.toml, the final card) when the first point
    would run, before the library links it; the folders are the Run's own, so two Runs differ by diff -r alone."""
    import subprocess

    class Stop(Exception):
        pass

    seen = {}

    def pool_points(plans, errand, rerun, bus):
        folder = plans[0].folders.config
        seen["files"] = sorted(str(f.relative_to(folder)) for f in folder.rglob("*") if f.is_file())
        seen["linked"] = any((p.folders.points / p.point.name).is_symlink() for p in plans)
        raise Stop

    monkeypatch.setattr(session, "pool_points", pool_points)
    with pytest.raises(Stop):
        cli.main(["run", "Demo/jets", "pdf", "--plain"])
    p = planned("Demo/jets", "pdf")
    names = [q.point.name for q in p.every]
    assert {"baseline.toml", "pythia.base.cmnd", *(f"{n}/point.toml" for n in names), *(f"{n}/pythia.cmnd" for n in names)} \
        <= set(seen["files"]) and not seen["linked"]
    folder = p.every[0].folders.config
    given = tomllib.loads((folder / names[0] / record_snapshot.POINT).read_text(encoding="utf-8"))
    assert given["identity"] == p.every[0].identity and given["library"] == p.every[0].library[:16]
    assert given["values"]["pdf"]["tag"] == names[0] and [l for l in given["writes"]["pythia"]["card"]] == \
        [l for l in given["writes"]["pythia"]["card"] if l.startswith("PDF:pSet")] != []          # its values' lines alone
    assert any(l.startswith("Main:numberOfEvents") for l in given["given"]["pythia"]["runner_lines"])
    assert "card" not in given["given"]["pythia"] and given["given"]["pythia"]["exe_sha256"]
    assert (folder / names[0] / "pythia.cmnd").read_text(encoding="utf-8") == p.every[0].writes[p.every[0].rendered["pythia"].card_combined]
    base = tomllib.loads((folder / record_snapshot.BASELINE).read_text(encoding="utf-8"))
    from runner import serials
    assert base["sha256"] == serials.baseline(p.errand, p.configuration) and base["parts"]["swept"] == ["pdf"]
    base_card = (folder / "pythia.base.cmnd").read_text(encoding="utf-8")
    assert "PDF:pSet = 15" in base_card and str(p.errand.quantities["pdf"].values[0]) not in base_card   # no point's values
    assert not any(f.is_symlink() for f in folder.rglob("*"))
    import shutil
    first = trees / "first-config"
    shutil.copytree(folder, first)                                         # the first Run's, as it was
    other = planned("Demo/jets", "pdf", ["errand.events=300"])
    record_snapshot.write_snapshot(other.errand, other.configuration, other.every)
    shown = subprocess.run(["diff", "-r", str(first), str(folder)], capture_output=True, text=True)
    assert shown.returncode == 1 and "baseline.toml" in shown.stdout


@pytest.mark.parametrize("cluster_task", [False, True])
def test_a_points_only_run_writes_its_snapshot_but_a_cluster_task_does_not(trees, monkeypatch, cluster_task):
    """`--stages points` claims its Run's number as any run does: its config/ is written, so the next run of the same
    configuration finds it. A cluster's points task does not: its submission wrote it, and the tasks would race."""
    from runner import runs

    class Stop(Exception):
        pass

    def pool_points(plans, errand, rerun, bus):
        raise Stop

    monkeypatch.setattr(session, "pool_points", pool_points)
    if cluster_task:
        monkeypatch.setenv(runs.CLUSTER_VAR, "jets-pdf")
    else:
        monkeypatch.delenv(runs.CLUSTER_VAR, raising=False)
    with pytest.raises(Stop):
        cli.main(["run", "Demo/jets", "pdf", "--stages", "points", "--plain"])
    folder = planned("Demo/jets", "pdf").every[0].folders.config
    assert (folder / record_snapshot.SNAPSHOT).is_file() is not cluster_task


def test_plan_writes_nothing_and_a_run_of_its_own_snapshot_records_in_place(trees, monkeypatch):
    assert cli.main(["run", "Demo/jets", "pdf", "--plan"]) == 0
    assert not planned("Demo/jets", "pdf").every[0].folders.config.exists()
    p = recorded_run("Demo/jets", "pdf")
    folder = p.every[0].folders.config
    snapshot = (folder / record_snapshot.SNAPSHOT).read_bytes()
    point = folder / p.every[0].point.name
    import shutil
    shutil.rmtree(point)
    rel = str(p.every[0].folders.record.relative_to(paths.records_root()))
    args = argparse.Namespace(command="run", config=rel, configuration=None, overrides=[])
    monkeypatch.setenv("HEIMDALL_CONFIGS", os.environ.get("HEIMDALL_CONFIGS", ""))
    cli.opened(args)
    again = planned(args.config, args.configuration, args.overrides)
    assert record_snapshot.write_snapshot(again.errand, again.configuration, again.every) is None      # its own snapshot
    assert (point / record_snapshot.POINT).is_file() and (folder / record_snapshot.SNAPSHOT).read_bytes() == snapshot


def test_a_point_named_as_a_file_of_config_is_refused(scratch):
    from test_errand_file import V3, written
    path = written(scratch, V3.replace('tag = "NNPDF23lo"', 'tag = "baseline"'), "clash.toml")
    with pytest.raises(HeimdallError, match="a point named baseline would clash with config/baseline: retag the quantity value baseline"):
        planned(path, "pdf")


def test_points_filters_every_set_and_sets_points_is_a_set_in_its_order(trees, capsys):
    """`plot --points SEL` keeps those members in every set; `--sets points=SEL` draws one set of them, SEL's order."""
    p = recorded_run("Demo/jets", "pdf")
    rel = str(p.every[0].folders.record.relative_to(paths.records_root()))
    documented(p)
    capsys.readouterr()
    assert cli_plot.plot_here(cli_parse.parse(["plot", rel, "--sets", "points=3,1", "--plan"]), print, None) == 0
    shown = capsys.readouterr().out
    assert "set points ([plot]): 2 curve(s): NNPDF23nlo; MSTW08lo" in shown and "set totality ([plot]): not drawn" in shown
    assert cli_plot.cmd_plot(cli_parse.parse(["plot", rel, "--points", "1,2", "--plan"])) == 0       # through the command
    shown = capsys.readouterr().out
    assert "2 of 2 point(s) complete" in shown and "totality: 2 curve(s): MSTW 2008 LO; NNPDF 2.3 QCD+QED LO" in shown


def test_run_and_plot_are_refused_under_the_disk_floor_with_nothing_written(trees, capsys, monkeypatch):
    """V443: a floor above this disk's free space refuses `run` before its configuration is committed (no Run, no
    entry) and `plot` before its drawing; --plan is not measured."""
    from runner import runs
    p = recorded_run("Demo/jets", "pdf")
    rel = str(p.every[0].folders.record.relative_to(paths.records_root()))
    monkeypatch.setattr(paths, "disk_settings", lambda: {"free_gb": 10 ** 9})
    records, entries = sorted(trees.rglob("*")), {e.id for e in runs.entries()}
    assert cli.main(["run", "Demo/jets", "single", "--plain"]) == 2
    err = capsys.readouterr().err
    assert "a run needs room on the disk" in err and "under the floor of 1e+09 GB" in err
    assert "lower [disk] free_gb in machine.toml" in err
    assert cli.main(["plot", rel, "--plain"]) == 2
    assert "a drawing needs room on the disk" in capsys.readouterr().err
    assert sorted(trees.rglob("*")) == records and {e.id for e in runs.entries()} == entries
    assert cli.main(["plot", rel, "--plan", "--plain"]) == 0


def test_a_sharded_runs_snapshot_holds_its_cards_and_its_base_card(trees):
    """A merged point plans no tool itself; its shards do (design 22). Their base cards are what the Run read, and a
    Slurm worker re-plans from the snapshot alone (round 46 P8.2 on hpc: `base config not found` without them)."""
    p = planned("Demo/jets", "pdf", ["cfgs.pdf.shards=2", "errand.events=400"])
    assert p.every[0].shards and "pythia" not in p.every[0].rendered        # its shards hold the steps, it the merges
    record_snapshot.write_snapshot(p.errand, p.configuration, p.every)
    folder = p.every[0].folders.config
    assert "Demo/ep.cmnd" in snapshot_part(folder)
    assert "PDF:pSet" in (folder / "pythia.base.cmnd").read_text(encoding="utf-8")
