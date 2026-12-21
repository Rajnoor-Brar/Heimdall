"""The documents engine's tree (round 43 P1.2, R43 § One model, two renderers): twelve block kinds, each frozen with its
id, `only` and `when`; the items moved from plot/figures/document.py, re-exported there; numbering by the layout."""

from __future__ import annotations

import dataclasses
from pathlib import Path

import pytest

from documents import model
from support import REPO


def test_the_twelve_block_kinds_are_frozen_with_an_id_only_and_when():
    assert list(model.BLOCKS) == ["title", "contents", "prose", "tiles", "view", "table", "record", "pages", "compare",
                                  "tools", "files", "raw"]
    for kind, cls in model.BLOCKS.items():
        block = cls(id=f"x-{kind}")
        assert (block.id, block.only, block.when, block.KIND) == (f"x-{kind}", "", "", kind)
        with pytest.raises(dataclasses.FrozenInstanceError):
            block.id = "y"


def test_a_reports_kinds_are_in_the_model():
    assert set(model.REPORT_ONLY) <= set(model.BLOCKS)


def test_the_items_are_the_models_and_document_py_is_gone():
    """Round 57 P2.2: plot/figures/document.py, which re-exported them, is gone with the report's own pipeline."""
    assert not (REPO / "framework" / "painter" / "figures" / "document.py").exists()
    for name in ("Cell", "Row", "Table", "Ranking", "Text", "Images", "Paint", "INK", "MUTED", "SURFACE", "SERIES"):
        assert hasattr(model, name), name
    table = model.Table("t", "T", ["a"], [model.Row("r", [model.Cell("1")])])
    assert table.rows[0].cells[0].fill == model.SURFACE


def _document(numbering: str) -> model.Document:
    one = model.Part("results", "Results", (model.Section("overview", "Overview"), model.Section("marginals", "Marginals")))
    two = model.Part("method", "Method", (model.Section("record", "Record"),))
    extra = model.Part("details", "Details", (model.Section("metric-chi2", "chi2"),), appendix=True)
    return model.Document("summary", "Statistics", (model.Title("title"),), (one, two, extra),
                          layout={"numbering": numbering})


def test_numbering_by_part_and_section_with_appendices_lettered():
    assert model.numbered(_document("part.section")) == {
        "part-results": "1", "overview": "1.1", "marginals": "1.2", "part-method": "2", "record": "2.1",
        "part-details": "A", "metric-chi2": "A.1"}


def test_numbering_by_section_runs_across_parts():
    numbers = model.numbered(_document("section"))
    assert (numbers["overview"], numbers["marginals"], numbers["record"]) == ("1", "2", "3")
    assert "part-results" not in numbers and numbers["metric-chi2"] == "A.1"


def test_no_numbering():
    assert model.numbered(_document("none")) == {}


def test_a_documents_blocks_in_order_front_first():
    doc = _document("none")
    assert [b.id for _, b in doc.blocks()] == ["title"]
    assert [s.id for _, s in doc.sections()] == ["overview", "marginals", "record", "metric-chi2"]


def test_the_model_reads_no_file():
    assert "open(" not in Path(model.__file__).read_text(encoding="utf-8")
