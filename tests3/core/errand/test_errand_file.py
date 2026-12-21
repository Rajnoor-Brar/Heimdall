"""The errand file's one form, read into the model by config's readers; a file of any other form is refused."""

from __future__ import annotations

from pathlib import Path

import pytest

from core.errand import config
from core.errand import config_model
from core.primitives import fileio
from core.tools import planning as session_plan
from core.ui.printers import plan as plan_printer
from core.errand import sweep
from core.tools.request import RunRequest
from core.primitives.errors import HeimdallError
from helpers import plans_of

V2 = """[errand]
name          = "pair"
assignment    = "Demo"
configuration = "single"
event_count   = 10
threads       = 1

[errand.cfgs.single]
sweeps = []
tools  = [["pythia", "rivet"], "yd2rt"]

[errand.cfgs.pdf]
sweeps = ["pdf"]
tools  = [["pythia", "rivet"], "yd2rt"]

[prelim]
fifo = ["events.hepmc"]

[static]
energies = "18x275"
pdf      = "MSTW08lo"

[tools.pythia]
tool        = "pythia"
baseconfig  = "ep.cmnd"
output_file = "events.hepmc"

[tools.rivet]
tool        = "rivet"
input       = "events.hepmc"
analyses    = ["photo_eic"]
output_file = "jets.yoda"

[tools.yd2rt]
tool        = "yd2rt"
input       = "jets.yoda"
output_file = "jets.root"

[quantities.energies]
values = [[275, 18]]
tags   = ["18x275"]
labels = ["18x275 GeV"]

[quantities.pdf]
values = ["LHAPDF6:MSTW2008lo68cl", "LHAPDF6:NNPDF23_lo_as_0130_qed"]
tags   = ["MSTW08lo", "NNPDF23lo"]
labels = ["MSTW 2008 LO", "NNPDF 2.3 LO"]
"""

V3 = """[errand]
assignment = "Demo"
name    = "pair"
configuration = "single"
events  = 10
threads = 1
chain   = [["pythia", "rivet"], "yd2rt"]

[tools.pythia]
card   = "ep.cmnd"
output = "events.hepmc"            # a FIFO: rivet reads it in the same group

[tools.rivet]
input    = "pythia"               # by its producer
analyses = ["photo_eic"]
output   = "jets.yoda"

[tools.yd2rt]
input  = "rivet"
output = "jets.root"

[quantities.energies]
fixed  = "18x275"
points = [{ tag = "18x275", value = [275, 18], label = "18x275 GeV" }]

[quantities.pdf]
fixed  = "MSTW08lo"
points = [
  { tag = "MSTW08lo",  value = "LHAPDF6:MSTW2008lo68cl",         label = "MSTW 2008 LO" },
  { tag = "NNPDF23lo", value = "LHAPDF6:NNPDF23_lo_as_0130_qed", label = "NNPDF 2.3 LO" },
]

[cfgs.single]
description = "One run at the fixed point"

[cfgs.pdf]
points = "pdf"
"""


def written(scratch: Path, text: str, name: str = "run.toml") -> str:
    """The errand file in scratch, with the fixture's cards beside it (a bare name is beside the file naming it)."""
    import shutil
    from core.primitives.paths import configs_root
    path = scratch / name
    path.write_text(text, encoding="utf-8")
    for card in (configs_root() / "Demo").iterdir():
        if card.suffix != ".toml" and card.is_file() and not (scratch / card.name).exists():
            shutil.copy(card, scratch / card.name)
    return str(path)


def load(scratch: Path, text: str, name: str = "run.toml") -> config_model.Errand:
    return config.load(written(scratch, text, name))


def test_an_input_names_its_producer(scratch):
    errand = load(scratch, V3)
    assert errand.tools["rivet"].input == ["events.hepmc"] and errand.tools["yd2rt"].input == ["jets.yoda"]
    assert errand.tools["pythia"].uses == "pythia" and errand.tools["pythia"].card == ["ep.cmnd"]


