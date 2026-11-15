"""The run TOML's own checks (doc:validation): one bad file per rule, each with where and hint."""

from __future__ import annotations

import pytest

from runner import config
from runner.errors import HeimdallError

from helpers import parse, plan, raw


def fails(data, scratch, match):
    with pytest.raises(HeimdallError, match=match) as caught:
        parse(data, scratch)
    assert caught.value.where
    return caught.value


def test_the_base_config_parses(scratch):
    errand = parse(raw(), scratch)
    assert errand.configuration(None).tools == [["pythia", "rivet"]]
    assert errand.configuration(None).threads == 1


def test_c1_an_unknown_key_suggests_the_right_one(scratch):
    error = fails(raw(errand__cfgs__one__sweps=["pdf"]), scratch, "unknown key 'sweps'")
    assert "sweeps" in error.hint


def test_the_names_before_i112_are_refused_with_what_rewrites_them(scratch):
    """[run] is [errand], [run].project its assignment; the old forms (a table, a key, --set run.x, an import's
    only = ["run.…"]) are refused, each naming `heimdall migrate --names`."""
    from runner import config
    old = raw()
    old["run"] = {**old.pop("errand"), "project": "Demo"}
    error = fails(old, scratch, r"\[run\] is now \[errand\]")
    assert error.hint == "heimdall migrate --names rewrites it" and error.where.endswith("[run]")
    error = fails(raw(errand__project="Demo"), scratch, r"\[errand\]\.project is now \[errand\]\.assignment")
    assert "heimdall migrate --names" in error.hint
    with pytest.raises(HeimdallError, match=r"--set run\.threads: \[run\] is now \[errand\]") as caught:
        config.apply_sets(raw(), ["run.threads=4"])
    assert caught.value.hint.startswith("--set errand.threads=4")
    path = scratch / "old.toml"
    path.write_text('[run]\nname = "t"\nproject = "Demo"\nconfiguration = "one"\n', encoding="utf-8")
    with pytest.raises(HeimdallError, match=r"\[run\] is now \[errand\]") as caught:
        config.load(str(path))
    assert caught.value.hint == "heimdall migrate --names rewrites it"
    with pytest.raises(HeimdallError, match=r"'run\.cfgs\.one': \[run\] is now \[errand\]"):
        config._parts("run.cfgs.one", "an import's only")


@pytest.mark.parametrize("where, table", [
    ("[plot].title", {"plot__title": "x"}),
    ("[plot].sets.s.title_left", {"plot__sets": {"s": {"pages": "none", "title_left": "x"}}}),
    ("[plot.figures.f].title_right", {"plot__figures": {"f": {"objects": ["d01-*"], "title_right": "x"}}}),
])
def test_the_old_titles_are_refused_naming_their_slot(scratch, where, table):
    """title, title_left and title_right are the slots top_center, top_left and top_right of `titles` now: refused in
    [plot], a set or a figure, with what rewrites them."""
    import tomli_w
    from runner import config
    old = where.rsplit(".", 1)[1]
    slot = {"title": "top_center", "title_left": "top_left", "title_right": "top_right"}[old]
    path = scratch / "old.toml"
    path.write_text(tomli_w.dumps(raw(**table)), encoding="utf-8")
    with pytest.raises(HeimdallError, match=rf"^heimdall: {old} is now titles\.{slot}") as caught:
        config.load(str(path))
    assert caught.value.hint == "heimdall migrate <A>/<E> rewrites it" and caught.value.where.endswith(where)


def test_a_configurations_own_title_is_none_of_the_titles(scratch):
    """[errand.cfgs.<x>] title is the Run's header, another key: never refused, never moved."""
    errand = parse(raw(errand__cfgs__one__title="the long one"), scratch)
    assert errand.configuration(None).title == "the long one"


