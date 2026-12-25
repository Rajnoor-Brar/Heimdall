"""Layers (V56): [errand] for every configuration (V99, was [errand.defaults]), extends, [errand.cfgs.<cfg>] (V98), [config].import (V93), "default" in a child, sweeping events, --show-config."""

from __future__ import annotations

from pathlib import Path

import pytest


from core.errand import config
from core.errand import config_check
from core.errand import config_imports
from core.cli import run as session
from core.primitives.errors import HeimdallError

from helpers import parse, plan, raw, file_text


#: What the default preset gives a file that sets neither key (--show-config's "from heimdall:default").
PRESET_GAVE = {"stats.metrics": "heimdall:default", "ranking.metrics": "heimdall:default"}   # round 57: no report sections


def configurations(**tables) -> dict:
    """raw() with [errand.cfgs.one] replaced by these configurations ([errand.configuration] = the first);
    `errand` adds keys to [errand] itself, which every configuration starts from (V99)."""
    data = raw()
    data["errand"].update(tables.pop("errand", {}))
    data["errand"]["cfgs"] = tables
    data["errand"]["configuration"] = next(iter(tables))
    return data



def used(data: dict, *more: str) -> dict:
    """A file written from raw() whose pdf (and `more`) a configuration uses: a quantity nothing uses is
    refused."""
    data.setdefault("static", {}).setdefault("pdf", "MSTW08lo")
    for name in more:
        data["static"].setdefault(name, "#1")
    return data

def test_run_gives_every_configuration_its_keys_and_their_own_win(scratch):
    errand = parse(configurations(errand={"tools": [["pythia", "rivet"]], "event_count": 50},
                                  a={}, b={"event_count": 7}), scratch)
    a, b = errand.configurations["a"], errand.configurations["b"]
    assert a.chain == b.chain == [["pythia", "rivet"]] and (a.events, b.events) == (50, 7)
    assert a.origins["events"] == "[errand]" and b.origins["events"] == "[cfgs.b]"
    assert a.origins["chain"] == "[errand]"


def test_extends_takes_the_parents_keys_but_not_its_folder_or_title(scratch):
    errand = parse(configurations(base={"tools": [["pythia", "rivet"]], "sweeps": ["pdf"], "label": "PDFs", "event_count": 9},
                                  big={"extends": "base", "event_count": 900}), scratch)
    big = errand.configurations["big"]
    assert big.vary == ["pdf"] and big.events == 900 and big.chain == [["pythia", "rivet"]]
    assert big.folder == "big" and big.title == "big"                  # its own label and title
    assert big.origins["points"] == "[cfgs.base]"


def test_extends_chains_and_refuses_a_circle_or_a_missing_parent(scratch):
    chained = parse(configurations(a={"tools": [["pythia", "rivet"]], "threads": 3}, b={"extends": "a"}, c={"extends": "b"}),
                    scratch)
    assert chained.configurations["c"].threads == 3
    with pytest.raises(HeimdallError, match="round in a circle"):
        parse(configurations(a={"extends": "b", "tools": [["pythia"]]}, b={"extends": "a"}), scratch)
    with pytest.raises(HeimdallError, match="not a configuration") as caught:
        parse(configurations(a={"tools": [["pythia", "rivet"]]}, b={"extends": "aa"}), scratch)
    assert "'a'" in caught.value.hint


def test_run_cannot_set_a_configurations_own_keys_and_run_defaults_is_gone(scratch):
    """V99: label, title and extends are each configuration's own; [errand.defaults] is an unknown table, and `defaults`
    may name a configuration."""
    with pytest.raises(HeimdallError, match="unknown key 'label'"):
        parse(configurations(errand={"label": "x"}, a={"tools": [["pythia", "rivet"]]}), scratch)
    data = raw(errand__defaults={"threads": 3})
    with pytest.raises(HeimdallError, match=r"unknown table \[errand.defaults\]"):
        parse(data, scratch)
    assert "defaults" in parse(configurations(defaults={"tools": [["pythia", "rivet"]]}), scratch).configurations


def test_default_in_a_child_is_the_next_layers_value(scratch):
    errand = parse(configurations(errand={"threads": 4}, a={"tools": [["pythia", "rivet"]], "threads": "default"}), scratch)
    assert errand.configurations["a"].threads == 4 and errand.configurations["a"].origins["threads"] == "[errand]"


