"""The run TOML's own checks (doc:validation): one bad file per rule, each with where and hint."""

from __future__ import annotations

import pytest
import tomli_w

from runner import config, config_check, config_imports
from runner.errors import HeimdallError

from helpers import parse, plan, raw, file_text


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


@pytest.mark.parametrize("old,tables", OLD_KEYS, ids=[o for o, _ in OLD_KEYS])
def test_an_old_key_is_an_unknown_key(old, tables, scratch):
    """No rename layer: an old name in an errand file or a plot document is refused as any key the schema does not know,
    naming its place; nothing says what it is now."""
    from runner import plotdoc
    path = scratch / "old.toml"
    path.write_text(file_text(raw(**tables)), encoding="utf-8")
    with pytest.raises(HeimdallError) as caught:
        config.load(str(path))
    said = f"{caught.value.message} {caught.value.hint or ''}"
    assert ("unknown" in said or "must be one of" in said) and old in said and "is now" not in said and "renamed" not in said
    assert caught.value.where.startswith(str(path))
    if old == "score":
        return                                                   # a plot document has no [score] to read
    document = scratch / "plot.toml"
    document.write_text(tomli_w.dumps(tables), encoding="utf-8")
    with pytest.raises(HeimdallError) as caught:
        plotdoc.load(document)
    assert "is now" not in caught.value.message and caught.value.where.startswith(str(document))


def test_a_section_standings_is_an_unknown_section(scratch):
    from runner import report, report_sources
    recipe = scratch / "report.toml"
    recipe.write_text('[report]\nsection = [{ title = "a", stats = ["standings"] }]\n', encoding="utf-8")
    with pytest.raises(HeimdallError) as caught:
        report_sources.load_recipe(recipe)
    assert "standings" in caught.value.message and "is now" not in caught.value.message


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
    from runner.config_chain import apply_sets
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
    from test_errand_file import V3, written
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
    from runner import config
    from test_errand_file import V3, written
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


def test_an_errand_name_may_be_left_out_when_each_configuration_names_its_own(scratch):
    """[errand].name is optional: each configuration's own name is its errand folder; one they all share is the
    errand's; with none for one of them it is refused, naming it; an output for the errand as a whole needs one name."""
    from runner import plotdoc, tools, tools_point
    two = {"one": {"tools": [["pythia", "rivet"]], "name": "scan_a"}, "two": {"tools": [["pythia", "rivet"]], "name": "scan_b"}}
    errand = parse(raw(errand__name=None, errand__cfgs=two), scratch)
    assert errand.name is None
    assert [str(tools_point.run_dir(errand, c)) for c in errand.configurations.values()] == ["Demo/scan_a/one", "Demo/scan_b/two"]
    assert [config_imports.run_name(errand, c) for c in errand.configurations.values()] == ["scan_a", "scan_b"]
    with pytest.raises(HeimdallError, match=r"the configurations go to 2 errand folders \(scan_a, scan_b\): name the errand "
                                            r"with \[errand\] name for plot <A>/<E>/across"):
        plotdoc.write_across(parse(raw(errand__name=None, errand__cfgs=two,
                                       plot={"across": {"by_mark": {"curves": {"@mark": "all"}}}}), scratch))
    shared = {k: {**v, "name": "scan"} for k, v in two.items()}
    assert parse(raw(errand__name=None, errand__cfgs=shared), scratch).name == "scan"
    assert parse(raw(errand__cfgs=two), scratch).name == "t"                       # named: as before
    unnamed = {**two, "two": {"tools": [["pythia", "rivet"]]}, "three": {"tools": [["pythia", "rivet"]]}}
    fails(raw(errand__name=None, errand__cfgs=unnamed), scratch,
          r"cfgs\.two, cfgs\.three have no errand folder: set \[errand\] name, or cfgs\.two\.name "
          r"or cfgs\.three\.name\n")
    fails(raw(errand__name=None), scratch, r"cfgs\.one has no errand folder: set \[errand\] name, or cfgs\.one\.name\n")