def test_the_old_titles_are_mapped_on_read_in_a_record():
    """A record's snapshot and an older plot document draw as they did: each old key read into its slot, a slot the
    document sets itself kept."""
    from runner import config
    old = {"plot": {"title": "all", "title_right": "R", "titles": {"top_right": "kept"},
                    "sets": {"s": {"title_left": "L"}}, "figures": {"f": {"objects": ["d01-*"], "title": "own"}}}}
    plot = config.renamed(old, "plot.toml", True)["plot"]
    assert plot["titles"] == {"top_center": "all", "top_right": "kept"} and "title" not in plot
    assert plot["sets"]["s"] == {"titles": {"top_left": "L"}}
    assert plot["figures"]["f"] == {"objects": ["d01-*"], "titles": {"top_center": "own"}}
    assert "`title` → `titles.top_center`" in config.OLD_NAMES


def test_c1_an_unknown_section(scratch):
    error = fails(raw(tool={"x": {}}), scratch, r"unknown section \[tool\]")
    assert "tools" in error.hint


def test_c1_a_wrong_type(scratch):
    fails(raw(errand__event_count="many"), scratch, "must be an integer")


def test_c2_the_default_configuration_must_exist(scratch):
    fails(raw(errand__configuration="nope"), scratch, "not a \\[errand.cfgs.<cfg>\\] table")


def test_configurations_are_run_cfgs_and_run_holds_only_its_own_keys(scratch):
    """V98: [errand.<cfg>] is refused with the form to write; a misspelt [errand] table is no configuration; a
    configuration may be named like a [errand] key, and a [errand] key that is a table is a type error."""
    data = raw(); data["errand"]["pdf"] = data["errand"]["cfgs"].pop("one"); data["errand"]["configuration"] = "pdf"
    with pytest.raises(HeimdallError, match=r"\[errand.pdf\] is a configuration, and configurations are \[errand.cfgs.<cfg>\] now") as error:
        parse(data, scratch)
    assert "[errand.cfgs.pdf]" in error.value.hint and "heimdall migrate" in error.value.hint
    with pytest.raises(HeimdallError, match=r"\[errand.defualts\] is a configuration") as error:
        parse(raw(errand__defualts={"event_count": 5}), scratch)
    assert "[errand.cfgs.defualts]" in error.value.hint
    with pytest.raises(HeimdallError, match="'threads' must be an integer"):
        parse(raw(errand__threads={"tools": [["pythia", "rivet"]]}), scratch)
    errand = parse(raw(errand__configuration="threads", errand__cfgs__threads={"tools": [["pythia", "rivet"]]}), scratch)
    assert "threads" in errand.configurations


def test_c2_a_named_configuration_must_exist(scratch):
    errand = parse(raw(), scratch)
    with pytest.raises(HeimdallError, match="no configuration 'on'") as caught:
        errand.configuration("on")
    assert "one" in caught.value.hint


def test_c3_sweeps_name_declared_quantities(scratch):
    fails(raw(errand__cfgs__one__sweeps=["pfd"]), scratch, "not a \\[quantities")


def test_c3_entangled_groups_have_equal_lengths(scratch):
    data = raw(errand__cfgs__one__sweeps=[["pdf", "other"]], quantities__other={"values": [1, 2, 3]})
    fails(data, scratch, "equal value counts")


def test_c4_plot_points_must_be_swept(scratch):
    fails(raw(errand__cfgs__one__sweeps=["pdf"], errand__cfgs__one__plot_points=["energies"]), scratch, "not swept")


def test_c5_tools_name_tool_tables(scratch):
    error = fails(raw(errand__cfgs__one__tools=[["pythia", "rivt"]]), scratch, "not a \\[tools.<tag>\\] table")
    assert "rivet" in error.hint


def test_c5_groups_nest_one_level(scratch):
    fails(raw(errand__cfgs__one__tools=[[["pythia"]]]), scratch, "nest one level")


def test_c12_climbing_out_is_refused(scratch):
    with pytest.raises(HeimdallError, match="climbs out"):
        plan(raw(tools__pythia__baseconfig="../ep.cmnd"), scratch)