def test_static_merges_through_the_layers_and_default_at_the_top_unsets(scratch):
    data = configurations(a={"tools": [["pythia", "rivet"]], "static": {"pdf": "NNPDF23lo"}},
                          b={"extends": "a", "static": {"pdf": "default"}})
    errand = parse(data, scratch)
    assert errand.configurations["b"].fixed == {"pdf": "NNPDF23lo"}   # "default" keeps the parent's
    data = raw(static={"pdf": "default"})
    assert parse(data, scratch).pick(None).fixed == {}       # at the top: not set at all


def test_include_gives_tables_and_the_file_wins(scratch):
    common = scratch / "common.toml"
    common.write_text(file_text({
        "quantities": {"energies": {"values": [[275, 18]], "tags": ["18x275"]},
                       "pdf": {"values": ["LHAPDF6:MSTW2008lo68cl"], "tags": ["old"]}},
        "plot": {"ratio": {"show": True}, "axes": {"y": {"gutter": 2.0}}},
        "errand": {"event_count": 33},
    }), encoding="utf-8")
    data = used(raw(config={"import": [str(common)]}, plot={"axes": {"y": {"gutter": 0.3}}}))
    del data["errand"]["event_count"]
    path = scratch / "run.toml"
    path.write_text(file_text(data), encoding="utf-8")
    errand = config.load(str(path))
    assert errand.quantities["energies"].tags == ["18x275"]             # from the include
    assert errand.quantities["pdf"].tags == ["MSTW08lo", "NNPDF23lo"]   # the file's own, whole: nothing of "old"
    assert errand.plot["ratio"]["show"] is True and errand.plot["axes"]["y"]["gutter"] == 0.3   # tables deep, the file's keys win
    assert errand.pick(None).events == 33
    assert errand.included == {"quantities.energies": "common.toml", **PRESET_GAVE}


def test_imports_nest_depth_first_and_say_where_from(scratch):
    """V94: an imported file's own imports come first; the file over it wins; origins name the path."""
    inner = scratch / "inner.toml"
    inner.write_text(file_text({"quantities": {"energies": {"values": [[275, 18]], "tags": ["18x275"]}},
                                    "plot": {"ratio": {"show": True}, "axes": {"y": {"gutter": 2.0}}}}), encoding="utf-8")
    middle = scratch / "middle.toml"
    middle.write_text(file_text({"config": {"import": str(inner)}, "plot": {"axes": {"y": {"gutter": 1.0}}}}), encoding="utf-8")
    path = scratch / "run.toml"
    path.write_text(file_text(used(raw(config={"import": str(middle)}))), encoding="utf-8")
    errand = config.load(str(path))
    assert errand.quantities["energies"].tags == ["18x275"] and errand.plot == {"ratio": {"show": True}, "axes": {"y": {"gutter": 1.0}}}
    assert errand.included == {"quantities.energies": "middle.toml ← inner.toml", **PRESET_GAVE}


def test_a_heimdall_name_imports_one_of_heimdall_s_presets_and_an_unknown_one_is_refused(scratch, monkeypatch):
    """heimdall:<name> is framework/presets/<name>.toml: imported as a file is, under the importer's assignment,
    its tables laid under the file's own; a name with no preset is refused, naming those there."""
    path = scratch / "run.toml"
    path.write_text(file_text(used(raw())), encoding="utf-8")
    alone = config.load(str(path))
    path.write_text(file_text(used(raw(config={"import": ["heimdall:default"]}))), encoding="utf-8")
    assert config.load(str(path)).plot == alone.plot                         # the checkout's preset, empty, reads
    presets = scratch / "presets"
    presets.mkdir()
    (presets / "default.toml").write_text(file_text({"plot": {"ratio": {"show": True}, "axes": {"y": {"gutter": 2.0}}}}), encoding="utf-8")
    monkeypatch.setattr(config_imports, "presets_root", lambda: presets)
    path.write_text(file_text(used(raw(config={"import": ["heimdall:default"]}, plot={"axes": {"y": {"gutter": 0.3}}}))), encoding="utf-8")
    errand = config.load(str(path))
    assert errand.plot == {"ratio": {"show": True}, "axes": {"y": {"gutter": 0.3}}} and errand.assignment == "Demo"
    path.write_text(file_text(used(raw(config={"import": ["heimdall:nothing"]}))), encoding="utf-8")
    with pytest.raises(HeimdallError, match="no preset 'heimdall:nothing'") as refused:
        config.load(str(path))
    assert "heimdall:default" in refused.value.hint



