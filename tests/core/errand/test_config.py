"""The run TOML's own checks (doc:validation): one bad file per rule, each with where and hint."""

from __future__ import annotations

import pytest

from core.errand import config, config_check
from core.primitives.errors import HeimdallError

from helpers import parse, plan, plans, raw, file_text


def fails(data, scratch, match):
    with pytest.raises(HeimdallError, match=match) as caught:
        parse(data, scratch)
    assert caught.value.where
    return caught.value


def test_the_base_config_parses(scratch):
    errand = parse(raw(), scratch)
    assert errand.pick(None).chain == [["pythia", "rivet"]]
    assert errand.pick(None).threads == 1


def test_c1_an_unknown_key_suggests_the_right_one(scratch):
    error = fails(raw(errand__cfgs__one__pointss="pdf"), scratch, "unknown key 'pointss'")
    assert "points" in error.hint


def test_the_names_before_i112_are_unknown(scratch):
    """[run] and [errand].project are an unknown table and key, as --set run.x is; nothing names a rewrite."""
    path = scratch / "old.toml"
    path.write_text('[file]\n[run]\nname = "t"\nproject = "Demo"\nconfiguration = "one"\n', encoding="utf-8")
    with pytest.raises(HeimdallError, match=r"unknown table \[run\]") as caught:
        config.load(str(path))
    assert "migrate" not in (caught.value.hint or "")
    path.write_text('[file]\n[errand]\nname = "t"\nassignment = "Demo"\nproject = "Demo"\n', encoding="utf-8")
    with pytest.raises(HeimdallError, match="unknown key 'project'"):
        config.load(str(path))
    path.write_text(file_text(raw()), encoding="utf-8")
    with pytest.raises(HeimdallError, match=r"unknown table \[run\]"):
        config.load(str(path), sets=["run.threads=4"])


def test_a_configurations_own_title_is_none_of_the_titles(scratch):
    """[errand.cfgs.<x>] title is the Run's header, another key: never refused, never moved."""
    errand = parse(raw(errand__cfgs__one__title="the long one"), scratch)
    assert errand.pick(None).title == "the long one"


#: Each old name of the rename tables (`[score]`, a page's `title_left`, a figure's class `statistic`, …), as a table
#: a file might still hold: the table it goes under and its text there.
OLD_KEYS = [
    ("score", {"score": {"veto": 2}}),
    ("legend_statistic", {"plot": {"legend_statistic": "chi2_ndf"}}),
    ("title_left", {"plot": {"title_left": "L"}}),
    ("statistic", {"plot": {"figures": {"f": {"class": "statistic", "objects": ["d01-*"]}}}}),
    ("normalise", {"ranking": {"normalise": "median"}}),
]


def test_c1_an_unknown_section(scratch):
    error = fails(raw(tool={"x": {}}), scratch, r"unknown table \[tool\]")
    assert "tools" in error.hint


def test_c1_a_wrong_type(scratch):
    fails(raw(errand__event_count="many"), scratch, "must be an integer")


def test_c2_the_errands_configuration_must_exist(scratch):
    fails(raw(errand__configuration="nope"), scratch, "not a \\[cfgs.<name>\\] table")


def test_configurations_are_run_cfgs_and_run_holds_only_its_own_keys(scratch):
    """A table in [errand] that is no key of it is an unknown table; a configuration may be named like a [errand] key,
    and a [errand] key that is a table is a type error."""
    with pytest.raises(HeimdallError, match=r"unknown table \[errand.defualts\]"):
        parse(raw(errand__defualts={"event_count": 5}), scratch)
    with pytest.raises(HeimdallError, match="'threads' must be an integer"):
        parse(raw(errand__threads={"tools": [["pythia", "rivet"]]}), scratch)
    errand = parse(raw(errand__configuration="threads", errand__cfgs__threads={"tools": [["pythia", "rivet"]]}), scratch)
    assert "threads" in errand.configurations


def test_c2_a_named_configuration_must_exist(scratch):
    errand = parse(raw(), scratch)
    with pytest.raises(HeimdallError, match="no configuration 'on'") as caught:
        errand.pick("on")
    assert "one" in caught.value.hint


