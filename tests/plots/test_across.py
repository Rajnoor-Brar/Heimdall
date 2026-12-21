"""The runs of a run TOML together (V169) with their marks and ignored quantities (V224): `@mark` an axis
when a run is marked, the runs' marks in what makes two points the same, `[from].ignore` and its refusals, and
`[plot.across_from]` written into the document's `[from]`. The runs' plot documents are written here by hand, as a
run writes them (`plotdoc.dumps`), so nothing runs and no YODA is read."""

from __future__ import annotations

import argparse
import shutil

import pytest

from helpers import parse, raw, file_text
from core.cli import drawing as cli_plot
from plots import plotdoc
from core.errand import sweep_sets
from core.tools.record import FORMAT
from core.primitives.errors import HeimdallError
from core.primitives.paths import results_root

PDF = [{"tag": "MSTW08lo", "value": "LHAPDF6:MSTW2008lo68cl"}, {"tag": "NNPDF23lo", "value": "LHAPDF6:NNPDF23_lo_as_0130_qed"}]
GENERATOR = [{"tag": "py8", "value": "pythia", "label": "Pythia 8"}, {"tag": "hw7", "value": "herwig", "label": "Herwig 7"}]


def folder_of(name: str):
    """results/Demo/<name>/, empty."""
    where = results_root() / "Demo" / name
    shutil.rmtree(where, ignore_errors=True)
    where.mkdir(parents=True)
    return where


def a_run(where, folder: str, *, mark: str | None = None, generator: list[int] = (0,), swept: bool = False,
          events: int = 1000, configuration: str = "one", labels: dict | None = None) -> None:
    """<where>/<folder>/plot.toml: a run's plot document, its points pdf × the generators given (indices of
    GENERATOR), every one complete; generator a swept axis when `swept`, else fixed (in its values alone)."""
    members = {}
    for g in generator:
        for p, row in enumerate(PDF):
            name = f"{GENERATOR[g]['tag']}_{row['tag']}" if swept else row["tag"]
            choice = {"pdf": p, **({"generator": g} if swept else {})}
            members[name] = {"index": len(members) + 1, "identity": f"{folder}-{name}", "complete": True, "events": events,
                             "yoda": f"points/{name}/out.yoda", "choice": choice, "values": {"generator": g, "pdf": p}}
    document = {"source": {"format": FORMAT, "config": "Demo/t", "configuration": configuration, "label": folder, "errand": where.name,
                           "assignment": "Demo", "folder": f"Demo/{where.name}/{folder}", **({"mark": mark} if mark else {}),
                           **({"labels": labels} if labels else {})},
                "axes": {"vary": [["generator"], ["pdf"]] if swept else [["pdf"]], "plot_points": [], "combine": [],
                         "fixed": {} if swept else {"generator": f"#{generator[0] + 1}"}},
                "quantities": {"generator": {"points": GENERATOR}, "pdf": {"points": PDF}}, "members": members}
    (where / folder).mkdir(parents=True, exist_ok=True)
    (where / folder / plotdoc.FILE).write_text(plotdoc.dumps(document), encoding="utf-8")


def an_events_run(where, folder, counts: list[int], *, pdf: int = 1, mark: str | None = None, generator: int | None = 0) -> None:
    """<where>/<folder>/plot.toml: a run that sweeps the event count alone: one member for each of `counts`, the generator and
    the pdf (an index of PDF) fixed, nothing in any member's choice; `generator=None`: the Run never names it."""
    members = {}
    for count in counts:
        name = f"n{count}"
        members[name] = {"index": len(members) + 1, "identity": f"{folder}-{name}", "complete": True, "events": count,
                         "yoda": f"points/{name}/out.yoda", "choice": {},
                         "values": {**({"generator": generator} if generator is not None else {}), "pdf": pdf}}
    document = {"source": {"format": FORMAT, "config": "Demo/t", "configuration": "one", "label": folder, "errand": where.name,
                           "assignment": "Demo", "folder": f"Demo/{where.name}/{folder}", **({"mark": mark} if mark else {})},
                "axes": {"vary": [], "plot_points": [], "combine": [], "fixed": {**({"generator": f"#{generator + 1}"} if generator is not None else {}), "pdf": f"#{pdf + 1}"}},
                "quantities": {"generator": {"points": GENERATOR}, "pdf": {"points": PDF}}, "members": members}
    (where / folder).mkdir(parents=True, exist_ok=True)
    (where / folder / plotdoc.FILE).write_text(plotdoc.dumps(document), encoding="utf-8")