def test_heimdall_root_gives_back_paints_look_before_round_08(scratch):
    """Round 08 P1.5: heimdall:root, named after heimdall:default, lays the old Paint look's keys under the
    file's own: every curve solid, bars at the centres, the legend top-right, serif; a key the file sets wins. Every
    key it holds is base.toml's, so the style merges as Paint merges it."""
    from plots import plot_style
    path = scratch / "run.toml"
    path.write_text(file_text(used(raw(config={"presets": ["heimdall:default", "heimdall:root"]},
                                           plot={"legend": {"position": "best"}}))), encoding="utf-8")
    style = plot_style.look_of(config.load(str(path)).plot)
    assert style["curves"]["lines"] == ["solid"] and style["curves"]["x_bars"] is False
    assert style["output"]["font"] == "serif" and style["legend"]["position"] == "best"
    merged = plot_style.style_of(style)
    assert merged["output"]["margins"]["left"] == 0.16 and merged["output"]["margins"]["right"] == plot_style.base_style()["output"]["margins"]["right"]

def _presets(scratch, monkeypatch, **files) -> Path:
    """A scratch presets folder in place of framework/presets/: each name a preset of those tables."""
    presets = scratch / "presets"
    presets.mkdir(exist_ok=True)
    for name, tables in files.items():
        (presets / f"{name}.toml").write_text(file_text(tables), encoding="utf-8")
    monkeypatch.setattr(config_imports, "presets_root", lambda: presets)
    return presets


def test_a_file_that_names_no_presets_is_read_with_the_default_one_and_its_own_keys_win(scratch, monkeypatch):
    """[config].presets left out: heimdall:default, under the file and its imports, key by key; false: none;
    a list: those, in order; drop takes out what one gave; --show-config names it."""
    _presets(scratch, monkeypatch, default={"stats": {"metrics": ["chi2_sigma"], "min_entries": 3}, "ranking": {"metrics": ["chi2_sigma"]}},
             other={"stats": {"min_entries": 7}})
    path = scratch / "run.toml"
    path.write_text(file_text(used(raw(stats={"min_entries": 5}))), encoding="utf-8")
    errand = config.load(str(path))
    assert errand.raw["stats"] == {"metrics": ["chi2_sigma"], "min_entries": 5} and errand.raw["ranking"] == {"metrics": ["chi2_sigma"]}
    assert errand.included == {"stats.metrics": "heimdall:default", "ranking.metrics": "heimdall:default"}
    assert "  stats.metrics   from heimdall:default" in session.show_config(errand, list(errand.configurations))
    path.write_text(file_text(used(raw(config={"presets": False}))), encoding="utf-8")
    assert "stats" not in config.load(str(path)).raw and not config.load(str(path)).included
    path.write_text(file_text(used(raw(config={"presets": ["heimdall:default", "heimdall:other"]}))), encoding="utf-8")
    assert config.load(str(path)).raw["stats"] == {"metrics": ["chi2_sigma"], "min_entries": 7}
    path.write_text(file_text(used(raw(config={"drop": ["stats.metrics"]}))), encoding="utf-8")
    errand = config.load(str(path))
    assert errand.raw["stats"] == {"min_entries": 3} and "stats.metrics" not in errand.included


def test_a_preset_holds_four_tables_alone_and_an_imported_file_s_presets_are_not_read(scratch, monkeypatch):
    _presets(scratch, monkeypatch, default={"stats": {"min_entries": 3}}, bad={"errand": {"event_count": 5}}, other={"stats": {"min_entries": 9}})
    path = scratch / "run.toml"
    path.write_text(file_text(used(raw(config={"presets": ["heimdall:bad"]}))), encoding="utf-8")
    with pytest.raises(HeimdallError, match=r"a preset holds \[stats\], \[ranking\], \[report\], \[plot\] alone, not \[errand\]"):
        config.load(str(path))
    inner = scratch / "inner.toml"
    inner.write_text(file_text({"config": {"presets": ["heimdall:other"]}, "plot": {"ratio": {"show": True}}}), encoding="utf-8")
    path.write_text(file_text(used(raw(config={"import": [str(inner)]}))), encoding="utf-8")
    errand = config.load(str(path))
    assert errand.raw["stats"] == {"min_entries": 3} and "presets" not in errand.raw["file"]