def test_c3_sweeps_name_declared_quantities(scratch):
    fails(raw(errand__cfgs__one__sweeps=["pfd"]), scratch, "not a \\[quantities")


def test_c3_a_product_holds_no_product(scratch):
    error = fails(raw(errand__cfgs__one__sweeps=[{"pdf": {"energies": "all"}}]), scratch, "a value spec, not a table")
    assert "compound quantity" in error.hint


def test_c4_plot_points_must_be_swept(scratch):
    fails(raw(errand__cfgs__one__sweeps=["pdf"], errand__cfgs__one__plot_points=["energies"]), scratch, "not swept")


def test_c5_tools_name_tool_tables(scratch):
    error = fails(raw(errand__cfgs__one__tools=[["pythia", "rivt"]]), scratch, "not a \\[tools.<name>\\] table")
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
    from core.errand.config_chain import apply_sets
    data = raw()
    apply_sets(data, ["errand.cfgs.one.threads=4", "static.pdf=MSTW08lo"])
    errand = parse(data, scratch)
    assert errand.pick("one").threads == 4 and errand.fixed == {"pdf": "MSTW08lo"}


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
    from core.errand import quantities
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
    from core.errand import config
    from helpers import V3, written
    numbered = V3.replace('threads = 1', 'threads = 1\nserial  = { auto_mode = "occupy_first" }', 1)
    errand = config.load(written(scratch, numbered.replace('[cfgs.pdf]\n', '[cfgs.pdf]\nserial = 4\n'), "a.toml"))
    single, pdf = errand.pick("single"), errand.pick("pdf")
    assert (single.serial, single.serial_auto, single.serial_mode) == (None, True, "occupy_first")
    assert (pdf.serial, pdf.serial_auto) == (4, False) and errand.serial is None
    fixed = V3.replace('threads = 1', 'threads = 1\nserial  = 2', 1).replace('[cfgs.pdf]\n', '[cfgs.pdf]\nserial = {}\n')
    errand = config.load(written(scratch, fixed, "b.toml"))
    assert (errand.pick("single").serial, errand.serial) == (2, 2)
    pdf = errand.pick("pdf")
    assert (pdf.serial, pdf.serial_auto, pdf.serial_mode) == (None, True, "append_last")
    assert config.load(written(scratch, V3, "c.toml")).pick("pdf").serial_mode == "append_last"


def test_a_bad_serial_auto_mode_is_refused_listing_both(scratch):
    from core.errand import config
    from helpers import V3, written
    bad = V3.replace('threads = 1', 'threads = 1\nserial  = { auto_mode = "first" }', 1)
    with pytest.raises(HeimdallError, match="append_last, occupy_first"):
        config.load(written(scratch, bad, "a.toml"))


def test_the_summarys_recipe_is_checked_with_stats():
    """[stats.summary]: a recipe over the summary preset (round 43 P1.3), density one of the five levels, any other key
    refused naming the known ones."""
    config_check.stats_rules({"summary": {"density": "compact", "drop": ["pages"]}}, "t.toml: [stats]")
    with pytest.raises(HeimdallError, match="takes no 'tight'") as caught:
        config_check.stats_rules({"summary": {"density": "tight"}}, "t.toml: [stats]")
    assert caught.value.where == "t.toml: [stats].summary: density" and "'spacious'" in caught.value.hint
    with pytest.raises(HeimdallError, match="recipe has no key 'size'") as caught:
        config_check.stats_rules({"summary": {"size": 10}}, "t.toml: [stats]")
    assert "layout" in caught.value.hint


def test_legend_metric_takes_the_registrys_metrics(tmp_path):
    """[plot.legend] metric's choices are filled from the statistics registry when the schema loads."""
    from core.errand import schema
    choices = schema.keys("legend")["metric"]["choices"]
    assert choices[0] == "none" and {"chi2_ndf", "chi2_sigma", "log_yield_ratio"} <= set(choices) and "registry" not in choices
    assert "metric" not in schema.keys("figure")                  # round 50 P1.3: class = "metric" is refused, its key gone
    schema.check({"metric": "chi2_sigma"}, "legend", "t")
    with pytest.raises(HeimdallError) as caught:
        schema.check({"metric": "chi2_sigmaa"}, "legend", "t")
    assert "chi2_sigma" in (caught.value.hint or "")