def test_interfaces_are_inferred_from_the_chain(scratch):
    """Same group: a FIFO; a later group: a product, or a scratch file when the producer says keep = false."""
    text = V3.replace('chain   = [["pythia", "rivet"], "yd2rt"]', 'chain   = ["pythia", "rivet", "yd2rt"]')
    text = text.replace('output = "events.hepmc"            # a FIFO: rivet reads it in the same group',
                        'output = "events.hepmc"\nkeep   = false')
    errand = load(scratch, text)
    assert errand.pick("single").prelim == {"files": ["events.hepmc"]}      # scratch, in the point's folder
    errand = load(scratch, text.replace("keep   = false", ""))
    assert errand.pick("single").prelim == {}                              # a product: results/


def test_a_compound_quantity_sweeps_its_fields_together(scratch):
    """doc:errand-file example 2: one row per point, a value per field; the points are named by its tags."""
    text = V3.replace('[cfgs.pdf]\npoints = "pdf"', '''[cfgs.nuclei]
points = "collision"

[quantities.collision]
fields = { energies = "energies", nucleus = { pythia = "PDF:nPDFBeamA" }, npdf = { pythia = "PDF:useHardNPDFA" } }
points = [
  { tag = "p",  label = "p",  energies = [130, 9], nucleus = 2212,       npdf = false },
  { tag = "Au", label = "Au", energies = [100, 9], nucleus = 1000791970, npdf = true },
]''')
    text = text.replace('''[quantities.energies]
fixed  = "18x275"
points = [{ tag = "18x275", value = [275, 18], label = "18x275 GeV" }]
''', "")
    errand, conf, points, plans = plans_of(written(scratch, text), "nuclei")
    assert [p.name for p in points] == ["p", "Au"]                                    # not p_p_p
    assert errand.quantities["collision_npdf"].silent and not errand.quantities["energies"].silent
    card = plans[1].rendered["pythia"].card_lines
    assert "PDF:nPDFBeamA = 1000791970" in card and "PDF:useHardNPDFA = on" in card
    assert "Beams:eA = 100" in card and "Beams:eB = 9" in card


def test_a_field_of_several_native_keys_is_refused_not_a_traceback(scratch):
    """A field names one native key per tool: a list of them is refused where it is written, naming the tool."""
    binding = 'fields = { nucleus = { pythia = ["PDF:nPDFBeamA", "PDF:nPDFBeamB"] } }'
    rows = 'points = [{ tag = "p", nucleus = 2212 }]'
    text = V3.replace('[cfgs.pdf]\npoints = "pdf"', f'''[cfgs.nuclei]
points = "collision"

[quantities.collision]
{binding}
{rows}''')
    with pytest.raises(HeimdallError, match="one native key per tool") as caught:
        plans_of(written(scratch, text), "nuclei")
    assert "pythia" in str(caught.value) and "collision" in caught.value.where


def test_events_as_a_list_make_one_configuration_per_count(scratch):
    errand = load(scratch, V3.replace('[cfgs.pdf]\npoints = "pdf"', '[cfgs.pdf]\npoints = "pdf"\nevents = [100, 2500]'))
    assert errand.runs("pdf") == ["pdf_100", "pdf_2.5k"]
    assert [errand.configurations[k].events for k in errand.runs("pdf")] == [100, 2500]
    assert errand.configurations["pdf_2.5k"].folder == "pdf"                     # its count is the suffix's
    assert config_model.label_of(errand.configurations["pdf_2.5k"]) == "pdf_2.5k"
    with pytest.raises(HeimdallError, match="several configurations, one per event count"):
        errand.pick("pdf")


