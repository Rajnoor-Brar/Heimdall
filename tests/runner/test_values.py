"""One value resolver (values.resolve, values.one): every choice of a quantity's values reads a spec there."""

from __future__ import annotations

import pytest

from runner import values
from runner.config_model import Quantity
from runner.errors import HeimdallError


def pdf(**bundles) -> Quantity:
    return Quantity(name="pdf", values=["MSTW", "NNPDF23lo", "NNPDF23nlo", "CT18", 4.5],
                    tags=["mstw", "nnpdf_lo", "nnpdf_nlo", "ct18", "half"], bundles=bundles)


@pytest.mark.parametrize(("spec", "found"), [
    ("all", [0, 1, 2, 3, 4]),
    ("nnpdf_*", [1, 2]),
    (["ct18", "mstw", "ct18"], [3, 0]),                       # in the order written, each once
    ("!mstw", [1, 2, 3, 4]),                                  # only exclusions: every other value
    (["nnpdf_*", "!nnpdf_lo"], [2]),
    ("#2", [1]),
    (4.5, [4]),
    ("lo", [0, 1]),                                           # a bundle
    (["lo", "ct18"], [0, 1, 3]),
])
def test_a_spec_gives_value_indices_in_the_order_written(spec, found):
    assert values.resolve(pdf(lo=[0, 1]), spec, "here") == found


def test_a_spec_naming_no_value_is_refused_with_the_tags():
    with pytest.raises(HeimdallError, match="a set names pdf = 'nnpdf'") as caught:
        values.resolve(pdf(), "nnpdf", "here", said="a set names")
    assert "nnpdf_lo" in caught.value.hint and caught.value.where == "here"
    with pytest.raises(HeimdallError, match="#9"):
        values.resolve(pdf(), "#9", "here")


def test_one_value_by_tag_number_or_value_and_more_refused():
    q = pdf(lo=[0, 1], best=[3])
    assert values.one(q, "ct18", "w") == 3 and values.one(q, "#1", "w") == 0
    assert values.one(q, "NNPDF23nlo", "w") == 2 and values.one(q, 4.5, "w") == 4
    assert values.one(q, "best", "w") == 3                    # a bundle of one value
    with pytest.raises(HeimdallError, match="is 2 values of"):
        values.one(q, "lo", "w")
    with pytest.raises(HeimdallError, match="'x' is not a value of \\[quantities.pdf\\]"):
        values.one(q, "x", "w")
    with pytest.raises(HeimdallError, match="outside 1..5"):
        values.one(q, "#6", "w")


def test_a_plot_documents_quantity_keeps_its_bundles_as_tags():
    import tomli_w, tomllib
    from runner import plotdoc
    q = pdf(lo=[0, 1], best=[3])
    table = tomllib.loads(tomli_w.dumps({"q": plotdoc._quantity(q)}))["q"]
    assert table["bundles"] == {"lo": ["mstw", "nnpdf_lo"], "best": ["ct18"]}
    back = plotdoc._quantity_of("pdf", table, "doc: ")
    assert back.bundles == {"lo": [0, 1], "best": [3]} and values.resolve(back, "lo", "w") == [0, 1]
    del table["bundles"]
    assert plotdoc._quantity_of("pdf", table, "doc: ").bundles == {}       # a document without bundles reads as now

