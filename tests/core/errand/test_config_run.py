"""The run TOML's own checks (doc:validation): one bad file per rule, each with where and hint."""

from __future__ import annotations

import pytest
import tomli_w

from core.errand import config
from core.errand import config_check
from core.errand import config_imports
from core.primitives.errors import HeimdallError

from helpers import parse, plan, raw, file_text


def fails(data, scratch, match):
    with pytest.raises(HeimdallError, match=match) as caught:
        parse(data, scratch)
    assert caught.value.where
    return caught.value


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
    from plots import plotdoc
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
    from reports import report_sources
    recipe = scratch / "report.toml"
    recipe.write_text('[report]\nsection = [{ title = "a", stats = ["standings"] }]\n', encoding="utf-8")
    with pytest.raises(HeimdallError) as caught:
        report_sources.load_recipe(recipe)
    assert "standings" in caught.value.message and "is now" not in caught.value.message


# ── V58: the vocabulary's shapes ──────────────────────────────────────────────────────────────


# ── serial: an integer, or { auto_mode } (auto-serial) ────────────────────────────────────────────


def test_an_errand_name_may_be_left_out_when_each_configuration_names_its_own(scratch):
    """[errand].name is optional: each configuration's own name is its errand folder; one they all share is the
    errand's; with none for one of them it is refused, naming it; an output for the errand as a whole needs one name."""
    from plots import plotdoc
    from core.tools import tools_point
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
    from core.primitives import paths
    from plots import plotdoc
    from core.tools import tools_cards
    from core.tools import tools_folders
    from utilities.knowledge import explain as house_explain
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


def beside_cards():
    from core.primitives.paths import configs_root
    return [p for p in (configs_root() / "Demo").iterdir() if p.is_file() and p.suffix != ".toml"]


def test_ls_names_an_assignment_other_than_its_folder(scratch):
    from helpers import file_text
    from core.offices import configs as house
    from core.primitives import paths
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


def test_check_says_when_the_summarys_engine_lacks_its_tex(scratch, monkeypatch):
    """`heimdall check` (round 43 P4.5): where the summary is a PDF too, its engine's missing TeX said (the summary
    its web page alone), never failed; nothing said when all is here, or when no PDF is made."""
    from documents import typeset
    from core.cli import check as cli_check
    from plots import plot_style
    from core.errand import config
    from test_errand_file import V3, written
    errand = config.load(written(scratch, V3 + '\n[stats.summary.layout]\nengine = "pdflatex"\n', "a.toml"))
    monkeypatch.setattr(plot_style, "stats_formats", lambda errand: ["pdf", "png"])
    monkeypatch.setattr(typeset, "missing", lambda engine: ["latexmk"] if engine == "pdflatex" else [])
    said = cli_check.tex_notes(errand)
    assert len(said) == 1 and "latexmk with pdflatex, which lacks latexmk here: summary.html alone" in said[0]
    monkeypatch.setattr(typeset, "missing", lambda engine: [])
    assert cli_check.tex_notes(errand) == []
    monkeypatch.setattr(typeset, "missing", lambda engine: ["latexmk"])
    monkeypatch.setattr(plot_style, "stats_formats", lambda errand: ["png"])
    assert cli_check.tex_notes(errand) == []