def test_a_report_template_may_be_a_heimdall_preset(scratch, monkeypatch):
    """template = "heimdall:<name>": the preset's [report], laid under the recipe's own."""
    presets = scratch / "presets"
    presets.mkdir()
    (presets / "default.toml").write_text(file_text({"plot": {"ratio": {"show": True}},
                                                        "report": {"title": "Theirs", "section": [{"title": "A", "pages": ["*"]}]}}),
                                          encoding="utf-8")
    monkeypatch.setattr(config_imports, "presets_root", lambda: presets)
    table, read = config_check.report_of({"template": "heimdall:default", "section": [{"title": "B", "pages": ["*"]}]},
                                   scratch / "r.toml", "Demo", "r.toml: [report]")
    assert table["title"] == "Theirs" and [s["title"] for s in table["section"]] == ["A", "B"]
    assert read == [(presets / "default.toml").resolve()]
    with pytest.raises(HeimdallError, match="no preset 'heimdall:other'"):
        config_check.report_of({"template": "heimdall:other"}, scratch / "r.toml", "Demo", "r.toml: [report]")


def test_an_import_circle_is_refused(scratch):
    a, b = scratch / "a.toml", scratch / "b.toml"
    a.write_text(file_text(raw(errand__name="a", config={"import": str(b)})), encoding="utf-8")
    b.write_text(file_text({"config": {"import": str(a)}}), encoding="utf-8")
    with pytest.raises(HeimdallError, match="imports go round in a circle: a.toml → b.toml → a.toml"):
        config.load(str(a))


def test_a_file_that_imports_has_its_own_location(scratch):
    """V94, V100: [errand].name and project are never imported; a run may share an imported run's name (its
    results beside the other's), but no folder: a configuration's NN_label is its own."""
    other = scratch / "other.toml"
    other.write_text(file_text(raw(errand__serial=2)), encoding="utf-8")
    path = scratch / "run.toml"
    path.write_text(file_text({"config": {"import": str(other)}, "errand": {"assignment": "Demo"}}), encoding="utf-8")
    with pytest.raises(HeimdallError, match=r"cfgs\.one has no errand folder: set \[errand\] name"):
        config.load(str(path))                                                  # the import's name is not its own
    beside = {"config": {"import": str(other)}, "errand": {"assignment": "Demo", "name": "t", "serial": 3}}
    path.write_text(file_text(beside), encoding="utf-8")
    assert set(config.load(str(path)).configurations) == {"one"}                 # t/03_one beside t/02_one
    beside["errand"]["serial"] = 2
    path.write_text(file_text(beside), encoding="utf-8")
    with pytest.raises(HeimdallError, match=r"\[cfgs.one\] and other.toml's \[cfgs.one\] would both write Demo/t/02_one"):
        config.load(str(path))


def test_another_projects_file_brings_its_cards_and_plans_the_same(scratch, monkeypatch):
    """V94: `<Project>/<name>`; its bare card paths stay its project's, so its points keep their identities."""
    import shutil
    from core.errand import quantities
    from core.errand import sweep
    from core.tools import tools
    from core.tools import identity as identitymod
    from core.primitives.paths import configs_root
    fixtures = configs_root()
    root = scratch / "configs"
    (root / "Other").mkdir(parents=True)
    (root / "Demo").mkdir()
    shutil.copy(fixtures / "Demo" / "ep.cmnd", root / "Other" / "ep.cmnd")
    monkeypatch.setenv("HEIMDALL_CONFIGS", str(root))
    (root / "Other" / "other.toml").write_text(file_text(used(raw(errand__name="other", errand__assignment="Other"))), encoding="utf-8")
    (root / "Demo" / "mine.toml").write_text(file_text(
        {"config": {"import": "Other/other"}, "errand": {"name": "mine", "assignment": "Demo"}}), encoding="utf-8")

    def identity(name):
        errand = config.load(name)
        conf = errand.pick(None)
        plan = tools.plan_point(errand, conf, sweep.points(errand, conf)[0], quantities.load_master(errand.assignment, errand.master_toml))
        return errand, identitymod.identity(plan)

    theirs, mine = identity("Other/other"), identity("Demo/mine")
    assert mine[0].tools["pythia"].card == [str(root / "Other" / "ep.cmnd")]
    assert mine[0].included["tools.pythia"] == "other.toml" and mine[0].assignment == "Demo"
    assert mine[1] == theirs[1]