def test_static_values_resolve_by_tag_value_or_index(scratch):
    for selector in ("NNPDF23lo", "LHAPDF6:NNPDF23_lo_as_0130_qed", "#2"):
        _, _, p = plan(raw(static={"pdf": selector}), scratch)
        assert p.values["pdf"] == 1


def test_a_bad_static_value_names_the_choices(scratch):
    with pytest.raises(HeimdallError, match="not a value") as caught:
        plan(raw(static={"pdf": "NNPDF23"}), scratch)
    assert "NNPDF23lo" in caught.value.hint


def test_set_overrides_one_value(scratch):
    from runner.config import apply_sets
    data = raw()
    apply_sets(data, ["errand.cfgs.one.threads=4", "static.pdf=MSTW08lo"])
    errand = parse(data, scratch)
    assert errand.configuration("one").threads == 4 and errand.static == {"pdf": "MSTW08lo"}


# ── V58: the vocabulary's shapes ──────────────────────────────────────────────────────────────

def test_a_vocabulary_quantity_takes_values_of_its_shape(scratch):
    good = raw(quantities__energies={"values": [[275, 18], [920, 27.5]], "tags": ["a", "b"]})
    parse(good, scratch)
    error = fails(raw(quantities__energies={"values": [275, 18]}), scratch, r"value 1 is 275, not a list of 2")
    assert "beam A, beam B" in error.hint
    fails(raw(quantities__beams={"values": [[2212, "e-"]]}), scratch, "not a list of 2")
    fails(raw(quantities__pdf={"values": [True]}), scratch, "not a string or an integer")


def test_a_quantity_the_vocabulary_lacks_is_the_users_own(scratch):
    parse(raw(quantities__pt0ref={"values": ["anything", 3.2], "key": {"pythia": "MultipartonInteractions:pT0Ref"}}), scratch)


def test_every_folder_maps_only_vocabulary_names():
    from runner import quantities
    master = quantities.load_master("Demo", None)
    names = set(quantities.vocabulary())
    for tool, table in master["quantities"].items():
        assert set(table["compatible_quantities"]) <= names, tool
    assert quantities.BUILTIN == ("events", "threads")


def test_a_users_quantity_may_state_its_shape(scratch):
    """V76: shape = "pdg" (the vocabulary's grammar) checks a quantity the vocabulary does not name."""
    good = raw(quantities__lepton={"key": {"pythia": "Beams:idB"}, "values": [11, -11], "shape": "pdg"})
    parse(good, scratch)
    with pytest.raises(HeimdallError, match="value 2 is '-11', not"):
        parse(raw(quantities__lepton={"key": {"pythia": "Beams:idB"}, "values": [11, "-11"], "shape": "pdg"}), scratch)
    with pytest.raises(HeimdallError, match="is not one"):
        parse(raw(quantities__lepton={"key": {"pythia": "Beams:idB"}, "values": [11], "shape": "integer"}), scratch)
    with pytest.raises(HeimdallError, match="the vocabulary's is"):
        parse(raw(quantities__energies={"values": [[275, 18]], "shape": "float"}), scratch)


# ── serial: an integer, or { auto_mode } (auto-serial) ────────────────────────────────────────────

def test_serial_is_an_integer_or_a_table_of_its_auto_mode_and_a_configuration_overrides_either(scratch):
    from runner import config
    from test_v3 import V3, written
    numbered = V3.replace('threads = 1', 'threads = 1\nserial  = { auto_mode = "occupy_first" }', 1)
    errand = config.load(written(scratch, numbered.replace('[cfgs.pdf]\n', '[cfgs.pdf]\nserial = 4\n'), "a.toml"))
    single, pdf = errand.configuration("single"), errand.configuration("pdf")
    assert (single.serial, single.serial_auto, single.serial_mode) == (None, True, "occupy_first")
    assert (pdf.serial, pdf.serial_auto) == (4, False) and errand.serial is None
    fixed = V3.replace('threads = 1', 'threads = 1\nserial  = 2', 1).replace('[cfgs.pdf]\n', '[cfgs.pdf]\nserial = {}\n')
    errand = config.load(written(scratch, fixed, "b.toml"))
    assert (errand.configuration("single").serial, errand.serial) == (2, 2)
    pdf = errand.configuration("pdf")
    assert (pdf.serial, pdf.serial_auto, pdf.serial_mode) == (None, True, "append_last")
    assert config.load(written(scratch, V3, "c.toml")).configuration("pdf").serial_mode == "append_last"