def test_the_model_takes_only_its_fields(scratch):
    """The four model classes have slots: a misspelt field is an AttributeError, never a silent new attribute."""
    errand = parse(raw(), scratch)
    configuration = errand.pick(None)
    with pytest.raises(AttributeError):
        configuration.event_count_typo = 1
    for model in (errand, next(iter(errand.tools.values())), next(iter(errand.quantities.values()))):
        with pytest.raises(AttributeError):
            model.typo = 1


def test_the_assignment_need_not_match_its_folder_and_defaults_to_it(scratch):
    """`assignment` names where Runs go, not where the file is: a file in configs/x/ may name y, one naming none is x,
    and one outside configs/<folder>/ names its own."""
    from helpers import parse_at
    from core.primitives import paths
    from core.tools import tools_point
    with paths.configs_at(scratch / "configs"):
        named = parse_at(raw(errand__assignment="y"), scratch / "configs" / "x" / "a.toml")
        assert named.assignment == "y" and tools_point.run_dir(named, named.pick(None)).parts[0] == "y"
        assert named.folder == scratch / "configs" / "x"                  # its bare names are beside it
        assert parse_at(raw(errand__assignment=None), scratch / "configs" / "x" / "b.toml").assignment == "x"
        with pytest.raises(HeimdallError, match=r"\[errand\] needs 'assignment'") as caught:
            parse_at(raw(errand__assignment=None), scratch / "c.toml")
        assert "outside configs/" in caught.value.hint


def test_two_folders_of_one_assignment_may_not_write_one_run_folder(scratch):
    """A file in configs/x/ naming `assignment = "y"` beside configs/y/: refused where their configurations would write
    one Run folder, as an import's are (V100); another name writes elsewhere and loads."""
    from helpers import file_text
    from core.primitives import paths
    root = scratch / "configs"
    for folder, data in (("y", raw(errand__assignment=None, quantities=None)), ("x", raw(errand__assignment="y", quantities=None))):
        (root / folder).mkdir(parents=True)
        (root / folder / "t.toml").write_text(file_text(data), encoding="utf-8")
        for card in beside_cards():
            (root / folder / card.name).write_bytes(card.read_bytes())
    with paths.configs_at(root):
        with pytest.raises(HeimdallError, match="would both write"):
            config.load("x/t")
        (root / "x" / "t.toml").write_text(file_text(raw(errand__assignment="y", errand__name="other", quantities=None)), encoding="utf-8")
        assert config.load("x/t").assignment == "y"


def beside_cards():
    from core.primitives.paths import configs_root
    return [p for p in (configs_root() / "Demo").iterdir() if p.is_file() and p.suffix != ".toml"]


def _pdf_bundles(bundles) -> dict:
    pdf = {"values": ["NNPDF23lo", "NNPDF40_lo", "MSHT20lo_as130", "NNPDF31_qed", "LUXqed_qed", "CT18MC"],
           "tags": ["NNPDF23lo", "NNPDF40_lo", "MSHT20lo_as130", "NNPDF31_qed", "LUXqed_qed", "CT18MC"],
           "bundles": bundles}
    return raw(quantities={"pdf": pdf}, static={"pdf": "#1"})


def test_bundles_are_read_with_their_quantity(scratch):
    errand = parse(_pdf_bundles({"lo": ["NNPDF23lo", "NNPDF40_lo", "MSHT20lo_as130"], "qed": ["*_qed"],
                                 "nnpdf": {"include": ["lo", "qed"], "tags": ["!MSHT20lo_as130"]},
                                 "no_mc": {"include": ["all"], "tags": ["!*MC*"]}}), scratch)
    assert errand.quantities["pdf"].bundles == {"lo": [0, 1, 2], "qed": [3, 4], "nnpdf": [0, 1, 3, 4],
                                                "no_mc": [0, 1, 2, 3, 4]}