def together(where, **wanted):
    """<where>/plot.toml, the runs together, its [from] `wanted` (none: as a run writes it), loaded."""
    document = {"source": {"format": FORMAT, "config": "Demo/t", "errand": where.name, "assignment": "Demo", "level": "name"},
                "from": {"runs": ["*"], "prefer": "last", **wanted}, "plot": {}}
    (where / plotdoc.FILE).write_text(plotdoc.ACROSS_HEADER + plotdoc.dumps(document), encoding="utf-8")
    return plotdoc.load(where / plotdoc.FILE)


def cells(doc, members, table: dict) -> dict[str, list[str]]:
    """A set's batches as set_batches makes them: batch → its curves' point names."""
    spec = sweep_sets.set_entries({"s": table}, "[plot.across]")[0]
    return {c.key: [m.point.name for m in c.members] for c in sweep_sets.set_batches(doc, members, spec)[0]}


def test_unmarked_runs_are_as_they_were(scratch):
    """No run marked: no @mark, each member's choice its own and @events, the same point of two runs the later's."""
    where = folder_of("unmarked")
    a_run(where, "01_one")
    a_run(where, "02_one")
    doc, _, members = together(where)
    assert set(doc.quantities) == {"generator", "pdf", "@run", "@events", "@configuration"}
    assert [m.point.name for m in members] == ["02_one__MSTW08lo", "02_one__NNPDF23lo"]
    assert all(set(m.point.choice) == {"pdf", "@events"} for m in members)
    assert set(members[0].values) == {"generator", "pdf", "@run", "@events", "@configuration"}
    assert doc.source["shadowed"] == {"01_one__MSTW08lo": "02_one__MSTW08lo", "01_one__NNPDF23lo": "02_one__NNPDF23lo"}
    assert doc.configuration.vary == [["pdf"], ["@events"]]
    assert cells(doc, members, {"curves": {"pdf": "all"}}) == {"": ["02_one__MSTW08lo", "02_one__NNPDF23lo"]}


def test_runs_of_different_marks_are_kept_apart_a_page_each(scratch):
    """@mark: each run's mark, an unmarked run's "" (labelled and named unmarked); an axis, so a set that does not name
    it pages by it; points of different marks never shadow each other."""
    where = folder_of("marks")
    a_run(where, "01_one", mark="lo")
    a_run(where, "02_one", mark="nlo")
    a_run(where, "03_one")
    doc, _, members = together(where)
    mark = doc.quantities["@mark"]
    assert (mark.values, mark.tags, mark.labels) == (["lo", "nlo", ""], ["lo", "nlo", "unmarked"], ["lo", "nlo", "unmarked"])
    assert len(members) == 6 and doc.source["shadowed"] == {}
    assert members[0].point.choice == {"pdf": 0, "@events": 0, "@mark": 0} and members[4].values["@mark"] == 2
    assert cells(doc, members, {"curves": {"pdf": "all"}}) == {
        "lo": ["01_one__MSTW08lo", "01_one__NNPDF23lo"], "nlo": ["02_one__MSTW08lo", "02_one__NNPDF23lo"],
        "unmarked": ["03_one__MSTW08lo", "03_one__NNPDF23lo"]}
    assert cells(doc, members, {"pages": {"pdf": "all"}, "curves": {"@mark": ["nlo", "unmarked"]}}) == {
        "MSTW08lo": ["02_one__MSTW08lo", "03_one__MSTW08lo"], "NNPDF23lo": ["02_one__NNPDF23lo", "03_one__NNPDF23lo"]}


def test_reruns_under_one_mark_shadow_each_other(scratch):
    """Two runs of one mark: the later's points; a third under another mark stays."""
    where = folder_of("reruns")
    a_run(where, "01_one", mark="nlo")
    a_run(where, "02_one", mark="nlo")
    a_run(where, "03_one", mark="lo")
    doc, _, members = together(where)
    assert [m.point.name for m in members] == ["02_one__MSTW08lo", "02_one__NNPDF23lo", "03_one__MSTW08lo", "03_one__NNPDF23lo"]
    assert doc.source["shadowed"] == {"01_one__MSTW08lo": "02_one__MSTW08lo", "01_one__NNPDF23lo": "02_one__NNPDF23lo"}
    assert len(together(where, prefer="all")[2]) == 6


