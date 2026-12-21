"""One value resolver (values.resolve, values.one): every choice of a quantity's values reads a spec there."""

from __future__ import annotations


from core.primitives import values
from core.errand.config_model import Quantity


def pdf(**bundles) -> Quantity:
    return Quantity(name="pdf", values=["MSTW", "NNPDF23lo", "NNPDF23nlo", "CT18", 4.5],
                    tags=["mstw", "nnpdf_lo", "nnpdf_nlo", "ct18", "half"], bundles=bundles)


def test_a_plot_documents_quantity_keeps_its_bundles_as_tags():
    import tomli_w, tomllib
    from plots import plotdoc
    q = pdf(lo=[0, 1], best=[3])
    table = tomllib.loads(tomli_w.dumps({"q": plotdoc._quantity(q)}))["q"]
    assert table["bundles"] == {"lo": ["mstw", "nnpdf_lo"], "best": ["ct18"]}
    back = plotdoc._quantity_of("pdf", table, "doc: ")
    assert back.bundles == {"lo": [0, 1], "best": [3]} and values.resolve(back, "lo", "w") == [0, 1]
    del table["bundles"]
    assert plotdoc._quantity_of("pdf", table, "doc: ").bundles == {}       # a document without bundles reads as now
