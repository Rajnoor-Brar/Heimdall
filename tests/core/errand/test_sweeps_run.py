"""Sweeps, pages, the P2 checks, seeds and the point-count gate (the decision notes)."""

from __future__ import annotations

import tomllib
from pathlib import Path

import pytest

from core.errand import sweep
from core.errand import sweep_sets
from core.primitives.errors import HeimdallError

from helpers import raw, parse_at

REPO = Path(__file__).resolve().parents[3]
COUNTS = tomllib.loads((REPO / "tests" / "reference" / "point_counts.toml").read_text(encoding="utf-8"))


CASES = [(f"Demo/{'jets' if run == 'jets' else 'validation'}", cfg, counts)
         for run, table in COUNTS.items() for cfg, counts in table.items()]


def _q(tags: str, key: str) -> dict:
    return {"values": list(range(len(tags.split()))), "tags": tags.split(), "key": {"pythia": key}}




def one_pdf(value):
    return raw(static={"pdf": "x"}, quantities__pdf={"values": [value], "tags": ["x"]})


# ── a product's values: a value spec (in place of exclude) ─────────────────────────────────────

THREE = {"values": [3.0, 3.2, 3.4], "tags": ["pt30", "pt32", "pt34"], "key": {"pythia": "MultipartonInteractions:pT0Ref"}}


def swept(scratch, **changes):
    errand = parse_at(raw(**changes), scratch / "t.toml")
    return sweep.points(errand, errand.pick(None))


# ── V163: sets of page axes and curve groups, each table an outer product of its quantities' values ──

FOUR = {   # four swept axes, as a study's generator × beam energies × event counts × PDFs (pT0Ref the generator's stand-in)
    "generator": {"values": [3.0, 3.2], "tags": ["py8", "sh3"], "labels": ["Pythia", "Sherpa"],
                  "key": {"pythia": "MultipartonInteractions:pT0Ref"}},
    "energies": {"values": [[20, 10], [60, 15], [275, 18]], "tags": ["10x20", "15x60", "18x275"]},
    "events": {"values": [10_000_000, 100_000_000, 100_000], "tags": ["10M", "100M", "100k"]},
    "pdf": {"values": [f"LHAPDF6:p{i}" for i in range(1, 6)], "tags": [f"pdf{i}" for i in range(1, 6)]},
}
SET1 = {"name": "set1", "pages": {"generator": "all", "energies": ["10x20", "15x60"]},
        "curves": {"events": ["10M", "100M", "100k"], "pdf": "all"}}
SET2 = {"name": "set2", "pages": {"events": "all"},
        "curves": [{"generator": "py8", "pdf": ["pdf1", "pdf2", "pdf5"]}, {"generator": "sh3", "pdf": ["pdf1", "pdf3", "pdf4"]}]}


def four(scratch):
    errand = parse_at(raw(quantities=FOUR, errand__cfgs__one__sweeps=["generator", "energies", "events", "pdf"]), scratch / "t.toml")
    return errand, sweep.points(errand, errand.pick(None))


def cells_of(errand, points, entry, palette=("#a", "#b", "#c", "#d", "#e", "#f")):
    spec, = sweep_sets.set_entries([entry], "w")
    sweep_sets.check_set(errand, spec, points)
    return sweep_sets.set_batches(errand, points, spec, list(palette))


# ── V167: the totality set, named sets ───────────────────────────────────────────────────────────


def derived_cells(table: dict, energies: list | None = None) -> tuple[dict, list[str]]:
    """A set's strata on a plot document with [plot.derived] beam_p (energies' part 0) and beam_e (its part 1):
    stratum → (its curves' point names, the axes that label them), and what the stage says."""
    from plots import plotdoc
    from test_derived_axes import a_document
    derived = {"beam_p": {"from": "energies", "part": 0, "tag": "p{}"}, "beam_e": {"from": "energies", "part": 1, "tag": "e{}"}}
    doc, _, members = plotdoc.load(a_document(derived, energies=energies, bare=False))
    spec = sweep_sets.set_entries({"s": table}, "[plot.sets]")[0]
    found, said = sweep_sets.set_batches(doc, members, spec)
    return {c.key: ([m.point.name for m in c.members], [g[0] for g in c.labelled]) for c in found}, said


def test_a_derived_axis_pages_and_its_source_does_not_page_by_itself():
    strata, said = derived_cells({"pages": {"beam_e": "all", "pdf": "MSTW08lo"}, "curves": {"beam_p": "all"}})
    assert list(strata) == ["e5_MSTW08lo", "e10_MSTW08lo", "e18_MSTW08lo", "e27.5_MSTW08lo"]       # no page by energies
    assert all(len(points) == 1 and labels == ["beam_p"] for points, labels in strata.values())
    assert not any("energies" in line for line in said)