def _retired(case, scratch):
    from runner import paths, plotdoc, tools_cards, tools_folders
    from runner import house_explain
    if case == "plot.overlay":
        config_check.check_plot({"overlay": {"d01-*": {"objects": ["d01-*"]}}}, "[plot]")
    elif case in ("backend yoda", "backend root", "backend mpl"):
        config_check.check_plot({"backend": case.split()[1]}, "[plot]")
    elif case == "source project":
        plotdoc.check_source({"project": "Demo"}, scratch / "plot.toml")
    elif case == "{repo}":
        tools_cards.expand("{repo}/modules/x.py", paths.placeholders(), "t")
    elif case == "formerly":
        (scratch / "tool.toml").write_text('[tool]\nformerly = ["custom"]\n', encoding="utf-8")
        tools_folders._spec(scratch / "tool.toml")
    elif case == "export key":
        plan(raw(errand__cfgs__one__tools=[["pythia", "rivet"], "probe"],
                 tools__probe={"tool": "exec", "executable": "true", "pythia_cmnd": True}), scratch)
    elif case == "[master]":
        parse({**raw(), "master": {"master_toml": "m.toml"}}, scratch)
    elif case == "explain score":
        house_explain.explain("score")


@pytest.mark.parametrize("case, message", [
    ("plot.overlay", r"unknown table \[plot.overlay\]"),
    ("backend yoda", "unknown key 'backend'"),
    ("backend root", "unknown key 'backend'"),             # round 24: matplotlib draws every page
    ("backend mpl", "unknown key 'backend'"),
    ("source project", "unknown key 'project'"),
    ("{repo}", r"unknown placeholder \{repo\}"),
    ("formerly", r"unknown key \[tool\].formerly"),
    ("export key", "unknown key 'pythia_cmnd' for a exec tool"),
    ("[master]", r"unknown table \[master\]"),
    ("explain score", "score"),
])
def test_a_retired_form_is_an_ordinary_error(scratch, case, message):
    """A form that was retired meets the error its kind gives: its message names nothing that replaced it, and its hint
    is the kind's own (a closeness guess or the known names), never a command that rewrites it."""
    with pytest.raises(HeimdallError, match=message) as caught:
        _retired(case, scratch)
    said = caught.value.render().splitlines()[0]
    assert "migrate" not in caught.value.render()
    for word in ("retired", "is now", " now:", "migrate", "renamed", "assignment", "{work}", "figures", "exec now", "ranking", "context file"):
        assert word not in said, (case, word, said)


def test_legend_metric_takes_the_registrys_metrics(tmp_path):
    """[plot.legend] metric's choices are filled from the statistics registry when the schema loads."""
    from runner import schema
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
    from runner import paths, tools_point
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
    from runner import paths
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
    from runner.paths import configs_root
    return [p for p in (configs_root() / "Demo").iterdir() if p.is_file() and p.suffix != ".toml"]


def test_ls_names_an_assignment_other_than_its_folder(scratch):
    from helpers import file_text
    from runner import house, paths
    root = scratch / "configs"
    (root / "x").mkdir(parents=True)
    (root / "x" / "t.toml").write_text(file_text(raw(errand__assignment="y", quantities=None)), encoding="utf-8")
    for card in beside_cards():
        (root / "x" / card.name).write_bytes(card.read_bytes())
    with paths.configs_at(root):
        rows = house.ls_rows("x")
        assert {r["assignment"] for r in rows} == {"y"}
        assert house.ls("x")[0].startswith("x/t   run ") and "   assignment y" in house.ls("x")[0]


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


def test_check_says_when_the_summarys_engine_lacks_its_tex(scratch, monkeypatch):
    """`heimdall utils check` (round 43 P4.5): where the summary is a PDF too, its engine's missing TeX said (the summary
    its web page alone), never failed; nothing said when all is here, or when no PDF is made."""
    from documents import typeset
    from runner import cli_plot, config
    from test_errand_file import V3, written
    errand = config.load(written(scratch, V3 + '\n[stats.summary.layout]\nengine = "pdflatex"\n', "a.toml"))
    monkeypatch.setattr(cli_plot, "_formats", lambda errand: ["pdf", "png"])
    monkeypatch.setattr(typeset, "missing", lambda engine: ["latexmk"] if engine == "pdflatex" else [])
    said = cli_plot.tex_notes(errand)
    assert len(said) == 1 and "latexmk with pdflatex, which lacks latexmk here: summary.html alone" in said[0]
    monkeypatch.setattr(typeset, "missing", lambda engine: [])
    assert cli_plot.tex_notes(errand) == []
    monkeypatch.setattr(typeset, "missing", lambda engine: ["latexmk"])
    monkeypatch.setattr(cli_plot, "_formats", lambda errand: ["png"])
    assert cli_plot.tex_notes(errand) == []