def test_beams_are_one_quantity(scratch):
    text = V3.replace('''[quantities.energies]
fixed  = "18x275"
points = [{ tag = "18x275", value = [275, 18], label = "18x275 GeV" }]''', '''[quantities.beams]
fixed  = "ep275"
points = [{ tag = "ep275", label = "18x275 GeV e-p", a = { id = 2212, energy = 275 }, b = { id = 11, energy = 18 } }]''')
    errand = load(scratch, text)
    assert errand.quantities["beams"].values == [[2212, 11]] and errand.quantities["energies"].values == [[275, 18]]
    assert errand.pick("single").fixed == {"beams": "ep275", "energies": "ep275", "pdf": "MSTW08lo"}


def test_the_seed_is_one_key(scratch):
    errand = load(scratch, V3.replace("threads = 1\n", "threads = 1\nseed    = 7\n", 1))
    assert errand.pick("single").seed == 7


@pytest.mark.parametrize("change, message", [
    (('card   = "ep.cmnd"', 'tool = "pythia"\ncard   = "ep.cmnd"'), "unknown key 'tool'"),
    (('card   = "ep.cmnd"', 'baseconfig = "ep.cmnd"'), "unknown key 'baseconfig'"),
    (('points = "pdf"', 'sweeps = ["pdf"]'), "unknown key 'sweeps'"),
    (('fixed  = "MSTW08lo"\n', 'fixed  = "MSTW08lo"\ntags = ["x"]\n'), "unknown key 'tags'"),
    (('[cfgs.pdf]\npoints = "pdf"', '[cfgs.pdf]\npoints = "pfd"'),          # V585: undeclared, still
     r"points names 'pfd', which is not a \[quantities.<q>\] table"),
])
def test_a_v2_key_is_an_unknown_key(scratch, change, message):
    with pytest.raises(HeimdallError, match=message):
        load(scratch, V3.replace(*change))


UNUSED = V3 + """
[quantities.tune]
to     = { pythia = "Tune:ee" }
points = [{ tag = "t7", value = 7 }, { tag = "t1", value = 1 }]
"""


def test_a_quantity_no_configuration_uses_is_said_once_and_changes_nothing(scratch, capsys):
    """V585: declared, neither varied nor fixed (its configurations commented out): said, not refused; read twice in
    one process, said once; in no point's card or identity."""
    from helpers import plans_of
    path = written(scratch, UNUSED)
    config.load(path)
    config.load(path)
    said = capsys.readouterr().err
    assert said.count("quantity 'tune' is declared but no configuration varies or fixes it: unused this run") == 1
    assert "[quantities.tune]" in said
    *_, mine = plans_of(path, "pdf")
    *_, theirs = plans_of(written(scratch, V3, "without.toml"), "pdf")
    assert [p.identity for p in mine] == [p.identity for p in theirs]
    assert all("Tune:ee" not in str(p.rendered["pythia"].identity_parts["card"]) for p in mine)


def test_a_file_that_is_not_v3_is_refused(scratch):
    """One form: an errand file without v3's tables is no errand file of this Heimdall; a v2 table in a v3 file is
    an unknown table, with nothing to rename it to."""
    with pytest.raises(HeimdallError, match=r"not an errand file of this Heimdall: it has no \[file\], \[cfgs\] or \[errand\] chain") as caught:
        load(scratch, V2)
    assert caught.value.hint == "docs: errand-file" and caught.value.where.endswith("run.toml")
    with pytest.raises(HeimdallError, match=r"unknown table \[static\]") as caught:
        load(scratch, V3 + '\n[static]\npdf = "MSTW08lo"\n', "static.toml")
    assert "v2" not in caught.value.message and "fixed" not in caught.value.hint     # a closeness guess at most


def test_file_has_no_schema_key(scratch):
    """One form, so nothing says which: [file] schema is an unknown key."""
    with pytest.raises(HeimdallError, match="schema") as caught:
        load(scratch, "[file]\nschema = 3\n\n" + V3, "said.toml")
    assert "[file]" in caught.value.where or "[config]" in caught.value.where
    assert not hasattr(load(scratch, V3), "form")


