"""A document's tree from its preset and a recipe (round 43 P1.3, R43 § Layout from TOML, § Building a document): the
summary preset's tree; a recipe drops, adds, includes and orders; `when` checked and kept; every key the schema's, a
typo refused naming it; --plan's lines."""

from __future__ import annotations

import dataclasses

import pytest

from documents import build, model
from core.primitives.errors import HeimdallError
from stats import metrics


def ids(document) -> list[str]:
    return [s.id for _, s in document.sections()]


def test_the_summary_preset_is_results_first_and_the_method_last():
    doc = build.build("summary")
    assert [p.id for p in doc.parts] == ["overview", "marginals", "wrong", "tradeoffs", "categories", "method", "details"]
    assert doc.parts[-1].appendix and not any(p.appendix for p in doc.parts[:-1])
    assert [b.KIND for b in doc.front] == ["title", "contents"]
    assert ids(doc)[:3] == ["overview", "marginals", "best-by-value"]
    assert doc.layout["engine"] == "lualatex" and doc.layout["density"] == "normal" and doc.layout["paper"] == "a4"
    overview = doc.parts[0].sections[0]
    assert [b.KIND for b in overview.blocks][:4] == ["tiles", "prose", "view", "table"]
    assert overview.blocks[0].id == "overview.1" and overview.ask == "overview.ask"


def test_each_category_has_its_section_titled_as_the_registry_names_it():
    doc = build.build("summary")
    categories = {s.id: s for s in doc.parts[4].sections}
    assert list(categories) == [f"category-{c}" for c in metrics.CATEGORIES]
    for c, title in metrics.CATEGORIES.items():
        assert categories[f"category-{c}"].title == title and categories[f"category-{c}"].when == f"category_{c}"


def test_a_recipe_drops_adds_orders_and_sets_the_layout():
    doc = build.build("summary", {"drop": ["pages", "tradeoffs"], "add": [{"section": "pages", "part": "overview"}],
                                  "order": ["method"], "layout": {"engine": "pdflatex", "paper": "letter"},
                                  "density": "compact"})
    assert "tradeoffs" not in ids(doc) and ids(doc)[:2] == ["method", "overview"]
    assert [s.id for s in doc.parts[1].sections] == ["overview", "pages"]
    assert (doc.layout["engine"], doc.layout["paper"], doc.layout["density"]) == ("pdflatex", "letter", "compact")
    assert [p.id for p in doc.parts if not p.sections] == ["tradeoffs"]       # emptied, kept until a set fills it


def test_an_include_brings_another_documents_section_after_the_one_named():
    doc = build.build("summary", {"drop": ["pages"],
                                  "include": [{"section": "summary.pages", "part": "overview", "after": "overview"}]})
    assert [s.id for s in doc.parts[0].sections] == ["overview", "pages"]


@pytest.mark.parametrize("recipe, said", [
    ({"dorp": ["pages"]}, "did you mean 'drop'"),
    ({"layout": {"engin": "pdflatex"}}, "did you mean 'engine'"),
    ({"layout": {"engine": "xelatex"}}, "takes no 'xelatex'"),
    ({"drop": ["page"]}, "did you mean 'pages'"),
    ({"include": [{"section": "gallery.overview", "part": "overview"}]}, "no document 'gallery'"),
    ({"include": [{"section": "summary.overview", "part": "overview"}]}, "in the summary already"),
    ({"add": [{"section": "pages", "part": "overvew"}]}, "did you mean 'overview'"),
    ({"order": ["methods"]}, "did you mean 'method'"),
    ({"density": "tight"}, "takes no 'tight'"),
    ({"web": {"svg_max": 10}}, "did you mean 'svg_max_kb'"),
])
def test_a_typo_is_refused_naming_the_key(recipe, said):
    with pytest.raises(HeimdallError) as caught:
        build.build("summary", recipe)
    assert said in str(caught.value) + (caught.value.hint or "")


@pytest.mark.parametrize("condition, ok", [("baseline", True), ("not baseline", True), ("varied >= 2", True),
                                           ("category_trend", True), ("varied", False), ("baseline > 1", False),
                                           ("not varied >= 2", False), ("varid >= 2", False), ("a b c", False)])
def test_a_condition_is_checked_before_anything_is_read(condition, ok):
    if ok:
        build.check_when(condition, "here")
    else:
        with pytest.raises(HeimdallError):
            build.check_when(condition, "here")


def test_keep_leaves_out_what_the_facts_rule_out():
    doc = build.keep(build.build("summary"), {"varied": 0, "baseline": False, "category_trend": True})
    assert "marginals" not in ids(doc) and "baseline" not in ids(doc) and "best-by-value" not in ids(doc)
    assert [s.id for p in doc.parts if p.id == "categories" for s in p.sections] == ["category-trend"]
    assert "details" not in [p.id for p in doc.parts]


def test_a_reports_blocks_are_read_and_refused_in_a_summary():
    block = build.block_of({"kind": "pages", "set": "all"}, "x", 1, "here")
    assert (block.KIND, block.set, block.id) == ("pages", "all", "x.1")
    tree = model.Document("summary", "", (), (model.Part("p", "P", (model.Section("s", "S", (block,)),)),))
    with pytest.raises(HeimdallError) as caught:
        build._no_report_blocks(tree, "here")
    assert "a pages block is a report's" in str(caught.value) and "section s" in caught.value.where


def test_rebased_moves_a_sections_ids_and_what_its_blocks_name():
    moved = build.rebased(build.section("overview"), "s1")
    assert moved.id == "s1-overview" and all(b.id.startswith("s1-overview.") for b in moved.blocks)
    assert [b.table for b in moved.blocks if b.KIND == "table"] == ["s1/leaderboard"]
    assert [b.view for b in moved.blocks if b.KIND == "view"] == ["s1/leaderboard", "s1/ranks", "s1/distribution"]


def test_a_blocks_key_its_kind_does_not_take_is_refused():
    with pytest.raises(HeimdallError) as caught:
        build.block_of({"kind": "view", "table": "leaderboard"}, "x", 1, "here")
    assert "no key 'table'" in str(caught.value)


def test_a_raw_block_names_its_renderer():
    with pytest.raises(HeimdallError):
        build.block_of({"kind": "raw", "text": "\\newpage"}, "x", 1, "here")
    assert build.block_of({"kind": "raw", "text": "x", "only": "pdf"}, "x", 1, "here").only == "pdf"


def test_plan_prints_the_tree():
    lines = build.plan_lines(build.build("summary"), {"overview.3": ["a.pdf", "b.pdf"]})
    text = "\n".join(lines)
    assert lines[0].startswith("document summary: Statistics · lualatex, normal")
    assert "  1 Overview  [overview]" in lines and "    1.1 Who is best  [overview]" in lines
    assert "      view overview.3: view leaderboard · places 2 figure(s)" in lines
    assert "      view strata.1: view strata, the PDF's first 10" in lines
    assert "  A Each metric in detail  [details] (appendix)" in lines
    assert "when category_trend" in text


def test_every_schema_key_is_read_somewhere():
    """A key in schema/documents.toml that build does not check against is no key."""
    spec = build.schema()
    assert set(spec) == {"document", "part", "section", "block", "recipe", "layout", "web", "density"}
    for kind in model.BLOCKS.values():
        for name in {f.name for f in dataclasses.fields(kind)} - {"id", "only", "when"}:
            assert name in spec["block"], name
