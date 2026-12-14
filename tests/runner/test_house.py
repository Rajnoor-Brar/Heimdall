"""Housekeeping (V74): `heimdall utils ls`, `heimdall utils explain`, `heimdall status`, `heimdall u-rec clean`, and `heimdall u-res overlay` split from
`heimdall plot`. Everything under the test's own output/ and results/."""

from __future__ import annotations

import argparse
import re

import pytest

from runner.request import RunRequest
from runner import (
    cli, cli_house, cli_parse, cli_plot, house, house_clean, house_explain, house_render, house_status, record,
    session_plan)
from runner.errors import HeimdallError


@pytest.fixture
def trees(scratch, monkeypatch):
    monkeypatch.setenv("HEIMDALL_RECORDS", str(scratch / "records"))
    monkeypatch.setenv("HEIMDALL_CACHE", str(scratch / "cache"))
    monkeypatch.setenv("HEIMDALL_RESULTS", str(scratch / "results"))
    return scratch


def planned(name: str, key: str):
    return session_plan.build_plans(RunRequest(config=name), key)


def test_ls_lists_every_configuration_and_marks_what_runs():
    lines = house.ls("Demo")
    assert "Demo/jets   run jets" in lines
    assert any(line.startswith("  * pdf ") for line in lines)                 # [errand].configuration
    assert any(line.startswith("    single ") for line in lines)
    with pytest.raises(HeimdallError, match="no errand file"):
        house.ls("NoSuchAssignment")


@pytest.mark.parametrize("key, shown", [
    ("plot.axes.y.gutter", "default  0.5"), ("[plot.curves].normalise", "choices  area, data, reference, first, false"),
    ("quantities.pdf.points.style", "colour"), ("cfgs.one.events", "[cfgs.<name>].events"),
    ("events", "[errand].events"), ("tools.rivet.copies", "min      1"),
    ("plot.curves.band", "(<q> envelope)"),                                          # V90: a key's notes
    ("errand.events", "every configuration's event count"), ("tools.pythia.card", "type "), ("cfgs", "[cfgs.<name>]"),
    ("tools.rivet.analyses", "kind     list, required"), ("plot.output.dpi", "default  300"),
    ("machine.toml", "[slurm]"), ("report", "report.section.pages"), ("fixed", "[quantities.<q>].fixed")])  # every table and name
def test_explain_reads_the_schema(key, shown):
    assert any(shown in line for line in house_explain.explain(key))


def test_explain_takes_errand_and_run_is_no_table():
    """`heimdall utils explain errand.events`; `[run]` meets the ordinary error (V402: no "is now")."""
    assert any("every configuration's event count" in line for line in house_explain.explain("errand.events"))
    with pytest.raises(HeimdallError, match=r"no key '\[run\]'"):
        house_explain.explain("[run]")


def test_explain_speaks_the_files_names(capsys):
    """`heimdall utils explain` takes a key by the errand file's tables and names; an old name is refused with the nearest
    (V402: a retired name meets the ordinary error)."""
    from runner import cli, cli_house, cli_parse
    for key, title in (("cfgs.points", "[cfgs.<name>].points"), ("errand.events", "[errand].events"), ("tools.card", "[tools.<name>].card")):
        assert cli.main(["utils", "explain", key]) == 0
        assert capsys.readouterr().out.splitlines()[0] == title
    with pytest.raises(HeimdallError, match="no key 'errand.event_count'") as caught:
        cli_house.cmd_explain(cli_parse.parse(["utils", "explain", "errand.event_count"]))
    assert caught.value.hint.startswith("did you mean 'errand.events'")
    with pytest.raises(HeimdallError, match="no key 'cfgs.sweeps'"):
        house_explain.explain("cfgs.sweeps")


def test_explain_suggests_a_near_key():
    with pytest.raises(HeimdallError) as error:
        house_explain.explain("plot.axes.y.guter")
    assert "plot.axes.y.gutter" in error.value.hint