def test_an_ignored_quantity_is_no_axis(scratch):
    """Two marked runs that differ only in their generator (swept, one value each): without ignore a page per
    generator; ignored, one page per pdf with a curve per mark, the generator kept in each member's values."""
    where = folder_of("ignored")
    a_run(where, "01_one", mark="py", generator=[0], swept=True)
    a_run(where, "02_one", mark="hw", generator=[1], swept=True)
    table = {"pages": {"pdf": "all"}, "curves": {"@mark": "all"}}
    doc, _, members = together(where)
    assert sorted(cells(doc, members, table)) == ["MSTW08lo_hw7", "MSTW08lo_py8", "NNPDF23lo_hw7", "NNPDF23lo_py8"]
    doc, _, members = together(where, ignore=["generator"])
    assert cells(doc, members, table) == {"MSTW08lo": ["01_one__py8_MSTW08lo", "02_one__hw7_MSTW08lo"],
                                          "NNPDF23lo": ["01_one__py8_NNPDF23lo", "02_one__hw7_NNPDF23lo"]}
    assert all("generator" not in m.point.choice for m in members) and [m.values["generator"] for m in members] == [0, 0, 1, 1]
    assert ["generator"] not in doc.configuration.vary


def test_an_ignored_quantity_leaves_what_makes_two_points_the_same(scratch):
    """Unmarked runs of two generators (fixed): apart as they were; with the generator ignored the later stands for
    both, and @events ignored lets runs of other event counts stand for each other too."""
    where = folder_of("merged")
    a_run(where, "01_one", generator=[0])
    a_run(where, "02_one", generator=[1], events=2000)
    assert len(together(where)[2]) == 4
    assert len(together(where, ignore=["generator"])[2]) == 4                 # their event counts still differ
    doc, _, members = together(where, ignore=["generator", "@events"])
    assert [m.point.name for m in members] == ["02_one__MSTW08lo", "02_one__NNPDF23lo"]
    assert all(set(m.point.choice) == {"pdf"} for m in members) and members[0].values["@events"] == 1


def test_an_ignored_quantity_holding_several_values_in_a_run_is_refused(scratch):
    where = folder_of("several")
    a_run(where, "01_one", mark="py", generator=[0])
    a_run(where, "02_one", mark="both", generator=[0, 1], swept=True)
    with pytest.raises(HeimdallError, match="ignore names generator, which takes 2 values in the Run 02_one: py8, hw7") as error:
        together(where, ignore=["generator"])
    assert "[from].ignore" in str(error.value.where)


def test_an_unknown_name_in_ignore_and_a_bad_from_are_refused(scratch):
    where = folder_of("unknown")
    a_run(where, "01_one")
    with pytest.raises(HeimdallError, match="ignore names 'generater', which is no quantity of the Runs") as error:
        together(where, ignore=["generater"])
    assert "did you mean 'generator'" in error.value.hint
    with pytest.raises(HeimdallError, match="which is no quantity"):
        together(where, ignore=["@run"])
    with pytest.raises(HeimdallError, match="prefer must be one of last, all"):
        together(where, prefer="first")
    with pytest.raises(HeimdallError, match="unknown key 'ignored'") as error:
        together(where, ignored=["pdf"])
    assert "did you mean 'ignore'" in error.value.hint