def test_errand_configuration_names_the_one_run(scratch):
    """[errand] configuration is the configuration a file runs; run is no key of [errand], and nothing names it."""
    assert load(scratch, V3).raw["errand"]["configuration"] == "single"
    assert config.load(written(scratch, V3), sets=["errand.configuration=pdf"]).raw["errand"]["configuration"] == "pdf"
    with pytest.raises(HeimdallError, match="unknown key 'run'") as caught:
        load(scratch, V3.replace('configuration = "single"', 'run = "single"'), "old.toml")
    assert "configuration" not in (caught.value.hint or "").split("known keys")[0]
    with pytest.raises(HeimdallError, match="run"):
        config.load(written(scratch, V3), sets=["errand.run=pdf"])


def test_an_imported_tool_table_merges_key_by_key(scratch):
    """doc:errand-file: a v3 file changes one key of an imported tool, not the whole table (v2 replaced it)."""
    common = scratch / "common.toml"
    common.write_text(V3.replace('[cfgs.single]\ndescription = "One run at the fixed point"\n', "")
                      .replace('[cfgs.pdf]\npoints = "pdf"\n', ""), encoding="utf-8")
    mine = f'[file]\nimport = ["{common}"]\n\n[errand]\nassignment = "Demo"\nname = "mine"\nconfiguration = "one"\n\n' \
           '[tools.rivet]\nanalyses = ["photo_eic:R=0.7"]\n\n[cfgs.one]\npoints = "pdf"\n'
    errand = load(scratch, mine, "mine.toml")
    assert errand.tools["rivet"].extra["analyses"] == ["photo_eic:R=0.7"]
    assert errand.tools["rivet"].output == ["jets.yoda"] and errand.tools["rivet"].input == ["events.hepmc"]


@pytest.fixture
def importing(scratch):
    """An errand file that imports another, which gives its configurations, tools and quantities: (the importer's
    text, the imported file), the imported file then spoilt by a test."""
    common = scratch / "common.toml"
    common.write_text(V3, encoding="utf-8")
    mine = f'[file]\nimport = ["{common}"]\n\n[errand]\nassignment = "Demo"\nname = "mine"\nconfiguration = "pdf"\n'
    return mine, common


@pytest.mark.parametrize("bad, refused", [
    ('[cfgs.pdf.typo]\nx = 1\n', "unknown table"),
    ('[plot.bogus]\nx = 1\n', "unknown table"),
    ('[quantities.pdf.bogus]\nx = 1\n', "unknown"),
    ('[stats]\nbogus = 1\n', "unknown key 'bogus'"),
    ('[slurm]\ncpus = "many"\n', "'cpus' must be"),
])
def test_a_refusal_of_an_imported_key_names_the_file_that_wrote_it(scratch, importing, bad, refused):
    mine, common = importing
    common.write_text(common.read_text(encoding="utf-8") + "\n" + bad, encoding="utf-8")
    with pytest.raises(HeimdallError, match=refused) as caught:
        load(scratch, mine, "mine.toml")
    assert str(caught.value.where).startswith(str(common)), caught.value.where
    assert "mine.toml" not in str(caught.value.where)


def test_a_d_key_in_an_imported_configuration_changes_that_key_alone(scratch, importing):
    """-D comes last, over everything a file gives (doc:errand-file), an imported table's key included. It was
    applied before the imports, so `-D cfgs.pdf.events` made a table of `events` alone that shadowed the imported one."""
    mine, _ = importing
    plain = config.load(written(scratch, mine, "mine.toml")).pick("pdf")
    errand = config.load(written(scratch, mine, "mine.toml"), sets=["cfgs.pdf.events=7"])
    assert errand.pick("pdf").events == 7
    assert errand.pick("pdf").vary == plain.vary and plain.vary
    assert errand.pick("pdf").description == plain.description