def test_status_says_what_each_point_is(trees):
    p = planned("Demo/jets", "pdf")
    first, second, third = p.every[:3]
    second.out.mkdir(parents=True)
    (second.out / "cards").mkdir()                                      # begun, not done
    record.record_dir(third).mkdir(parents=True)
    record.complete_marker(third).write_text("an older identity\n", encoding="utf-8")     # complete once, since changed
    lines = house_status.status([p], {})
    assert lines[0].startswith("jets · pdf (Demo/jets/01_pdf): 1 stale, 1 incomplete, 2 to run")
    states = {line.split()[0]: line[27:37].strip() for line in lines[1:]}     # "  <name:24> <state:10> …"
    assert states[first.point.name] == "to run" and states[second.point.name] == "incomplete"
    assert states[third.point.name] == "stale"
    assert house_status.status([p], {str(p.errand.path): ["pdf"]})[0].endswith("[running]")


def test_clean_takes_only_what_no_plan_uses_and_never_results(trees):
    p = planned("Demo/jets", "single")
    point = p.every[0]
    base_out, base_res = point.out.parent, point.res.parent            # records/<run>/logs, results/<run>/points
    (base_out / "oldtag" / "cards").mkdir(parents=True)                 # a point a quantity's tags no longer make
    (base_res / "oldtag").mkdir(parents=True)
    point.res.mkdir(parents=True)
    (point.res / "jets.partial.yoda").write_text("x", encoding="utf-8")                  # an attempt's leftover
    (point.res / "jets.yoda").write_text("kept", encoding="utf-8")
    point.folders.pages.mkdir(parents=True)
    old_run = trees / "records" / "Demo" / "old" / "01_x"
    (old_run / "logs" / "a").mkdir(parents=True)
    (old_run / "points" / "a").mkdir(parents=True)
    orphan_record = point.folders.points / "oldtag"                    # a point's records no plan has
    orphan_record.mkdir(parents=True)
    (point.folders.record / "cluster" / "20261013-1200").mkdir(parents=True)
    targets, kept = house_clean.clean_targets([p], everything=False)
    assert set(targets) == {base_out / "oldtag", point.res / "jets.partial.yoda"}       # records/: never by default
    with_records, _ = house_clean.clean_targets([p], everything=False, records=True)
    assert set(with_records) == set(targets) | {orphan_record}                          # never cluster/
    assert kept == [base_res / "oldtag"]
    from test_library import counts_of, recorded
    report, events = recorded("clean")
    everything, _ = house_clean.clean_targets([p], everything=True, report=report)
    assert counts_of(events, "scan") == (1, 1)                                         # by Run folder: one planned
    assert old_run / "logs" in everything and old_run / "points" not in everything     # another run's logs only
    assert (point.res / "jets.yoda") not in everything
    house_clean.remove(targets)
    assert not (base_out / "oldtag").exists() and (point.res / "jets.yoda").read_text(encoding="utf-8") == "kept"
    assert (base_res / "oldtag").exists() and point.folders.pages.exists()
    for old in ("root", "mpl"):                                       # round 24 P3.3: an older drawing's folders
        (point.folders.plots / "totality" / old / "em").mkdir(parents=True)
    (point.folders.plots / "totality" / "em").mkdir(parents=True)     # today's pages: not listed
    (point.folders.statistics / "totality" / "figures" / "root").mkdir(parents=True)
    (point.folders.compare("cmp")[1] / "mpl").mkdir(parents=True)
    assert house_clean.older_drawings([p]) == sorted([
        point.folders.compare("cmp")[1] / "mpl", point.folders.plots / "totality" / "mpl",
        point.folders.plots / "totality" / "root", point.folders.statistics / "totality" / "figures" / "root"])
    assert not set(house_clean.older_drawings([p])) & set(house_clean.clean_targets([p], everything=True)[0])