def test_plot_across_from_is_checked_and_written_into_from(scratch):
    """[plot.across_from]: checked when the file is read, as [from] is; written over the defaults into the document's
    [from] when a run writes it, and by --keep style; without the table [from] is the defaults, and a sync keeps it.
    A single run's document never holds it."""
    import tomllib
    across = {"by_mark": {"curves": {"@mark": "all"}}}
    with pytest.raises(HeimdallError, match="prefer must be one of last, all"):
        parse(raw(plot={"across": across, "across_from": {"prefer": "first"}}), scratch)
    with pytest.raises(HeimdallError, match="unknown key 'ignored'"):
        parse(raw(plot={"across": across, "across_from": {"ignored": ["pdf"]}}), scratch)
    where = folder_of("t")
    a_run(where, "01_one", mark="lo")
    plain = parse(raw(plot={"across": across}), scratch)
    target, written = plotdoc.write_across(plain)
    assert written and tomllib.loads(target.read_text(encoding="utf-8"))["from"] == {"runs": ["*"], "prefer": "last"}
    assert "across_from" not in plotdoc.across_chosen(plain)[0]
    target.unlink()
    given = {"runs": ["0*"], "ignore": ["generator"]}
    errand = parse(raw(plot={"across": across, "across_from": given}), scratch)
    assert "across_from" not in plotdoc.chosen_of(errand, errand.pick("one"), [])[0]
    target, _ = plotdoc.write_across(errand)
    data = tomllib.loads(target.read_text(encoding="utf-8"))
    assert data["from"] == {"runs": ["0*"], "prefer": "last", "ignore": ["generator"]} and "across_from" not in data["plot"]

    config = scratch / "synced.toml"
    args = argparse.Namespace(targets=[str(target.parent)], with_file=str(config), plan=False)
    config.write_text(file_text(raw(errand__cfgs__one__sweeps=["pdf"], plot={"across": across})), encoding="utf-8")
    assert cli_plot.keep_styles(args) == 0                    # no table: [from] kept
    assert tomllib.loads(target.read_text(encoding="utf-8"))["from"]["ignore"] == ["generator"]
    config.write_text(file_text(raw(errand__cfgs__one__sweeps=["pdf"], plot={"across": across, "across_from": {"prefer": "all"}})),
                      encoding="utf-8")
    assert cli_plot.keep_styles(args) == 0
    text = target.read_text(encoding="utf-8")
    assert tomllib.loads(text)["from"] == {"runs": ["*"], "prefer": "all"} and text.startswith(plotdoc.ACROSS_HEADER)


def test_a_run_marked_unmarked_and_an_unmarked_run_are_told_apart(scratch):
    """An unmarked run among marked ones is "unmarked"; a run really marked so keeps its name, and the blank one's
    name and label are both "unmarked_", so their curves never share a label."""
    where = folder_of("blank")
    a_run(where, "01_one", mark="unmarked")
    a_run(where, "02_one")
    doc, _, _ = together(where)
    assert doc.quantities["@mark"].tags == ["unmarked", "unmarked_"]
    assert doc.quantities["@mark"].labels == ["unmarked", "unmarked_"]


def test_the_records_mark_is_the_truth_across_runs(scratch):
    """A mark given since the run's plot stage last wrote its document (heimdall run --mark with no plot stage) is
    drawn: the record's, when the record is there; else the document's [source].mark."""
    from core.tools import record_snapshot
    from core.primitives.paths import records_root
    where = folder_of("stale")
    a_run(where, "01_one", mark="old")
    a_run(where, "02_one", mark="lo")
    doc, _, _ = together(where)
    assert doc.quantities["@mark"].tags == ["old", "lo"]
    kept = records_root() / "Demo" / "stale" / "01_one"
    shutil.rmtree(kept.parent, ignore_errors=True)
    kept.mkdir(parents=True)
    record_snapshot.write_run_mark(kept, "new")
    doc, _, _ = together(where)
    assert doc.quantities["@mark"].tags == ["new", "lo"]
    shutil.rmtree(kept.parent)


def test_a_sync_mends_a_from_in_error(scratch):
    """--keep style reads the document as it is, so a [from] that no longer loads is replaced, not in its way."""
    import tomllib
    where = folder_of("t")
    a_run(where, "01_one", mark="lo")
    across = {"by_mark": {"curves": {"@mark": "all"}}}
    target, _ = plotdoc.write_across(parse(raw(plot={"across": across}), scratch))
    text = target.read_text(encoding="utf-8").replace('prefer = "last"', 'prefer = "first"')
    target.write_text(text, encoding="utf-8")
    with pytest.raises(HeimdallError, match="prefer"):
        plotdoc.load(target)
    config = scratch / "mended.toml"
    config.write_text(file_text(raw(errand__cfgs__one__sweeps=["pdf"], plot={"across": across, "across_from": {"prefer": "all"}})),
                      encoding="utf-8")
    args = argparse.Namespace(targets=[str(target.parent)], with_file=str(config), plan=False)
    assert cli_plot.keep_styles(args) == 0
    assert tomllib.loads(target.read_text(encoding="utf-8"))["from"]["prefer"] == "all"
    plotdoc.load(target)