def test_bare_names_are_beside_the_file_naming_them(scratch, monkeypatch):
    """A card, an import or a master named bare is beside the file that names it, not rederived from <A>: an
    errand file in configs/Demo/sub/ finds its card and its import there, and an imported file of another
    folder keeps its own cards; the points plan as the fixture's do, so no identity moves."""
    import shutil
    from core.errand import quantities
    from core.errand import sweep
    from core.tools import tools
    from core.tools import identity as identitymod
    from core.primitives.paths import configs_root
    fixtures = configs_root()
    root = scratch / "configs"
    sub = root / "Demo" / "sub"
    sub.mkdir(parents=True)
    shutil.copy(fixtures / "Demo" / "ep.cmnd", sub / "ep.cmnd")
    monkeypatch.setenv("HEIMDALL_CONFIGS", str(root))
    (sub / "common.toml").write_text(file_text({"plot": {"axes": {"y": {"gutter": 1.5}}}}), encoding="utf-8")
    (sub / "mine.toml").write_text(file_text(used(raw(errand__name="mine", errand__assignment="Demo",
                                                          config={"import": "common"}))), encoding="utf-8")
    errand = config.load("Demo/sub/mine")
    assert errand.folder == sub and errand.plot["axes"]["y"]["gutter"] == 1.5
    from core.primitives.paths import resolve
    assert resolve(errand.tools["pythia"].card[0], "card", assignment="Demo", folder=errand.folder) == sub / "ep.cmnd"
    (root / "Demo" / "top.toml").write_text(file_text(
        {"config": {"import": "Demo/sub/mine"}, "errand": {"name": "top", "assignment": "Demo"}}), encoding="utf-8")
    top = config.load("Demo/top")
    assert top.tools["pythia"].card == [str(sub / "ep.cmnd")]          # the imported file's own card

    def identity(errand):
        conf = errand.pick(None)
        return identitymod.identity(tools.plan_point(errand, conf, sweep.points(errand, conf)[0],
                                                quantities.load_master(errand.assignment, errand.master_toml, errand.folder)))
    monkeypatch.setenv("HEIMDALL_CONFIGS", str(fixtures))
    fixture = config.load(str(sub / "mine.toml"))
    assert identity(errand) == identity(top) == identity(fixture)

def _other(scratch) -> Path:
    """A run with two configurations, a figure and an extra quantity, to import parts of."""
    data = raw(errand__name="other", errand__cfgs__two={"tools": [["pythia", "rivet"]], "event_count": 99},
               quantities__energies={"values": [[275, 18]], "tags": ["18x275"]},
               plot={"ratio": {"show": True}, "figures": {"tails": {"objects": ["d04-*"]}, "keep": {"objects": ["d05-*"]}}})
    path = scratch / "other.toml"
    path.write_text(file_text(data), encoding="utf-8")
    return path


def test_an_import_may_take_only_some_of_a_file(scratch):
    """V95: `only` keeps those sections or dotted keys; one the file has not is refused, with the nearest."""
    other = _other(scratch)
    path = scratch / "run.toml"
    mine = {"errand": {"name": "mine", "assignment": "Demo", "configuration": "two"}}
    path.write_text(file_text({**mine, "config": {"import": [{"from": str(other), "only": ["cfgs.two", "quantities", "tools"]}]}}),
                    encoding="utf-8")
    errand = config.load(str(path))
    assert set(errand.configurations) == {"two"} and errand.pick(None).events == 99
    assert not errand.plot and set(errand.quantities) == {"pdf", "energies"}
    path.write_text(file_text({**mine, "config": {"import": [{"from": str(other), "only": ["cfgs.tow"]}]}}), encoding="utf-8")
    with pytest.raises(HeimdallError, match="only names 'cfgs.tow', which other.toml has not") as error:
        config.load(str(path))
    assert "two" in error.value.hint


def test_drop_takes_out_what_an_import_gave(scratch):
    """V95: before this file's tables; a drop that names nothing is refused, and so is one with no import and no preset."""
    other = _other(scratch)
    path = scratch / "run.toml"
    mine = {"errand": {"name": "mine", "assignment": "Demo"}}
    path.write_text(file_text({**mine, "config": {"import": str(other), "drop": ["cfgs.two", "plot.figures.tails", "quantities.energies"]}}),
                    encoding="utf-8")
    errand = config.load(str(path))
    assert set(errand.configurations) == {"one"} and set(errand.plot["figures"]) == {"keep"} and "energies" not in errand.quantities
    assert "quantities.energies" not in errand.included and errand.included["cfgs.one"] == "other.toml"
    path.write_text(file_text({**mine, "config": {"import": str(other), "drop": ["plot.figures.tials"]}}), encoding="utf-8")
    with pytest.raises(HeimdallError, match="drop names 'plot.figures.tials', which no import gave") as error:
        config.load(str(path))
    assert "tails" in error.value.hint
    path.write_text(file_text(raw(config={"drop": ["cfgs.one"]})), encoding="utf-8")
    with pytest.raises(HeimdallError, match="drop names 'cfgs.one', which no import gave"):   # the preset gave none
        config.load(str(path))
    path.write_text(file_text(raw(config={"presets": False, "drop": ["cfgs.one"]})), encoding="utf-8")
    with pytest.raises(HeimdallError, match="this file imports nothing"):
        config.load(str(path))