def test_a_page_s_curves_read_by_the_derived_axis_that_varies_on_it():
    rows = [{"tag": "18x275", "value": [275, 18]}, {"tag": "18x100", "value": [100, 18]}, {"tag": "5x100", "value": [100, 5]}]
    strata, _ = derived_cells({"pages": {"beam_e": "all", "pdf": "MSTW08lo"}}, energies=rows)      # curves left out
    assert strata["e18_MSTW08lo"] == (["18x275_MSTW08lo", "18x100_MSTW08lo"], ["beam_p"])      # E_p varies there, not energies
    assert strata["e5_MSTW08lo"][1] == ["energies"]                                            # one curve: as before
    explicit, _ = derived_cells({"pages": {"energies": "all"}}, energies=rows)                 # no derived axis named
    assert explicit["18x275"][1] == ["pdf"]


def test_where_keeps_its_points_and_neither_pages_nor_names():
    strata, said = derived_cells({"where": {"pdf": "MSTW08lo"}, "pages": {"beam_e": "all"}, "curves": {"beam_p": "all"}})
    assert list(strata) == ["e5", "e10", "e18", "e27.5"]                       # no pdf in a stratum's name
    assert all(points == [p for p in points if p.endswith("_MSTW08lo")] and len(points) == 1 for points, _ in strata.values())
    assert not said
    alone, _ = derived_cells({"where": {"pdf": "NNPDF23lo"}})                  # where alone: its points, curves by what varies
    assert list(alone) == [""] and alone[""][0] == [f"{t}_NNPDF23lo" for t in ("5x41", "10x100", "18x275", "27x920")]
    assert alone[""][1] == ["energies"]


def test_a_quantity_in_where_and_in_pages_or_curves_is_refused_and_where_s_values_are_checked(scratch):
    for table, role in (({"where": {"pdf": "MSTW08lo"}, "pages": {"pdf": "all"}}, "pages"),
                        ({"where": {"pdf": "MSTW08lo"}, "curves": {"pdf": "all"}}, "curves")):
        with pytest.raises(HeimdallError, match=f"a set names pdf in where and in {role}: a quantity has one role in a set"):
            sweep_sets.set_entries({"s": table}, "[plot.sets]")
    from plots import plotdoc
    from test_derived_axes import a_document
    doc, _, members = plotdoc.load(a_document({}, bare=False))
    spec = sweep_sets.set_entries({"s": {"where": {"pdf": "CT18"}}}, "[plot.sets]")[0]
    with pytest.raises(HeimdallError, match="CT18"):
        sweep_sets.check_set(doc, spec, members)


GRID = [{"tag": "18x275", "value": [275, 18]}, {"tag": "18x100", "value": [100, 18]},
        {"tag": "5x275", "value": [275, 5]}, {"tag": "5x100", "value": [100, 5]}]


def test_a_pages_list_makes_each_filters_cells_in_turn_labelled_by_what_varies():
    strata, said = derived_cells({"where": {"pdf": "MSTW08lo"}, "pages": [{"beam_e": "all"}, {"beam_p": "all"}]}, energies=GRID)
    assert list(strata) == ["e18", "e5", "p275", "p100"] and not said
    assert strata["e18"] == (["18x100_MSTW08lo", "18x275_MSTW08lo"], ["beam_p"])      # curves left out: by what varies,
    assert strata["p100"] == (["5x100_MSTW08lo", "18x100_MSTW08lo"], ["beam_e"])      # in its values' order, not the points'
    one, _ = derived_cells({"where": {"pdf": "MSTW08lo"}, "pages": {"beam_e": "all"}}, energies=GRID)
    assert one["e18"][0] == ["18x275_MSTW08lo", "18x100_MSTW08lo"]                  # a filter of pages: point order, as before
    listed, _ = derived_cells({"where": {"pdf": "MSTW08lo"}, "pages": [{"beam_e": "all"}]}, energies=GRID)
    assert listed["e18"][0] == ["18x100_MSTW08lo", "18x275_MSTW08lo"]               # a list of one filter: by value
    twice, _ = derived_cells({"where": {"pdf": "MSTW08lo"}, "pages": [{"beam_e": "all"}, {"beam_e": "e5"}]}, energies=GRID)
    assert list(twice) == ["e18", "e5"]                                              # a stratum is made once
    with pytest.raises(HeimdallError, match="a list of pages is of filters"):
        sweep_sets.set_entries({"s": {"pages": [{"beam_e": "all"}, "none"]}}, "[plot.sets]")