def test_clean_asks_unless_told(trees, monkeypatch, capsys):
    p = planned("Demo/jets", "single")
    (p.every[0].out.parent / "oldtag").mkdir(parents=True)
    args = cli_parse.parse(["u-rec", "clean", "Demo/jets"])
    monkeypatch.setattr("sys.stdin.isatty", lambda: False)
    with pytest.raises(HeimdallError, match="not deleted"):
        cli_house.cmd_clean(args)
    assert (p.every[0].out.parent / "oldtag").exists()
    args.plan = True
    assert cli_house.cmd_clean(args) == 0 and "(--plan)" in capsys.readouterr().out
    args.plan, args.yes = False, True
    from test_library import Terminal
    err = Terminal()
    monkeypatch.setattr("sys.stderr", err)
    assert cli_house.cmd_clean(args) == 0 and not (p.every[0].out.parent / "oldtag").exists()
    assert re.search(r"\r\033\[Kscan: 0/\d+ Runs\r\033\[K$", err.getvalue())   # on a terminal, its scan counts by Run folder


def test_plot_takes_a_run_and_overlay_takes_files():
    with pytest.raises(HeimdallError, match="is not a Run") as caught:
        cli_plot.cmd_plot(cli_parse.parse(["plot", "a.yoda"]))
    assert "heimdall u-res overlay" in caught.value.hint
    with pytest.raises(HeimdallError, match="is not a file plot reads"):
        cli_plot.cmd_overlay(argparse.Namespace(files=["a.yoda", "notes.txt"], output=None, labels=None, objects=[],
                                           formats="png", ratio=False, style=None))


def test_results_load_reads_the_manifest(trees):
    """V77: runner.results reads points.json, plans nothing."""
    import json
    from runner import results
    p = planned("Demo/jets", "pdf")
    from runner import record
    path = record.manifest_file(p.every)
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(record.points_manifest(p.every, p.errand, p.configuration), default=str), encoding="utf-8")
    points = results.load("Demo/jets", "pdf")
    assert [q.name for q in points] == [q.point.name for q in p.every]
    first = points[0]
    assert first.values["pdf"].tag == "MSTW08lo" and first.values["pdf"].swept and not first.complete
    assert first.yoda() == p.every[0].res / "jets.yoda"
    assert set(results.runs("Demo/jets")) == {"pdf"}
    with pytest.raises(HeimdallError, match="no results yet"):
        results.load("Demo/jets", "single")


def test_reproduce_refuses_a_setup_that_changed(trees, capsys):
    """V77: a provenance whose identity is not today's plan's is a different point."""
    import json
    p = planned("Demo/jets", "single")
    point = p.every[0]
    record.record_dir(point).mkdir(parents=True)
    record.provenance_file(point).write_text(json.dumps({
        "config_file": str(p.errand.path), "configuration": "single", "point": point.point.name, "run": "jets",
        "project": "Demo", "identity": "0" * 64, "seed": 1, "sets": [], "format": 2}), encoding="utf-8")
    with pytest.raises(HeimdallError, match="not reproduced"):
        cli_house.cmd_reproduce(argparse.Namespace(provenance=str(record.record_dir(point)), anyway=False, plain=True))
    assert "changed since it ran" in capsys.readouterr().out


def test_reproduce_refuses_a_provenance_of_a_newer_format(trees):
    """A provenance.json a newer Heimdall wrote is refused, naming its format, not read as if it were current."""
    import json
    p = planned("Demo/jets", "single")
    point = p.every[0]
    record.record_dir(point).mkdir(parents=True)
    record.provenance_file(point).write_text(json.dumps({
        "format": record.FORMAT + 1, "config_file": str(p.errand.path), "configuration": "single",
        "point": point.point.name, "run": "jets", "project": "Demo", "identity": "0" * 64, "seed": 1, "sets": []}), encoding="utf-8")
    with pytest.raises(HeimdallError, match="reads up to"):
        cli_house.cmd_reproduce(argparse.Namespace(provenance=str(record.record_dir(point)), anyway=False, plain=True))