def test_a_report_says_each_runs_ignored_value(scratch):
    """A set's sub-header names what [from].ignore left out, each run's one value: the label, then its runs."""
    from reports import report_plan
    from reports import report_sources
    where = folder_of("ignored")
    a_run(where, "01_one", mark="py", generator=[0], swept=True)
    a_run(where, "02_one", mark="py2", generator=[0], swept=True)
    a_run(where, "03_one", mark="hw", generator=[1], swept=True)
    doc, _, members = together(where, ignore=["generator"])
    assert doc.source["ignored"] == {"01_one": {"generator": "py8"}, "02_one": {"generator": "py8"},
                                     "03_one": {"generator": "hw7"}}
    head = report_plan.set_head(report_sources.Source("Demo/ignored", where, doc, members), "totality")
    assert ("Ignored", ["generator: Pythia 8 (01_one, 02_one) · Herwig 7 (03_one)"]) in head.facts


def test_a_pdf_sweep_and_an_events_sweep_meet_on_a_pdf_by_events_page(scratch):
    """One Run sweeps the pdf at a fixed 10k events, another the event count at a fixed pdf (NNPDF23lo): across gives every
    member every quantity, the fixed one as its value, so a set pages and curves by both; the point the Runs have twice
    (NNPDF23lo at 10k) is the later Run's, both with prefer = "all"."""
    where = folder_of("meet")
    a_run(where, "01_pdfs", events=10000)
    an_events_run(where, "02_events", [1000, 10000], pdf=1)
    doc, _, members = together(where)
    assert [m.point.name for m in members] == ["01_pdfs__MSTW08lo", "02_events__n1000", "02_events__n10000"]
    assert doc.source["shadowed"] == {"01_pdfs__NNPDF23lo": "02_events__n10000"}
    assert all(m.values["pdf"] in (0, 1) and "@events" in m.values for m in members)
    assert cells(doc, members, {"pages": {"@events": "all"}, "curves": {"pdf": "all"}}) == {
        "1k": ["02_events__n1000"], "10k": ["01_pdfs__MSTW08lo", "02_events__n10000"]}
    both = together(where, prefer="all")
    assert cells(both[0], both[2], {"pages": {"@events": "all"}, "curves": {"pdf": "all"}})["10k"] == [
        "01_pdfs__MSTW08lo", "01_pdfs__NNPDF23lo", "02_events__n10000"]


def test_the_events_axis_tags_its_counts_as_a_folder_does(scratch):
    """@events's tags are config_model.count_name's, the tags an events list's Run folders end with."""
    where = folder_of("counts")
    an_events_run(where, "01_events", [1_500_000, 10_000_000, 2500])
    doc, _, _ = together(where)
    assert doc.quantities["@events"].tags == ["2.5k", "1.5M", "10M"]
    assert doc.quantities["@events"].labels == ["2.5k events", "1.5M events", "10M events"]


def test_a_quantity_a_run_never_names_is_unset_there_not_guessed(scratch):
    """The second Run says nothing of the generator (not in its members' values): across gives its members the value
    `unset` ("not set"), so they page apart from the Run that fixed it and are not taken for the same points."""
    where = folder_of("unset")
    a_run(where, "01_pdfs", events=10000)
    an_events_run(where, "02_events", [10000], pdf=1, generator=None)
    doc, _, members = together(where)
    generator = doc.quantities["generator"]
    assert generator.tags[-1] == "unset" and generator.labels[-1] == "not set"
    by_name = {m.point.name: generator.tags[m.values["generator"]] for m in members}
    assert by_name == {"01_pdfs__MSTW08lo": "py8", "01_pdfs__NNPDF23lo": "py8", "02_events__n10000": "unset"}
    assert doc.source["shadowed"] == {}                                    # not the same point as the pdf Run's NNPDF23lo
    assert cells(doc, members, {"pages": {"generator": "all"}, "curves": {"pdf": "all"}}) == {
        "py8": ["01_pdfs__MSTW08lo", "01_pdfs__NNPDF23lo"], "unset": ["02_events__n10000"]}


def test_a_quantity_every_run_names_has_no_unset_value(scratch):
    where = folder_of("allnamed")
    a_run(where, "01_pdfs", events=10000)
    an_events_run(where, "02_events", [10000], pdf=1)
    assert "unset" not in together(where)[0].quantities["generator"].tags