@pytest.mark.parametrize(("bundles", "match"), [
    ({"all": ["NNPDF23lo"]}, "bundle 'all' of pdf takes the name of every value"),
    ({"CT18MC": ["NNPDF23lo"]}, "bundle 'CT18MC' of pdf takes the name of a tag"),
    ({"a": {"include": ["b"]}}, "bundle 'a' includes 'b', which is no bundle of pdf"),
    ({"a": {"include": ["b"]}, "b": {"include": ["a"]}}, "include each other: a → b → a"),
    ({"a": ["nnpdf*"]}, "bundle 'a' names pdf = 'nnpdf\\*'"),
    ({"a": []}, "bundle 'a' of pdf holds no value"),
    ({"a": {"include": ["all"], "tags": ["!*"]}}, "bundle 'a' of pdf holds no value"),
])
def test_a_bad_bundle_is_refused_naming_it(bundles, match, scratch):
    fails(_pdf_bundles(bundles), scratch, match)




# ── gravity: where a quantity's lines stand in a card ─────────────────────────────────────────

def _cut(**keys) -> dict:
    return {"values": [1, 2], "tags": ["a", "b"], "key": {"pythia": "Cut:x"}, **keys}


def _gravity_of(errand, name: str, tag: str):
    from core.errand import quantities
    master = quantities.load_master(errand.assignment, errand.master_toml)
    return [m.gravity for m in quantities.mappings(errand, master, name, [tag])]


@pytest.mark.parametrize(("gravity", "is_"), [
    (None, None), (0, 0), (-3, -3), ({"pythia": 2}, 2), ({"herwig": 2}, None), ({"shower": 5, "pythia": 2}, 5)])
def test_a_quantitys_gravity_reaches_each_tool_the_tables_name_over_its_folders(gravity, is_, scratch):
    """One number for every tool, or a table by a tool table's name or its folder's; what it leaves out is the tool's."""
    given = {} if gravity is None else {"gravity": gravity}
    tools = {"shower": {"tool": "pythia", "baseconfig": "ep.cmnd", "output_file": "events.hepmc"}, "rivet": raw()["tools"]["rivet"]}
    errand = parse(raw(tools=tools, quantities__cut=_cut(**given), errand__cfgs__one__tools=[["shower", "rivet"]]), scratch)
    assert _gravity_of(errand, "cut", "shower") == [is_]


@pytest.mark.parametrize(("gravity", "match"), [
    (True, "gravity"), (1.5, "gravity"), ("1", "gravity"), ({"pythia": 1.5}, "gravity of pythia is 1.5, not an integer"),
    ({"pythia": True}, "gravity of pythia is true, not an integer"), ({"pythai": 1}, "gravity names 'pythai', which is no tool")])
def test_a_gravity_that_is_no_integer_or_names_no_tool_is_refused(gravity, match, scratch):
    error = fails(raw(quantities__cut=_cut(gravity=gravity)), scratch, match)
    assert "quantities.cut" in error.where
    if gravity == {"pythai": 1}:
        assert "did you mean 'pythia'" in error.hint


def test_a_compound_quantity_hands_its_gravity_to_every_field(scratch):
    cut = {"fields": {"lo": {"pythia": "Cut:lo"}, "hi": {"pythia": "Cut:hi"}}, "gravity": -1,
           "points": [{"tag": "a", "lo": 1, "hi": 2}]}
    errand = parse(raw(quantities__cut=cut), scratch)
    assert [q.gravity for name, q in errand.quantities.items() if name != "pdf"] == [-1, -1]


@pytest.mark.parametrize("cut", [
    {"values": [1, 2], "target": "pythia/seed"}, {"values": [1, 2], "target": "rivet/photo_eic", "key": "R"}])
def test_a_gravity_on_a_quantity_that_writes_no_card_line_is_refused(cut, scratch):
    with pytest.raises(HeimdallError, match="gravity orders a card's lines, and this quantity writes none") as caught:
        plan(raw(quantities__cut={**cut, "tags": ["a", "b"], "gravity": 1}, errand__cfgs__one__sweeps=["cut"]), scratch)
    assert "quantities.cut" in caught.value.where