def _written(scratch, data, name="run.toml") -> str:
    path = scratch / name
    path.write_text(file_text(data), encoding="utf-8")
    return str(path)


def test_vars_are_said_once_and_keep_their_type(scratch):
    """V96: a whole-value var keeps its type, an inline one is text; --set reaches them; the file plans as
    if written out (the run it parses to is the same)."""
    data = raw(config={"vars": {"events": 500, "ana": "photo_eic", "cuts": [4.0, 5.0]}},
               errand__event_count="{var:events}", tools__rivet__analyses=["{var:ana}"],
               quantities__cut={"points": [{"tag": "cuts", "value": "{var:cuts}"}], "target": "rivet/photo_eic", "key": "ETMIN"},
               plot={"titles": {"top_center": "{var:ana}: {var:events} events"}})
    errand = config.load(_written(scratch, used(data, "cut")))
    assert errand.pick(None).events == 500 and errand.tools["rivet"].extra["analyses"] == ["photo_eic"]
    assert errand.quantities["cut"].values == [[4.0, 5.0]] and errand.plot["titles"]["top_center"] == "photo_eic: 500 events"
    written = raw(errand__event_count=500, quantities__cut={"values": [[4.0, 5.0]], "tags": ["cuts"], "target": "rivet/photo_eic", "key": "ETMIN"},
                  plot={"titles": {"top_center": "photo_eic: 500 events"}})
    plain = config.load(_written(scratch, used(written, "cut"), "plain.toml"))
    assert (plain.quantities["cut"].values, plain.plot) == (errand.quantities["cut"].values, errand.plot)
    assert config.load(_written(scratch, data), sets=["file.vars.events=7"]).pick(None).events == 7


def test_a_configuration_may_have_its_own_vars_and_data(scratch):
    """V179: [cfgs.<name>] vars, over [file.vars], and data, in place of [plot.data]: the file read for that
    configuration (config.for_configuration, or load(…, configuration=)) runs its own analysis and draws its own
    data; read for another, it is refused where it would plan or write a plot document."""
    from core.tools import tools
    data = raw(config={"vars": {"ana": "photo_eic"}}, tools__rivet__analyses=["{var:ana}"],
               tools__rivet__output_file="{var:ana}.yoda",
               plot={"data": {"file": "./photo.yoda", "legend": "photo", "map": {"d01-x01-y01": "/REF/A/d01-x01-y01"}}},
               errand__cfgs__dis={"tools": [["pythia", "rivet"]], "vars": {"ana": "dis_eic"},
                               "data": {"file": "./dis.yoda", "legend": "dis", "map": {"d01-x01-y01": "/REF/B/d01-x01-y01"}}},
               errand__cfgs__more={"extends": "dis", "event_count": 20})
    path = _written(scratch, used(data))
    errand = config.load(path)                                                 # read for one, the default
    assert errand.tools["rivet"].extra["analyses"] == ["photo_eic"] and errand.plot["data"]["legend"] == "photo"
    assert config.for_configuration(errand, "one") == (errand, errand.pick("one"))
    dis, conf = config.for_configuration(errand, "dis")
    assert dis is not errand and conf.key == "dis" and dis.tools["rivet"].output == ["dis_eic.yoda"]
    assert dis.plot["data"]["legend"] == "dis" and dis.plot["data"]["map"]["d01-x01-y01"] == "/REF/B/d01-x01-y01"
    more = config.load(path, configuration="more")                             # through what it extends
    assert more.tools["rivet"].extra["analyses"] == ["dis_eic"] and more.applied == more.pick("more").own
    point = __import__("core.errand.sweep", fromlist=["points"]).points(errand, errand.pick("dis"))[0]
    with pytest.raises(HeimdallError, match="sets its own vars and data, and this file was read for another"):
        tools.plan_point(errand, errand.pick("dis"), point, {})