def test_a_d_key_of_file_still_decides_the_imports(scratch, importing):
    """[file]'s keys decide what is imported, so -D sets them before the imports are read."""
    mine, common = importing
    other = scratch / "other.toml"
    other.write_text(common.read_text(encoding="utf-8").replace('points = "pdf"', 'points = "pdf"\nevents = 3'),
                     encoding="utf-8")
    errand = config.load(written(scratch, mine, "mine.toml"), sets=[f'file.import=["{other}"]'])
    assert errand.pick("pdf").events == 3


def test_a_refusal_of_a_d_key_names_the_command_line(scratch):
    with pytest.raises(HeimdallError, match="unknown key 'tag'") as caught:
        config.load(written(scratch, V3), sets=["errand.tag=x"])
    assert str(caught.value.where).startswith("the command line (-D errand.tag=x)"), caught.value.where


def test_the_card_shows_where_each_line_comes_from(scratch, capsys):
    from core.cli import commands as cli
    path = written(scratch, V3)
    assert cli.main(["run", path, "pdf", "--plan", "--card", "pythia", "--points", "NNPDF23lo"]) == 0
    shown = capsys.readouterr().out
    assert "pythia's card for point NNPDF23lo" in shown
    assert "← [quantities.pdf] = NNPDF23lo, over ep.cmnd:" in shown
    assert "← the runner (the seed)" in shown and "!" not in shown


@pytest.mark.parametrize("change, message", [
    (('analyses = ["photo_eic"]', 'analyses = ["photo_eic"]\nthreads  = 4'), "'threads' belongs in \\[errand\\] \\(or a configuration\\)"),
    (('[cfgs.pdf]\npoints = "pdf"', '[cfgs.pdf]\npoints = "pdf"\nformats = ["png"]'), "'formats' belongs in \\[plot\\.output\\]"),
    (('analyses = ["photo_eic"]', 'analyses = ["photo_eic"]\npoints = "pdf"'), "'points' belongs in \\[errand\\] \\(or a configuration\\)"),
])
def test_a_key_in_the_wrong_table_names_its_table(scratch, change, message):
    """doc:plots, 06_Plan's row: `threads = 4` in a tool table says where threads goes."""
    with pytest.raises(HeimdallError) as caught:
        plans_of(written(scratch, V3.replace(*change)), "pdf")
    assert caught.value.hint and __import__("re").search(message, caught.value.hint), caught.value.hint


def test_heimdall_check_names_tool_tables_nothing_uses(scratch):
    from core.offices import configs as house
    errand = load(scratch, V3.replace("[tools.yd2rt]", '[tools.spare]\nuses = "yd2rt"\ninput = "rivet"\noutput = "x.root"\n\n[tools.yd2rt]'))
    assert house.unused_tools(errand) == ["[tools.spare] is defined but no configuration runs it or names it in generate_cards"]
    assert house.unused_tools(load(scratch, V3)) == []


def test_the_editor_schema_takes_the_fixture_and_catches_a_typo():
    """run.schema.json takes every fixture config; a shipped tool's table is closed, so a misspelt key is flagged
    in the editor, as is an unknown key of [errand]."""
    jsonschema = pytest.importorskip("jsonschema")
    import json
    import tomllib
    from support import REPO
    from core.errand import schema
    tree = schema.json_schema()
    check = jsonschema.Draft7Validator(tree)
    for path in (REPO / "tests" / "fixtures" / "work" / "configs").rglob("*.toml"):
        assert not list(check.iter_errors(tomllib.loads(path.read_text(encoding="utf-8")))), path.name
    wrong = tomllib.loads(V3.replace('analyses = ["photo_eic"]', 'analysis = ["photo_eic"]'))
    assert any("analysis" in e.message for e in check.iter_errors(wrong))
    unknown = tomllib.loads(V3)
    unknown["errand"]["zz_unknown"] = 1
    assert any("zz_unknown" in e.message for e in check.iter_errors(unknown))
    assert json.loads((REPO / "framework3" / "schemas" / "run.schema.json").read_text(encoding="utf-8")) == tree   # make schema
    assert not (REPO / "framework3" / "schemas" / "run.v3.schema.json").exists()