def test_a_bad_serial_auto_mode_is_refused_listing_both_and_a_table_in_a_v2_file_is_refused(scratch):
    from runner import config
    from test_v3 import V2, V3, written
    bad = V3.replace('threads = 1', 'threads = 1\nserial  = { auto_mode = "first" }', 1)
    with pytest.raises(HeimdallError, match="append_last, occupy_first"):
        config.load(written(scratch, bad, "a.toml"))
    with pytest.raises(HeimdallError, match="needs a v3 file"):
        config.load(written(scratch, V2.replace('threads       = 1', 'threads       = 1\nserial        = { auto_mode = "append_last" }', 1), "b.toml"))


def test_the_summarys_density_is_checked_with_stats():
    """[stats.summary]: one key, density, one of the five levels."""
    config.check_stats({"summary": {"density": "compact"}}, "t.toml: [stats]")
    with pytest.raises(HeimdallError, match="no density 'tight'") as caught:
        config.check_stats({"summary": {"density": "tight"}}, "t.toml: [stats]")
    assert caught.value.where == "t.toml: [stats].summary.density" and "spacious" in caught.value.hint
    with pytest.raises(HeimdallError, match=r"\[stats.summary\] has no key size"):
        config.check_stats({"summary": {"size": 10}}, "t.toml: [stats]")


def test_an_errand_name_may_be_left_out_when_each_configuration_names_its_own(scratch):
    """[errand].name is optional: each configuration's own name is its errand folder; one they all share is the
    errand's; with none for one of them it is refused, naming it; an output for the errand as a whole needs one name."""
    from runner import plotdoc, tools
    two = {"one": {"tools": [["pythia", "rivet"]], "name": "scan_a"}, "two": {"tools": [["pythia", "rivet"]], "name": "scan_b"}}
    errand = parse(raw(errand__name=None, errand__cfgs=two), scratch)
    assert errand.name is None
    assert [str(tools.run_dir(errand, c)) for c in errand.configurations.values()] == ["Demo/scan_a/one", "Demo/scan_b/two"]
    assert [config.run_name(errand, c) for c in errand.configurations.values()] == ["scan_a", "scan_b"]
    with pytest.raises(HeimdallError, match=r"the configurations go to 2 errand folders \(scan_a, scan_b\): name the errand "
                                            r"with \[errand\] name for plot --across"):
        plotdoc.write_across(parse(raw(errand__name=None, errand__cfgs=two,
                                       plot={"across": {"by_tag": {"curves": {"@tag": "all"}}}}), scratch))
    shared = {k: {**v, "name": "scan"} for k, v in two.items()}
    assert parse(raw(errand__name=None, errand__cfgs=shared), scratch).name == "scan"
    assert parse(raw(errand__cfgs=two), scratch).name == "t"                       # named: as before
    unnamed = {**two, "two": {"tools": [["pythia", "rivet"]]}, "three": {"tools": [["pythia", "rivet"]]}}
    fails(raw(errand__name=None, errand__cfgs=unnamed), scratch,
          r"errand\.cfgs\.two, errand\.cfgs\.three have no errand folder: set \[errand\] name, or errand\.cfgs\.two\.name "
          r"or errand\.cfgs\.three\.name\n")
    fails(raw(errand__name=None), scratch, r"errand\.cfgs\.one has no errand folder: set \[errand\] name, or errand\.cfgs\.one\.name\n")