def test_a_var_is_checked(scratch):
    with pytest.raises(HeimdallError, match=r"\{var:evnts\} is not in \[file.vars\]") as error:
        config.load(_written(scratch, raw(config={"vars": {"events": 5}}, errand__event_count="{var:evnts}")))
    assert "events" in error.value.hint
    with pytest.raises(HeimdallError, match="is a list: it can only be a whole value"):
        config.load(_written(scratch, raw(config={"vars": {"l": [1, 2]}}, plot={"titles": {"top_center": "a {var:l}"}})))


def test_an_imported_file_takes_the_importers_vars(scratch):
    """V96: a shared file written with parameters; the file that imports it gives them."""
    shared = _written(scratch, {"tools": {"rivet": {"tool": "rivet", "input": "events.hepmc", "analyses": ["{var:ana}"],
                                                    "output_file": "{var:ana}.yoda"}}}, "shared.toml")
    data = used(raw(config={"import": shared, "vars": {"ana": "photo_eic"}}))
    del data["tools"]["rivet"]
    errand = config.load(_written(scratch, data))
    assert errand.tools["rivet"].extra["analyses"] == ["photo_eic"] and errand.tools["rivet"].output == ["photo_eic.yoda"]


def test_meta_versions_warn_and_never_refuse(scratch, monkeypatch):
    """V97: the stack a file was run with; a different version is a warning, a misspelt package an error."""
    from core.tools import tools_packages
    monkeypatch.setattr(tools_packages, "_stack_version", {"pythia8": "8.317", "rivet": "rivet v4.1.3", "onnx": ""}.get)
    errand = parse(raw(config={"meta": {"author": "me", "versions": {"pythia8": "8.317", "rivet": "4.1", "onnx": "1.20"}}}), scratch)
    assert tools_packages.meta_notes(errand) == ["t.toml was run with onnx 1.20; the stack gives no version of it to compare"]
    errand = parse(raw(config={"meta": {"versions": {"pythia8": "8.312", "rivet": "4.1.3"}}}), scratch)
    assert tools_packages.meta_notes(errand) == ["t.toml was run with pythia8 8.312; the stack has 8.317 (it runs anyway, at your own risk)"]
    with pytest.raises(HeimdallError, match="'pythia' is not a package of env/stack.toml") as error:
        parse(raw(config={"meta": {"versions": {"pythia": "8.317"}}}), scratch)
    assert "pythia8" in error.value.hint
    with pytest.raises(HeimdallError, match="version is a string"):
        parse(raw(config={"meta": {"versions": {"pythia8": 8.317}}}), scratch)


def test_an_imported_files_vars_come_with_the_part_taken(scratch):
    """V101: `only` keeps the file's [config.vars], under the importer's, so its tables' {var:…} resolve."""
    shared = _written(scratch, {"config": {"vars": {"ana": "photo_eic", "out": "photo"}},
                                "tools": {"rivet": {"tool": "rivet", "input": "events.hepmc", "analyses": ["{var:ana}"],
                                                    "output_file": "{var:out}.yoda"}}}, "shared.toml")
    data = used(raw(config={"import": [{"from": shared, "only": ["tools.rivet"]}], "vars": {"out": "mine"}}))
    del data["tools"]["rivet"]
    errand = config.load(_written(scratch, data))
    assert errand.tools["rivet"].extra["analyses"] == ["photo_eic"] and errand.tools["rivet"].output == ["mine.yoda"]


def test_events_swept_as_a_quantity_set_each_points_count(scratch):
    data = raw(errand__cfgs__one__sweeps=["events"], quantities__events={"values": [100, 2500], "tags": ["e100", "e2500"]})
    _, _, small = plan(data, scratch, point=0)
    _, _, large = plan(data, scratch, point=1)
    assert (small.events, large.events) == (100, 2500)
    assert "Main:numberOfEvents = 2500" in large.writes[large.rendered["pythia"].card_combined]
    assert small.identity != large.identity if small.identity else True


def test_show_config_says_where_each_value_came_from(scratch):
    errand = parse(configurations(errand={"tools": [["pythia", "rivet"]]}, a={"event_count": 5}), scratch)
    lines = session.show_config(errand, ["a"])
    assert any(l.split()[0] == "chain" and l.endswith("[errand]") for l in lines[1:])
    assert any(l.split()[0] == "events" and l.endswith("[cfgs.a]") for l in lines[1:])
    assert not any(l.split()[0] == "parallelism" for l in lines[1:])
    assert any(l.split()[0] == "folder" and l.endswith("default") for l in lines[1:])