# ── serials and "default" (6.3) ────────────────────────────────────────────────────────────────────────

def _planned(path: str, key: str, sets=(), rerun: bool = False):
    return session_plan.build_plans(RunRequest(config=path, overrides=tuple(sets), rerun=rerun), key)


@pytest.fixture
def trees_of_its_own(scratch, monkeypatch):
    """records/, logs/ and results/ of this test alone: a folder's number depends on what is on disk."""
    monkeypatch.setenv("HEIMDALL_RECORDS", str(scratch / "records"))
    monkeypatch.setenv("HEIMDALL_CACHE", str(scratch / "cache"))
    monkeypatch.setenv("HEIMDALL_RESULTS", str(scratch / "results"))
    return scratch


def _complete(planned) -> None:
    """Each point as a finished run leaves it: its .complete marker, holding its identity (a pooled point's, the library
    key, in its entry, which the Run links)."""
    from core.tools import library
    from core.tools import record
    for plan in planned.plans:
        plan.out.mkdir(parents=True, exist_ok=True)
        if plan.library:
            library.link(plan)
        fileio.write_atomic(record.complete_marker(plan), record.marker_text(plan) + "\n")


def _ran(planned) -> None:
    """A run's records: its points complete, and its config/ with what it was given (its baseline)."""
    from core.tools import planning as configure
    from core.tools import record_snapshot
    _complete(planned)
    record_snapshot.write_snapshot(planned.errand, planned.configuration, planned.every, configure.given_stages(planned))


def test_the_runner_numbers_a_folder_without_a_serial(scratch, trees_of_its_own):
    """doc:errand-file: no serial, so the runner picks the number: the Run whose recorded baseline is this one; a change
    of the baseline gets a new number and never overwrites; undoing the change finds its folder again."""
    path = written(scratch, V3.replace('name    = "pair"', 'name    = "numbered"'), "numbered.toml")
    first = _planned(path, "pdf")
    assert first.configuration.serial == 1 and first.plans[0].folders.record.name == "01_pdf"
    assert "the first" in first.configuration.serial_note
    _ran(first)
    again = _planned(path, "pdf")
    assert again.configuration.serial == 1                                      # this baseline
    assert again.configuration.serial_lines == ["serial: 01_pdf has this baseline: its complete points are skipped"]
    changed = _planned(path, "pdf", sets=["errand.events=20"])                     # --set in v3's own names
    assert changed.configuration.events == 20 and changed.configuration.serial == 2
    assert "new, by append_last" in changed.configuration.serial_note
    _ran(changed)
    assert _planned(path, "pdf").configuration.serial == 1                     # the change undone: its folder
    assert _planned(path, "pdf", sets=["errand.events=20"]).configuration.serial == 2


def test_a_set_serial_refuses_to_overwrite_other_inputs(scratch, trees_of_its_own, capsys):
    """doc:errand-file: a serial the file sets keeps its folder, and a changed configuration is refused there, with
    the bump as the hint; --rerun says to overwrite."""
    path = written(scratch, V3.replace('name    = "pair"', 'name    = "kept"\nserial  = 3'), "kept.toml")
    _complete(_planned(path, "pdf"))
    same = _planned(path, "pdf")
    assert same.configuration.serial == 3 and not same.configuration.serial_auto and session_plan.overwrites(same) == []
    changed = _planned(path, "pdf", sets=["errand.events=20"])
    with pytest.raises(HeimdallError, match="would overwrite them") as error:
        session_plan.refuse_overwrites(changed, RunRequest(config='', rerun=False))
    assert "serial = 4" in error.value.hint and "--rerun" in error.value.hint and "[errand]" in error.value.where
    session_plan.refuse_overwrites(changed, RunRequest(config='', rerun=True))
    session_plan.refuse_overwrites(changed, RunRequest(config='', rerun=False), frozenset({"post", "plot"}))   # no point runs
    plan_printer.print_plan(changed.errand, changed.configuration, changed.plans, pre_plan=changed.pre)
    assert "running refuses to overwrite them (serial = 4, or --rerun)" in capsys.readouterr().out