def test_a_run_is_named_by_its_serial_and_its_mark_or_its_folders_label():
    assert plotdoc.run_label("03_pdfs") == "03·pdfs" and plotdoc.run_label("03_pdfs", "nlo") == "03·nlo"
    assert plotdoc.run_label("12-new_run") == "12·new_run" and plotdoc.run_label("old") == "old"
    assert plotdoc.run_label("old", "lo") == "lo" and plotdoc.run_label("7") == "7·7"
    assert plotdoc.run_label("03_pdfs", serial=3) == "03·pdfs" and plotdoc.run_label("pdfs_03", serial=3) == "03·pdfs_03"
    assert plotdoc.run_label("pdfs", "nlo", serial=12) == "12·nlo"                # the document's serial, not the folder's


def test_where_runs_meet_each_is_named_with_its_serial_and_two_of_one_mark_differ_by_it(scratch):
    from plots import plot_checks
    where = folder_of("serials")
    a_run(where, "01_one", mark="nlo")
    a_run(where, "02_one", mark="nlo")
    a_run(where, "03_two")
    doc, _, members = together(where, prefer="all")
    assert doc.quantities["@run"].labels == ["01·nlo", "02·nlo", "03·two"]
    assert {m.context["run"] for m in members} == {"01·nlo", "02·nlo", "03·two"}
    first = next(m for m in members if m.point.name == "01_one__MSTW08lo")
    second = next(m for m in members if m.point.name == "02_one__MSTW08lo")
    assert plot_checks._curve_label(doc, first, [["@mark"]]) == "01·nlo" and plot_checks._curve_label(doc, second, [["@mark"]]) == "02·nlo"
    assert plot_checks._curve_label(doc, second, [["@run"]]) == "02·nlo"
    assert plot_checks._curve_label(doc, second, [["pdf"]]) == "MSTW08lo"                         # a label that names no Run is as it was


def test_a_runs_label_is_an_axis_of_its_own_and_a_run_without_it_is_a_dash(scratch):
    """`@shower` for every key some Run has as a label (here in the document's [source].labels, a copied results/): a
    value a Run, the Run without it its own value, labelled "–"; it pages and keeps points of different labels apart."""
    where = folder_of("labelled")
    a_run(where, "01_one", mark="nlo", labels={"shower": "new"})
    a_run(where, "02_one", mark="nlo", labels={"shower": "old"})
    a_run(where, "03_one", mark="nlo")
    doc, _, members = together(where)
    shower = doc.quantities["@shower"]
    assert (shower.values, shower.tags, shower.labels) == (["new", "old", ""], ["new", "old", "unlabelled"], ["new", "old", "–"])
    assert members[0].values["@shower"] == 0 and members[4].values["@shower"] == 2 and members[0].point.choice["@shower"] == 0
    assert doc.source["shadowed"] == {}                       # one mark, three labels: three Runs of their own
    assert cells(doc, members, {"pages": {"@shower": "all"}, "curves": {"pdf": "all"}}) == {
        "new": ["01_one__MSTW08lo", "01_one__NNPDF23lo"], "old": ["02_one__MSTW08lo", "02_one__NNPDF23lo"],
        "unlabelled": ["03_one__MSTW08lo", "03_one__NNPDF23lo"]}


def test_runs_with_no_label_have_no_label_axis_and_the_record_is_the_truth(scratch):
    from core.tools import record_snapshot
    from core.primitives.paths import records_root
    where = folder_of("nolabels")
    a_run(where, "01_one", mark="nlo")
    a_run(where, "02_one", mark="nlo", labels={"shower": "old"})
    kept = records_root() / "Demo" / "nolabels" / "01_one"
    shutil.rmtree(kept.parent, ignore_errors=True)
    kept.mkdir(parents=True)
    assert "@shower" in together(where)[0].quantities                     # the document's, no record
    record_snapshot.write_labels(kept, {"mark": "nlo", "shower": "new"})            # a label given since: the record's
    doc, _, _ = together(where)
    assert doc.quantities["@shower"].tags == ["new", "old"]
    record_snapshot.write_labels(kept, {"mark": "nlo"})
    (records_root() / "Demo" / "nolabels" / "02_one").mkdir()
    record_snapshot.write_labels(records_root() / "Demo" / "nolabels" / "02_one", {"mark": "nlo"})
    assert "@shower" not in together(where)[0].quantities
    shutil.rmtree(kept.parent)