def test_a_whole_clean_keeps_the_logs_of_an_older_serial_of_a_planned_label(scratch, monkeypatch, capsys):
    """A configuration the runner numbers: its other Runs, NN_<label>, keep their logs/; another label's go as before."""
    from test_errand_file import V3, _planned, _ran, written
    for root in ("records", "cache", "results"):
        monkeypatch.setenv(f"HEIMDALL_{root.upper()}", str(scratch / root))
    path = written(scratch, V3.replace('name    = "pair"', 'name    = "numbered"'), "numbered.toml")
    _ran(_planned(path, "pdf"))                                          # 01_pdf: one baseline
    now = _planned(path, "pdf", sets=["errand.events=20"])                # 02_pdf: another, planned now
    older = now.every[0].folders.record.with_name("01_pdf")
    gone = older.with_name("01_other")
    for run in (older, gone):
        (run / "logs" / "a").mkdir(parents=True)
    assert house_clean.older_serials([now]) == [older]
    targets, _ = house_clean.clean_targets([now], everything=True)
    assert gone / "logs" in targets and older / "logs" not in targets


def test_an_older_serial_is_found_by_the_folder_s_pattern_wherever_its_serial_is(scratch, monkeypatch):
    """The serial in the suffix: `single_01_MSTW08lo` is an older serial of `single_02_MSTW08lo`; another pdf's is not."""
    from test_errand_file import V3, _planned, _ran, written
    from test_serials import SUFFIXED
    for root in ("records", "cache", "results"):
        monkeypatch.setenv(f"HEIMDALL_{root.upper()}", str(scratch / root))
    path = written(scratch, SUFFIXED.replace('name    = "pair"', 'name    = "numbered"'), "numbered.toml")
    _ran(_planned(path, "single"))
    now = _planned(path, "single", sets=["errand.events=20"])
    older = now.every[0].folders.record.with_name("single_01_MSTW08lo")
    other = older.with_name("single_01_NNPDF23lo")
    (other / "logs").mkdir(parents=True)
    assert older.is_dir() and house_clean.older_serials([now]) == [older]


def test_render_is_a_table_or_json_with_a_key_per_column():
    rows = [{"a": "x", "b": float("nan"), "c": ["p", "q"]}, {"a": "longer", "b": 2.5, "c": {"k": 1}}]
    columns = [("a", "A"), ("b", "B"), ("c", "C")]
    shown = house_render.render(rows, columns, as_json=False)
    assert shown.splitlines() == ["A      B   C", "x      nan p, q", "longer 2.5 k (1)"]
    import json
    assert json.loads(house_render.render(rows, columns, as_json=True)) == [{"a": "x", "b": None, "c": ["p", "q"]},
                                                                    {"a": "longer", "b": 2.5, "c": {"k": 1}}]


def test_ls_and_status_take_json_with_a_key_per_column(trees, capsys):
    import json
    assert cli.main(["utils", "ls", "Demo", "--json"]) == 0
    rows = json.loads(capsys.readouterr().out)
    keys = {k for k, _ in house.LS_COLUMNS}
    assert rows and all(set(r) == keys for r in rows)
    assert any(r["config"] == "Demo/jets" and r["configuration"] == "pdf" for r in rows)
    assert cli.main(["status", "Demo/jets", "pdf", "--json"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert rows and all(set(r) == {k for k, _ in house_status.STATUS_COLUMNS} for r in rows)
    assert {r["state"] for r in rows} == {"to run"} and all(r["configuration"] == "pdf" for r in rows)


def test_tools_takes_json_with_a_key_per_column(capsys):
    import json
    assert cli.main(["utils", "tools", "--json"]) == 0
    rows = json.loads(capsys.readouterr().out)
    from runner import tools_folders
    assert rows and all(set(r) == {k for k, _ in tools_folders.FOLDER_COLUMNS} for r in rows)
    assert next(r for r in rows if r["tool"] == "pythia")["from"] == "shipped"