def test_show_config_names_only_the_files_own_keys(scratch):
    """--show-config on the fixture's Demo/jets: every key and every place is the errand file's, never v2's."""
    errand = config.load("Demo/jets")
    text = "\n".join(session.show_config(errand, list(errand.configurations)))
    shown = {line.split()[0] for line in text.splitlines()[1:] if line.startswith("  ") and " = " in line}
    assert {"events", "chain", "points", "folder", "seed"} & shown and not {"event_count", "tools", "sweeps", "label", "seed_type"} & shown
    assert "errand.cfgs" not in text and "[static]" not in text


def test_an_imported_quantitys_cards_stay_beside_the_file_that_names_them(scratch, monkeypatch):
    """A card given by a quantity (`to = { "pythia/card" = true }`), bare: found where the imported file is, so the
    importer's points are the same points. A name that says where it is (./, /, path:) is left."""
    from helpers import plans_of
    root = scratch / "configs"
    for name in ("Other", "Demo"):
        (root / name).mkdir(parents=True)
    monkeypatch.setenv("HEIMDALL_CONFIGS", str(root))
    for card, line in (("base", "Beams:eCM = 200."), ("soft", "SoftQCD:all = on"), ("hard", "HardQCD:all = on"), ("more", "PhaseSpace:pTHatMin = 9.")):
        (root / "Other" / f"{card}.cmnd").write_text(line + "\n", encoding="utf-8")
    setup = {"values": ["soft.cmnd", ["hard.cmnd", "more.cmnd"]], "tags": ["soft", "hard"], "target": "pythia/card"}
    theirs = used(raw(errand__name="other", errand__assignment="Other", errand__cfgs__one__sweeps=["setup"],
                      tools__pythia__baseconfig="base.cmnd", quantities={"setup": setup}))
    (root / "Other" / "other.toml").write_text(file_text(theirs), encoding="utf-8")
    (root / "Demo" / "mine.toml").write_text(file_text(
        {"config": {"import": "Other/other"}, "errand": {"name": "mine", "assignment": "Demo"}}), encoding="utf-8")
    errand, _, _, mine = plans_of("Demo/mine")
    other = str(root / "Other")
    assert errand.quantities["setup"].values == [f"{other}/soft.cmnd", [f"{other}/hard.cmnd", f"{other}/more.cmnd"]]
    assert [p.identity for p in mine] == [p.identity for p in plans_of("Other/other")[3]]


@pytest.mark.parametrize("where", ["quantity", "cfg"])
@pytest.mark.parametrize("spec", ['"soft.cmnd"', '"soft"', '"#1"'])
def test_an_imported_card_quantitys_fixed_point_is_the_one_it_was(where, spec, scratch, monkeypatch):
    """`fixed` may name a card by its value: it follows the value that the import makes absolute."""
    from helpers import plans_of
    root = scratch / "configs"
    for name in ("Other", "Demo"):
        (root / name).mkdir(parents=True)
    monkeypatch.setenv("HEIMDALL_CONFIGS", str(root))
    for card, line in (("base", "Beams:eCM = 200."), ("soft", "SoftQCD:all = on"), ("hard", "HardQCD:all = on")):
        (root / "Other" / f"{card}.cmnd").write_text(line + "\n", encoding="utf-8")
    fixed = {"quantity": (f"fixed = {spec}\n", ""), "cfg": ("", f"fixed = {{ setup = {spec} }}\n")}[where]
    (root / "Other" / "other.toml").write_text('[errand]\nname = "other"\nassignment = "Other"\nconfiguration = "one"\n'
        'events = 10\nthreads = 1\n\n[tools.pythia]\ncard = "base.cmnd"\noutput = "events.hepmc"\n\n[tools.rivet]\n'
        'input = "pythia"\nanalyses = ["photo_eic"]\noutput = "jets.yoda"\n\n[quantities.setup]\n'
        'to = { "pythia/card" = true }\n' + fixed[0] +
        'points = [{ tag = "soft", value = "soft.cmnd" }, { tag = "hard", value = "hard.cmnd" }]\n\n'
        '[cfgs.one]\nchain = [["pythia", "rivet"]]\n' + fixed[1], encoding="utf-8")
    (root / "Demo" / "mine.toml").write_text(file_text(
        {"config": {"import": "Other/other"}, "errand": {"name": "mine", "assignment": "Demo"}}), encoding="utf-8")
    mine, theirs = (plans_of(name)[3][0] for name in ("Demo/mine", "Other/other"))
    assert [c.name for c in mine.rendered["pythia"].card_base] == ["base.cmnd", "soft.cmnd"]
    assert mine.identity == theirs.identity