def test_a_label_named_like_a_quantity_is_refused(scratch):
    where = folder_of("collides")
    a_run(where, "01_one", labels={"pdf": "v2"})
    a_run(where, "02_one")
    with pytest.raises(HeimdallError, match="label 'pdf' is also a quantity"):
        together(where)


#: What load_across gave for the seam test's Runs at the commit before it was cut into stages, written in by hand.
SEAM = {'members': [('02_one__MSTW08lo',
                     {'pdf': 0, '@events': 0, '@mark': 0, '@shower': 0},
                     {'generator': 0, 'pdf': 0, '@run': 1, '@configuration': 0, '@events': 0, '@mark': 0, '@shower': 0}),
                    ('02_one__NNPDF23lo',
                     {'pdf': 1, '@events': 0, '@mark': 0, '@shower': 0},
                     {'generator': 0, 'pdf': 1, '@run': 1, '@configuration': 0, '@events': 0, '@mark': 0, '@shower': 0}),
                    ('03_two__py8_MSTW08lo',
                     {'pdf': 0, 'generator': 0, '@events': 0, '@mark': 1, '@shower': 1},
                     {'generator': 0, 'pdf': 0, '@run': 2, '@configuration': 0, '@events': 0, '@mark': 1, '@shower': 1}),
                    ('03_two__py8_NNPDF23lo',
                     {'pdf': 1, 'generator': 0, '@events': 0, '@mark': 1, '@shower': 1},
                     {'generator': 0, 'pdf': 1, '@run': 2, '@configuration': 0, '@events': 0, '@mark': 1, '@shower': 1}),
                    ('03_two__hw7_MSTW08lo',
                     {'pdf': 0, 'generator': 1, '@events': 0, '@mark': 1, '@shower': 1},
                     {'generator': 1, 'pdf': 0, '@run': 2, '@configuration': 0, '@events': 0, '@mark': 1, '@shower': 1}),
                    ('03_two__hw7_NNPDF23lo',
                     {'pdf': 1, 'generator': 1, '@events': 0, '@mark': 1, '@shower': 1},
                     {'generator': 1, 'pdf': 1, '@run': 2, '@configuration': 0, '@events': 0, '@mark': 1, '@shower': 1}),
                    ('04_events__n1000',
                     {'@events': 0, '@mark': 2, '@shower': 1},
                     {'pdf': 1, 'generator': 2, '@run': 3, '@configuration': 0, '@events': 0, '@mark': 2, '@shower': 1}),
                    ('04_events__n10000',
                     {'@events': 1, '@mark': 2, '@shower': 1},
                     {'pdf': 1, 'generator': 2, '@run': 3, '@configuration': 0, '@events': 1, '@mark': 2, '@shower': 1})],
        'quantities': {'generator': ['py8', 'hw7', 'unset'],
                       'pdf': ['MSTW08lo', 'NNPDF23lo'],
                       '@run': ['01_one', '02_one', '03_two', '04_events'],
                       '@events': ['1k', '10k'],
                       '@configuration': ['one'],
                       '@mark': ['lo', 'nlo', 'unmarked'],
                       '@shower': ['new', 'unlabelled']},
        'vary': [['pdf'], ['@events'], ['@mark'], ['@shower'], ['generator']],
        'shadowed': {'01_one__MSTW08lo': '02_one__MSTW08lo', '01_one__NNPDF23lo': '02_one__NNPDF23lo'}}


def test_an_across_documents_members_and_quantities_are_as_they_were(scratch):
    """A load across Runs of two marks, a label, an events sweep and a rerun: its members' names, choices and values, and
    its quantities' tags, as `load_across` gave them before it was cut into stages."""
    where = folder_of("seam")
    a_run(where, "01_one", mark="lo", labels={"shower": "new"})
    a_run(where, "02_one", mark="lo", labels={"shower": "new"})
    a_run(where, "03_two", mark="nlo", generator=[0, 1], swept=True)
    an_events_run(where, "04_events", [1000, 10000], pdf=1, generator=None)
    doc, configuration, members = together(where)
    shown = {"members": [(m.point.name, m.point.choice, m.values) for m in members],
             "quantities": {name: q.tags for name, q in doc.quantities.items()},
             "vary": configuration.vary, "shadowed": doc.source["shadowed"]}
    assert shown == SEAM