@pytest.mark.parametrize("name", ["events", "threads"])
def test_a_gravity_on_what_the_runner_writes_is_refused(name, scratch):
    """Its line is a built-in's, which has the tool's gravity alone: one given would be dropped without a word."""
    q = {"values": [1, 2], "tags": ["a", "b"]}
    changes = {f"quantities__{name}": q, "errand__cfgs__one__sweeps": [name]}
    plan(raw(**changes), scratch)
    with pytest.raises(HeimdallError, match=f"gravity does not move {name}") as caught:
        plan(raw(**{**changes, f"quantities__{name}": {**q, "gravity": 5}}), scratch)
    assert f"quantities.{name}" in caught.value.where


def test_a_gravity_on_the_quantity_that_chooses_the_tool_is_refused():
    with pytest.raises(HeimdallError, match="this quantity writes none") as caught:
        plans("Generators/generators", sets=["quantities.generator.gravity=3"])
    assert "quantities.generator" in caught.value.where


def test_a_compound_quantitys_gravity_needs_one_field_that_writes_a_card_line(scratch):
    """A field that only an exec tool's config takes is no card line; beside one that is, the gravity stands."""
    def cut(second):
        return {"fields": {"x": "cut_x", "y": second}, "gravity": 1, "points": [{"tag": "a", "x": 1, "y": 2}]}
    probe = {"tool": "exec", "executable": "/bin/ls", "consumes": ["cut_x", "cut_y"]}
    cfg = {"errand__cfgs__one__sweeps": ["cut"], "errand__cfgs__one__tools": [["pythia", "rivet"], ["probe"]], "tools__probe": probe}
    plan(raw(quantities__cut=cut({"pythia": "Cut:y"}), **cfg), scratch)
    with pytest.raises(HeimdallError, match="this quantity writes none"):
        plan(raw(quantities__cut=cut("cut_y"), **cfg), scratch)


# ── a card as a point: to = { "<tool>/card" = true } ──────────────────────────────────────────

def _setup(values=("soft.cmnd", ["hard.cmnd", "extra.cmnd"]), **keys) -> dict:
    return {"values": list(values), "tags": ["soft", "hard"][:len(values)], "target": "pythia/card", **keys}


def test_a_quantity_may_give_a_tool_its_cards(scratch):
    from core.errand import quantities
    errand = parse(raw(quantities__setup=_setup(gravity=2)), scratch)
    master = quantities.load_master(errand.assignment, errand.master_toml)
    found, = quantities.mappings(errand, master, "setup", ["pythia", "rivet"])
    assert (found.tag, found.form, found.gravity) == ("pythia", "card", 2)


@pytest.mark.parametrize("value", [3, [], ["a.cmnd", 1], "", [""], True])
def test_a_card_quantitys_value_is_a_name_or_names_and_its_refusal_names_the_row(value, scratch):
    error = fails(raw(quantities__setup=_setup(["soft.cmnd", value])), scratch, "point 2 \\(hard\\) gives pythia no card")
    assert "a card's name, or a list of names" in error.hint


def test_a_card_quantity_has_no_format_and_no_key_beside_it(scratch):
    fails(raw(quantities__setup=_setup(format="{}.cmnd")), scratch, "format writes a value, and a card is read as it is")
    with pytest.raises(HeimdallError, match="gives pythia a card and a key"):
        config.parse({**_file(raw()), "quantities": {"setup": {
            "to": {"pythia/card": True, "pythia": "A:b"}, "points": [{"tag": "a", "value": "a.cmnd"}]}}}, scratch / "t.toml")


def _file(data: dict) -> dict:
    from helpers import as_file
    return as_file(data)


def test_a_string_beside_card_is_still_an_analysis_option(scratch):
    from core.errand import quantities
    cut = {"values": [1, 2], "tags": ["a", "b"], "target": "rivet/card", "key": "R"}
    errand = parse(raw(quantities__cut=cut), scratch)
    found, = quantities.mappings(errand, quantities.load_master(errand.assignment, errand.master_toml), "cut", ["rivet"])
    assert (found.form, found.analysis, found.key) == ("option", "card", "R")