def test_a_numbered_folder_is_one_configurations(scratch):
    text = V3 + '\n[cfgs.other]\nfolder = "pdf"\nserial = 1\npoints = "pdf"\n'
    with pytest.raises(HeimdallError, match="'pdf' and 'other' would both write Demo/pair/NN_pdf"):
        load(scratch, text)
    with pytest.raises(HeimdallError, match="would both write Demo/pair/01_pdf"):
        load(scratch, V3.replace("[cfgs.pdf]", "[cfgs.pdf]\nserial = 1") + '\n[cfgs.other]\nfolder = "pdf"\nserial = 1\npoints = "pdf"\n', "two.toml")


def test_default_is_the_layer_below_and_native_the_tools_own(scratch):
    """doc:errand-file: in v3, [plot.axes.y] gutter = "default" is as if absent (the schema's 0.5); "native" is the
    drawing tool's own, at any level."""
    from plots import plot_style
    assert "gutter" not in load(scratch, V3 + '\n[plot.axes.y]\ngutter = "default"\n').plot.get("axes", {}).get("y", {})
    assert load(scratch, V3 + '\n[plot.axes.y]\ngutter = "native"\n').plot["axes"]["y"]["gutter"] == "native"
    gutter = lambda value: {"axes": {"y": {"gutter": value}}}
    assert plot_style.chosen("axes.y.gutter", 0.5, "tool's", ({}, gutter("native"))) == "tool's"
    assert plot_style.chosen("axes.y.gutter", 0.5, "tool's", (gutter("native"), gutter(0.3))) == "tool's"
    assert plot_style.chosen("axes.y.gutter", 0.5, "tool's", (gutter("default"), gutter(0.3))) == 0.3
    with pytest.raises(HeimdallError, match="'threads' must be"):
        load(scratch, V3.replace("threads = 1", 'threads = "native"'))


def test_an_imports_only_and_drop_take_v3_names(scratch):
    """A v3 file names what it takes and drops of an import in its own names: cfgs.<name>, file.vars."""
    common = written(scratch, V3, "shared.toml")
    mine = f'[file]\nimport = [{{ from = "{common}", only = ["cfgs.pdf", "tools", "quantities", "errand.chain"] }}]\n\n' \
           '[errand]\nassignment = "Demo"\nname = "taker"\nconfiguration = "pdf"\nevents = 10\n'
    errand = load(scratch, mine, "taker.toml")
    assert list(errand.configurations) == ["pdf"] and errand.pick("pdf").vary == ["pdf"]
    dropping = f'[file]\nimport = ["{common}"]\ndrop = ["cfgs.single"]\n\n[errand]\nassignment = "Demo"\nname = "dropper"\nconfiguration = "pdf"\n'
    assert "single" not in load(scratch, dropping, "dropper.toml").configurations
    with pytest.raises(HeimdallError, match="drop names"):
        load(scratch, dropping.replace("cfgs.single", "cfgs.singel"), "dropper.toml")


def test_a_dotted_key_is_the_files_own(scratch):
    """-D names a key as the file writes it: cfgs.<name>.points, errand.events; v2's errand.event_count is unknown."""
    path = written(scratch, V3)
    errand = config.load(str(path), sets=["cfgs.pdf.points=[]", "errand.events=5"])
    assert len(sweep.points(errand, errand.pick("pdf"))) == 1 and errand.raw["errand"]["events"] == 5
    with pytest.raises(HeimdallError, match="unknown key 'event_count'") as caught:
        config.load(str(path), sets=["errand.event_count=5"])
    assert "events" in caught.value.hint
