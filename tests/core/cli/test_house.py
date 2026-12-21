"""Housekeeping (V74): `heimdall utils ls`, `heimdall utils explain`, `heimdall status`, `heimdall u-rec clean`, and `heimdall u-res overlay` split from
`heimdall plot`. Everything under the test's own output/ and results/."""

from __future__ import annotations

import argparse

import pytest

from core.tools.request import RunRequest
from core.cli import commands as cli
from core.cli import rec as cli_house
from core.cli import parse as cli_parse
from core.cli import drawing as cli_plot
from core.offices import configs as house
from utilities.knowledge import explain as house_explain
from core.primitives import render as house_render
from core.ui.printers import house as house_status
from core.tools import record
from core.tools import planning as session_plan
from core.primitives.errors import HeimdallError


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
    from core.cli import commands as cli
    from core.cli import parse as cli_parse
    for key, title in (("cfgs.points", "[cfgs.<name>].points"), ("errand.events", "[errand].events"), ("tools.card", "[tools.<name>].card")):
        assert cli.main(["utils", "explain", key]) == 0
        assert capsys.readouterr().out.splitlines()[0] == title
    with pytest.raises(HeimdallError, match="no key 'errand.event_count'") as caught:
        cli.cmd_explain(cli_parse.parse(["utils", "explain", "errand.event_count"]))
    assert caught.value.hint.startswith("did you mean 'errand.events'")
    with pytest.raises(HeimdallError, match="no key 'cfgs.sweeps'"):
        house_explain.explain("cfgs.sweeps")


def test_explain_suggests_a_near_key():
    with pytest.raises(HeimdallError) as error:
        house_explain.explain("plot.axes.y.guter")
    assert "plot.axes.y.gutter" in error.value.hint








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
    from core.tools import results
    p = planned("Demo/jets", "pdf")
    from core.tools import record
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
    from core.tools import tools_folders
    assert rows and all(set(r) == {k for k, _ in tools_folders.FOLDER_COLUMNS} for r in rows)
    assert next(r for r in rows if r["tool"] == "pythia")["from"] == "shipped"
