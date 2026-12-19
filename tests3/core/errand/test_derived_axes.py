"""Derived axes, [plot.derived] (doc:plots-sets): a quantity cut from the parts of another's list values, built
when a plot document is loaded. The documents are written here by hand, as a run writes them (`plotdoc.dumps`), from
the fixture's `energies` (its values `[E_p, E_e]`); nothing runs."""

from __future__ import annotations

import tomllib


from support import REPO

ENERGIES = tomllib.loads((REPO / "tests" / "fixtures" / "work" / "configs" / "Demo" / "inproc_validation.toml").read_text(encoding="utf-8"))[
    "quantities"]["energies"]["points"]
PDF = [{"tag": "MSTW08lo", "value": "LHAPDF6:MSTW2008lo68cl"}, {"tag": "NNPDF23lo", "value": "LHAPDF6:NNPDF23_lo_as_0130_qed"}]


