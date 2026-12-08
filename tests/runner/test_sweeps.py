"""Sweeps, pages, the P2 checks, seeds and the point-count gate (the decision notes)."""

from __future__ import annotations

import tomllib
from pathlib import Path

import pytest

from runner import config, identity, sweep, sweep_sets, tools, tools_argv
from runner.errors import HeimdallError

from helpers import plan, plans_of, raw, parse_at

REPO = Path(__file__).resolve().parents[2]
COUNTS = tomllib.loads((REPO / "tests" / "reference" / "point_counts.toml").read_text(encoding="utf-8"))


CASES = [(f"Demo/{'jets' if run == 'jets' else 'validation'}", cfg, counts)
         for run, table in COUNTS.items() for cfg, counts in table.items()]


@pytest.mark.parametrize(("name", "cfg", "counts"), CASES, ids=[f"{n.split('/')[1]}/{c}" for n, c, _ in CASES])
def test_point_and_page_counts_equal_the_legacy_table(name, cfg, counts):
    errand = config.load(name)
    conf = errand.pick(None if cfg == "default" else cfg)
    points = sweep.points(errand, conf)
    assert (len(points), len(sweep.pages(conf, points))) == (counts["points"], counts["pages_v2"])


def test_every_eic_configuration_plans_and_its_seed_blocks_are_disjoint():
    """Within a plan no two points share events (V9, L4). Across configurations the seeds follow the
    generator: the same generator setup (single, pdf's NNPDF23lo point, inproc) gives the same
    seeds, and different setups never overlap."""
    by_basis: dict[str, int] = {}
    blocks = []
    errand = config.load("Demo/jets")
    for key in errand.configurations:
        _, _, _, plans = plans_of("Demo/jets", key)
        spans = sorted((p.seed, p.seed + p.threads) for p in plans)
        assert all(a_end <= b_start for (_, a_end), (b_start, _) in zip(spans, spans[1:])), key
        for p in plans:
            basis = identity.seed_basis(p)
            if len(plans) == len({identity.seed_basis(q) for q in plans}):   # no clash moved it
                assert by_basis.setdefault(basis, p.seed) == p.seed, key
            blocks.append((p.seed, p.seed + p.threads, basis))
    shared = {k: v for k, v in by_basis.items() if sum(1 for *_, b in blocks if b == k) > 1}
    assert shared, "single, pdf and inproc share a generator setup"
    unique = sorted({(start, end, basis) for start, end, basis in blocks})
    assert all(a[1] <= b[0] or a[2] == b[2] for a, b in zip(unique, unique[1:]))


def _q(tags: str, key: str) -> dict:
    return {"values": list(range(len(tags.split()))), "tags": tags.split(), "key": {"pythia": key}}


def test_a_sum_of_products_fills_names_and_orders_its_points(scratch):
    """The design plan's example: two terms, each missing a quantity the other names, filled from fixed (Q6)."""
    data = raw(errand__cfgs__one__sweeps=[{"pdf": ["a", "b", "c"], "ptref": ["e", "f"]}, {"pdf": ["g", "h"], "pthat": ["i", "j"]}],
               quantities__pdf=_q("a b c g h", "PDF:pSet"), quantities__ptref=_q("e f", "A:x"),
               quantities__pthat=_q("i j", "B:y"), static={"ptref": "e", "pthat": "i"})
    errand = parse_at(data, scratch / "t.toml")
    points = sweep.points(errand, errand.pick(None))
    assert " ".join(p.name for p in points) == "a_e_i a_f_i b_e_i b_f_i c_e_i c_f_i g_e_i g_e_j h_e_i h_e_j"
    assert [p.index for p in points] == list(range(1, 11))


def test_a_sum_s_points_rank_by_pdf_with_a_marginal_a_value_over_the_points_that_have_it(scratch):
    """A non-grid's marginals: ranked by pdf, each of the five pdf values gets a row, its level the mean ℓ over its own points."""
    import math
    from stats import ranking
    data = raw(errand__cfgs__one__sweeps=[{"pdf": ["a", "b", "c"], "ptref": ["e", "f"]}, {"pdf": ["g", "h"], "pthat": ["i", "j"]}],
               quantities__pdf=_q("a b c g h", "PDF:pSet"), quantities__ptref=_q("e f", "A:x"),
               quantities__pthat=_q("i j", "B:y"), static={"ptref": "e", "pthat": "i"})
    errand = parse_at(data, scratch / "t.toml")
    points = sweep.points(errand, errand.pick(None))
    values = {p.name: {q: errand.quantities[q].tags[i] for q, i in p.choice.items()} for p in points}
    loss = {p.name: 1.0 + 0.5 * "abcgh".index(p.name[0]) + 0.1 * p.index for p in points}
    ranked = [ranking.PointLoss(stratum="c", point=name, loss=value) for name, value in loss.items()]
    settings = ranking.settings_of({"metrics": ["chi2_ndf"], "by": ["pdf"], "trim": 0.0})
    (pdf,) = ranking.marginals(ranked, values, settings)[0]
    rows = {r.value: r for r in pdf.rows}
    assert set(rows) == set("abcgh")
    for value, row in rows.items():
        mine = [math.log(ranking.DELTA + loss[n]) for n in loss if n.startswith(value)]
        assert row.level == pytest.approx(sum(mine) / len(mine))


@pytest.mark.parametrize("form", ["pdf", ["pdf"], {"pdf": "all"}, [{"pdf": "all"}]])
def test_four_forms_make_the_same_axes(scratch, form):
    conf = parse_at(raw(errand__cfgs__one__sweeps=form), scratch / "t.toml").pick(None)
    assert conf.vary == ["pdf"] and conf.chosen == {"pdf": [0, 1]}


def test_a_product_is_axes_and_a_sum_one_listed_group(scratch):
    grid = parse_at(raw(errand__cfgs__one__sweeps=["pdf", "pt0ref"], quantities__pt0ref=THREE), scratch / "a.toml").pick(None)
    assert grid.vary == ["pdf", "pt0ref"]
    terms = [{"pdf": "MSTW08lo"}, {"pdf": "NNPDF23lo", "pt0ref": "pt3*"}]
    summed = parse_at(raw(errand__cfgs__one__sweeps=terms, quantities__pt0ref=THREE, static={"pt0ref": "pt30"}),
                      scratch / "b.toml").pick(None)
    (group,) = summed.vary
    assert isinstance(group, sweep.Listed) and list(group) == ["pdf", "pt0ref"]
    assert group.rows == [{"pdf": 0, "pt0ref": 0}, {"pdf": 1, "pt0ref": 0}, {"pdf": 1, "pt0ref": 1}, {"pdf": 1, "pt0ref": 2}]


def test_pages_are_the_plot_points_grid():
    errand, conf, points, _ = plans_of("Demo/jets", "energy_pdf")
    pages = sweep.pages(conf, points)
    assert len(pages) == 4 and all(len(members) == 4 for members in pages.values())


def test_the_consumer_table_of_energy_pdf(capsys):
    from runner.session_plan import print_plan
    errand, conf, _, plans = plans_of("Demo/jets", "energy_pdf")
    for p in plans:
        tools_argv.finalise(p, p.seed)
    print_plan(errand, conf, plans[:1])
    text = capsys.readouterr().out
    assert "energies     = 5x41           → pythia:['Beams:eA', 'Beams:eB']" in text
    assert "pdf          = MSTW08lo       → pythia:PDF:pSet" in text
    assert "lepton       = ep             → pythia:Beams:idB" in text


def test_c9_an_undeclared_rivet_option_is_refused(scratch):
    data = raw(tools__rivet__options={"NOSUCH": 3})
    with pytest.raises(HeimdallError, match="does not declare the option NOSUCH") as caught:
        plan(data, scratch)
    assert "ETMIN" in caught.value.hint


def test_c9_an_unknown_analysis_is_refused(scratch):
    with pytest.raises(HeimdallError, match="no analysis 'photo_eci'"):
        plan(raw(tools__rivet__analyses=["photo_eci"]), scratch)


def test_c10_a_pdf_set_that_is_not_installed_is_refused(scratch):
    data = raw(static={"pdf": "x"}, quantities__pdf={"values": ["LHAPDF6:NoSuchSet"], "tags": ["x"]})
    with pytest.raises(HeimdallError, match="not installed") as caught:
        plan(data, scratch)
    assert "lhapdf install NoSuchSet" in caught.value.hint


def one_pdf(value):
    return raw(static={"pdf": "x"}, quantities__pdf={"values": [value], "tags": ["x"]})


@pytest.mark.parametrize("value, line", [("LHAPDF6:MSTW2008lo68cl", "PDF:pSet = LHAPDF6:MSTW2008lo68cl"),
                                         ("LHAPDF6:MSTW2008lo68cl/3", "PDF:pSet = LHAPDF6:MSTW2008lo68cl/3"),
                                         (14, "PDF:pSet = 14")])
def test_pythia_gets_the_pdf_value_as_written(scratch, value, line):
    """A prefixed value and one of Pythia's own set numbers are written as given (V40: a number is never prefixed)."""
    _, _, p = plan(one_pdf(value), scratch)
    assert line in p.writes[p.rendered["pythia"].card_combined].splitlines()


def test_a_bare_lhapdf_set_name_is_written_with_its_prefix_for_pythia(scratch):
    """V152: one spelling of a set feeds every generator; Pythia reads a bare name as a file, so it gets the
    prefix, and the card line (so the identity) is the prefixed value's."""
    _, _, bare = plan(one_pdf("MSTW2008lo68cl"), scratch)
    _, _, prefixed = plan(one_pdf("LHAPDF6:MSTW2008lo68cl"), scratch)
    assert "PDF:pSet = LHAPDF6:MSTW2008lo68cl" in bare.writes[bare.rendered["pythia"].card_combined].splitlines()
    assert identity.identity(bare) == identity.identity(prefixed)


def test_sherpa_and_herwig_take_the_set_s_name():
    from runner.quantities import check_provider
    assert check_provider("lhapdf:bare", "MSTW2008lo68cl", "x") == "MSTW2008lo68cl"
    assert check_provider("lhapdf:bare", "LHAPDF6:MSTW2008lo68cl/3", "x") == "MSTW2008lo68cl/3"
    assert check_provider("lhapdf:set", "LHAPDF6:MSTW2008lo68cl", "x") == "MSTW2008lo68cl"
    with pytest.raises(HeimdallError, match="a set's name, not a member") as caught:
        check_provider("lhapdf:set", "MSTW2008lo68cl/3", "x")
    assert "card" in caught.value.hint
    with pytest.raises(HeimdallError, match="not installed"):
        check_provider("lhapdf:set", "LHAPDF6:NoSuchSet", "x")


def test_an_override_equal_to_the_base_card_does_not_change_the_identity(scratch):
    same = {"values": [3.2, 3.4], "tags": ["pt32", "pt34"], "key": {"pythia": "MultipartonInteractions:pT0Ref"}}
    _, _, without = plan(raw(quantities__pt0ref=same), scratch)
    _, _, redundant = plan(raw(quantities__pt0ref=same, static={"pt0ref": "pt32"}), scratch)
    _, _, real = plan(raw(quantities__pt0ref=same, static={"pt0ref": "pt34"}), scratch)
    ids = [identity.identity(p) for p in (without, redundant, real)]
    assert ids[0] == ids[1] != ids[2]
    assert "MultipartonInteractions:pT0Ref = 3.2" in redundant.writes[redundant.rendered["pythia"].card_point]


def test_points_selects_by_tag_index_and_quantity():
    errand, conf, points, _ = plans_of("Demo/jets", "energy_pdf")
    assert [p.name for p in sweep.select_points(errand, conf, points, "MSTW08lo")][:1] == ["5x41_MSTW08lo"]
    assert len(sweep.select_points(errand, conf, points, "energies=18x275")) == 4
    pick = lambda spec: [p.index for p in sweep.select_points(errand, conf, points, f"energies={spec}")]
    assert len(pick("*")) == 16 and len(pick("#1")) == 4 and sorted(pick("#1") + pick("!#1")) == list(range(1, 17))
    with pytest.raises(HeimdallError, match="--points names energies = 'nope'"):
        sweep.select_points(errand, conf, points, "energies=nope")
    assert [p.index for p in sweep.select_points(errand, conf, points, "3,16")] == [3, 16]
    with pytest.raises(HeimdallError, match="matches no point"):
        sweep.select_points(errand, conf, points, "nothing")


# ── a product's values: a value spec (in place of exclude) ─────────────────────────────────────

THREE = {"values": [3.0, 3.2, 3.4], "tags": ["pt30", "pt32", "pt34"], "key": {"pythia": "MultipartonInteractions:pT0Ref"}}


def swept(scratch, **changes):
    errand = parse_at(raw(**changes), scratch / "t.toml")
    return sweep.points(errand, errand.pick(None))


def test_a_value_left_out_leaves_the_sweep(scratch):
    got = swept(scratch, quantities__pt0ref=THREE, errand__cfgs__one__sweeps=[{"pdf": "all", "pt0ref": ["!pt32"]}])
    assert [p.name for p in got] == ["MSTW08lo_pt30", "MSTW08lo_pt34", "NNPDF23lo_pt30", "NNPDF23lo_pt34"]
    assert [p.index for p in got] == [1, 2, 3, 4]                     # numbered over what is swept
    assert got[1].choice == {"pdf": 0, "pt0ref": 2}                    # the value keeps its own place


def test_a_fixed_value_need_not_be_among_the_points(scratch):
    _, _, p = plan(raw(quantities__pt0ref=THREE, static={"pt0ref": "pt32"}), scratch)
    assert p.values["pt0ref"] == 1


def test_leaving_values_out_changes_no_remaining_point(scratch):
    _, _, before = plan(raw(quantities__pt0ref=THREE, errand__cfgs__one__sweeps=["pt0ref"]), scratch)
    _, _, after = plan(raw(quantities__pt0ref=THREE, errand__cfgs__one__sweeps=[{"pt0ref": ["!pt32", "!pt34"]}]), scratch)
    assert (before.point.name, before.identity) == (after.point.name, after.identity)


@pytest.mark.parametrize("spec, message", [
    ("pt99", "points names pt0ref = 'pt99', which is no value of it"), (["!*"], "leaves no value"),
    ("#4", "points names pt0ref = '#4', which is no value of it"),
])
def test_what_a_products_values_refuse(scratch, spec, message):
    with pytest.raises(HeimdallError, match=message):
        swept(scratch, quantities__pt0ref=THREE, errand__cfgs__one__sweeps=[{"pt0ref": spec}])


def test_a_set_entry_names_its_folder():
    """[plot].sets (V159): a selector names its folder, a list is set<k>, a table its name; shapes refused."""
    from runner.errors import HeimdallError
    from runner.sweep_sets import set_entries
    got = set_entries([[1, 2], "pdf=NNPDF23lo", "sh3_*", 7, {"name": "lo", "points": ["py8"]}], "w")
    assert [(s.name, s.selectors) for s in got] == [
        ("set1", [1, 2]), ("pdf-NNPDF23lo", ["pdf=NNPDF23lo"]), ("sh3_", ["sh3_*"]), ("#7", [7]), ("lo", ["py8"])]
    assert not any(s.axes for s in got)
    for bad in ([[]], [[0]], [{"name": "x"}], [{"name": "a/b", "points": [1]}], [[True]], ["all", "all"]):
        with pytest.raises(HeimdallError):
            set_entries(bad, "w")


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


def test_a_set_table_is_a_product_of_page_axes_and_of_curve_axes(scratch):
    """set1: a page per generator × chosen energy, in the order written; on each, every event count × pdf,
    the counts in their written order, outermost; labelled by both, the pdf coloured and the count dashed;
    a palette shorter than the colour axis is said."""
    errand, points = four(scratch)
    strata, notes = cells_of(errand, points, SET1, palette=list("abcde"))
    assert [c.key for c in strata] == ["py8_10x20", "py8_15x60", "sh3_10x20", "sh3_15x60"] and notes == []
    assert strata[0].text == "Pythia, 10x20"
    names = [m.name for m in strata[0].members]
    assert len(names) == 15 and names[:6] == [f"py8_10x20_10M_pdf{i}" for i in range(1, 6)] + ["py8_10x20_100M_pdf1"]
    assert names[-1] == "py8_10x20_100k_pdf5" and strata[0].labelled == [["events"], ["pdf"]]
    assert strata[0].roles == {"colour": "pdf", "line": "events"}
    assert notes == [] and cells_of(errand, points, SET1, palette=["#a", "#b"])[1] == [
        "set set1: 36 curve(s) look like another on its page (py8_10x20_10M_pdf1 and py8_10x20_10M_pdf3 on py8_10x20): "
        'give them colours of their own, or the set a longer palette, style = { curves = { palette = ["#rrggbb", …] } }']
    looks = strata[3].looks                          # the same value, the same look, on every page
    assert looks["sh3_15x60_100M_pdf4"] == {"colour": "d", "line": "dashed"} == \
        {k: v for k, v in strata[0].looks["py8_10x20_100M_pdf4"].items()}


def test_a_list_of_curve_tables_is_their_union_in_order(scratch):
    """set2: py8 × {pdf1, pdf2, pdf5}, then sh3 × {pdf1, pdf3, pdf4}: 6 curves, not 2 × 5. energies, which
    neither names and which takes 3 values, pages too, and the stage is told."""
    errand, points = four(scratch)
    strata, notes = cells_of(errand, points, SET2)
    assert [c.key for c in strata][:4] == ["10M_10x20", "10M_15x60", "10M_18x275", "100M_10x20"] and len(strata) == 9
    assert [m.name for m in strata[0].members] == ["py8_10x20_10M_pdf1", "py8_10x20_10M_pdf2", "py8_10x20_10M_pdf5",
                                                  "sh3_10x20_10M_pdf1", "sh3_10x20_10M_pdf3", "sh3_10x20_10M_pdf4"]
    assert notes == ["set set2: energies is named by neither pages nor curves and takes several values: a page each"]
    fixed = {**SET2, "pages": {"events": "all", "energies": "18x275"}}
    assert [c.key for c in cells_of(errand, points, fixed)[0]] == ["10M_18x275", "100M_18x275", "100k_18x275"]


@pytest.mark.parametrize("none", ["none", [], {}])
def test_pages_none_puts_every_curve_on_one_page(scratch, none):
    """V178: pages = "none" (or [] or {}): no page axis, a page per object holding every curve; what the curves
    leave out (energies, events) joins the curves, where without pages it would page, said."""
    errand, points = four(scratch)
    strata, notes = cells_of(errand, points, {**SET2, "pages": none})
    (stratum,) = strata
    assert stratum.key == "" and notes == [] and len(stratum.members) == 6 * 3 * 3
    assert stratum.labelled == [["generator"], ["pdf"], ["energies"], ["events"]]
    assert {m.name for m in stratum.members} == {m.name for c in cells_of(errand, points, SET2)[0] for m in c.members}
    only = {"pages": none, "curves": {"generator": "all", "pdf": "pdf1", "events": "10M", "energies": "10x20"}}
    (stratum,), notes = cells_of(errand, points, only)
    assert [m.name for m in stratum.members] == ["py8_10x20_10M_pdf1", "sh3_10x20_10M_pdf1"] and notes == []


def test_a_filter_takes_globs_exclusions_and_numbers(scratch):
    errand, points = four(scratch)
    entry = {"pages": {"generator": "py8", "energies": "10x20"}, "curves": {"events": 100_000, "pdf": ["!pdf2", "!pdf4"]}}
    (stratum,), _ = cells_of(errand, points, entry)
    assert [m.name for m in stratum.members] == [f"py8_10x20_100k_pdf{i}" for i in (1, 3, 5)]
    assert stratum.labelled == [["pdf"]] and stratum.roles == {}       # one axis varies: the palette in turn
    globbed = {"pages": {"energies": "1*x*0", "generator": "py8"}, "curves": {"events": "10*", "pdf": "pdf1"}}
    strata, _ = cells_of(errand, points, globbed)
    assert [c.key for c in strata] == ["10x20_py8", "15x60_py8"]
    assert [m.name for m in strata[0].members] == ["py8_10x20_10M_pdf1", "py8_10x20_100M_pdf1", "py8_10x20_100k_pdf1"]


def test_a_reference_is_moved_first_and_a_look_is_chosen(scratch):
    errand, points = four(scratch)
    entry = {**SET2, "pages": {"events": "10M", "energies": "10x20"}, "reference": {"generator": "sh3", "pdf": "pdf3"},
             "look": {"colour": "generator"}}
    (stratum,), notes = cells_of(errand, points, entry)
    assert stratum.members[0].name == "sh3_10x20_10M_pdf3"
    assert stratum.looks["sh3_10x20_10M_pdf3"] == {"colour": "#b"} and stratum.looks["py8_10x20_10M_pdf5"] == {"colour": "#a"}
    assert notes == ["set set2: 4 curve(s) look like another on its page (py8_10x20_10M_pdf1 and py8_10x20_10M_pdf2 on 10M_10x20): "
                     'give them colours of their own, or the set a longer palette, style = { curves = { palette = ["#rrggbb", …] } }']
    assert cells_of(errand, points, {**entry, "look": "palette"})[0][0].looks == {}
    missed = {**entry, "reference": {"generator": "sh3", "pdf": "pdf2"}, "look": "palette"}   # each there, not together
    assert cells_of(errand, points, missed)[1] == ["set set2: reference matches no curve on 1 of 1 batch(es): "
                                                 "their first curve is the reference"]


def test_a_curves_value_may_carry_its_own_look(scratch):
    """{ tag, colour (or color), line, width }: the look of the curves that filter draws with it, over the set's
    look; the same value in another filter keeps the set's. { tags (or all = true), colours, lines, widths }:
    several values' looks in their order, one each."""
    errand, points = four(scratch)
    entry = {"pages": {"events": "10M", "energies": "10x20"},
             "curves": [{"generator": "py8", "pdf": [{"tag": "pdf1", "color": "#d62728", "line": "dashed"}, "pdf2"]},
                        {"generator": "sh3", "pdf": ["pdf1", {"tag": "pdf*", "width": 2}]}]}
    (stratum,), _ = cells_of(errand, points, entry)
    assert [m.name for m in stratum.members] == ["py8_10x20_10M_pdf1", "py8_10x20_10M_pdf2"] + \
        [f"sh3_10x20_10M_pdf{i}" for i in range(1, 6)]
    assert stratum.roles == {"colour": "pdf", "line": "generator"}
    assert stratum.looks["py8_10x20_10M_pdf1"] == {"colour": "#d62728", "line": "dashed"}
    assert stratum.looks["py8_10x20_10M_pdf2"] == {"colour": "#b", "line": "solid"}
    assert stratum.looks["sh3_10x20_10M_pdf1"] == {"colour": "#a", "line": "dashed", "width": 2}
    listed = {"pages": {"generator": "sh3", "events": "10M", "energies": "10x20"},
              "curves": {"pdf": {"all": True, "colors": ["#" + i * 6 for i in "12345"], "lines": ["dotted"] * 5}}}
    (stratum,), _ = cells_of(errand, points, listed)
    assert [stratum.looks[m.name] for m in stratum.members] == [{"colour": "#" + i * 6, "line": "dotted"} for i in "12345"]
    picked = {**listed, "curves": {"pdf": {"tags": ["pdf4", "pdf2"], "colours": ["#444444", "#222222"]}}}
    (stratum,), _ = cells_of(errand, points, picked)
    assert {m.name: stratum.looks[m.name]["colour"] for m in stratum.members} == {"sh3_10x20_10M_pdf4": "#444444", "sh3_10x20_10M_pdf2": "#222222"}
    for bad, message in ((({"pages": {"pdf": [{"tag": "pdf1", "colour": "#000000"}]}}), "a curves filter's"),
                         ({"curves": {"pdf": {"all": True, "colours": ["#111111", "#222222"]}}}, r"pdf: 2 colours for 5 values"),
                         ({"curves": {"pdf": {"all": True, "shades": ["#111111"]}}}, "values with their looks are"),
                         ({"curves": {"pdf": [{"tag": "pdf1"}]}}, "is { tag"),
                         ({"curves": {"pdf": [{"tag": "pdf1", "line": "wavy"}]}}, "style line = 'wavy' is not one")):
        with pytest.raises(HeimdallError, match=message):
            cells_of(errand, points, bad)


def test_a_curves_value_may_carry_its_own_fill(scratch):
    """A styled value's look takes the fill keys too: fill, fill_alpha, fill_colour, each checked as a look's."""
    errand, points = four(scratch)
    entry = {"pages": {"events": "10M", "energies": "10x20", "generator": "py8"},
             "curves": {"pdf": [{"tag": "pdf1", "fill": "zero", "fill_alpha": 0.15, "fill_colour": "#99c2e0"}, "pdf2"]}}
    (stratum,), _ = cells_of(errand, points, entry)
    assert stratum.looks["py8_10x20_10M_pdf1"] == {"fill": "zero", "fill_alpha": 0.15, "fill_colour": "#99c2e0"}
    for look, message in (({"fill": "under"}, "style fill = 'under' is not one"), ({"fill_alpha": 1.5}, "fill_alpha = 1.5 is not one"),
                          ({"fill_colour": True}, "fill_colour = True is not one")):
        with pytest.raises(HeimdallError, match=message):
            cells_of(errand, points, {**entry, "curves": {"pdf": [{"tag": "pdf1", **look}]}})


@pytest.mark.parametrize("entry, message", [
    ({"pages": {"generatr": "all"}}, "'generatr', which is not a quantity"),
    ({"curves": {"events": ["10M", "1M"]}}, r"events = '1M', which is no value of it"),
    ({"pages": {"pdf": "all"}, "curves": {"pdf": "pdf1"}}, "names pdf in both pages and curves"),
    ({"curves": {"pdf": "all", "events": "all"}, "look": {"line": "pdf"}}, "there are 4 line styles"),
    ({"curves": {"pdf": "all"}, "look": {"colour": "events"}}, "not one of the set's curve axes"),
    ({"curves": {"pdf": "all"}, "colour": "pdf"}, "a set takes no 'colour'"),
    ({"curves": {"pdf": "all"}, "ratio": "yes"}, "'ratio' must be"),
    ({"name": "x"}, "a set names its points"),
    ({"curves": {"pdf": []}}, "names at least one value"),
    ({"pages": "nothing", "curves": {"pdf": "all"}}, 'or "none"'),
])
def test_what_a_set_table_refuses(scratch, entry, message):
    errand, points = four(scratch)
    with pytest.raises(HeimdallError, match=message):
        cells_of(errand, points, entry)


def test_a_value_no_point_has_is_refused_at_plan_time(scratch):
    errand = parse_at(raw(quantities=FOUR, errand__cfgs__one__sweeps=["generator", "pdf"]), scratch / "t.toml")
    points = sweep.points(errand, errand.pick(None))
    spec, = sweep_sets.set_entries([{"curves": {"events": "10M"}}], "w")
    with pytest.raises(HeimdallError, match="no point of the configuration sets"):
        sweep_sets.check_set(errand, spec, points)
    spec, = sweep_sets.set_entries([{"curves": {"pdf": ["pdf1", "pdf9"]}}], "w")
    with pytest.raises(HeimdallError, match="no value of it") as refused:
        sweep_sets.check_set(errand, spec, points)
    assert "pdf: pdf1, pdf2, pdf3, pdf4, pdf5" in refused.value.hint



# ── V167: the totality set, named sets ───────────────────────────────────────────────────────────

def test_totality_curves_the_axis_closest_to_five(scratch):
    """The user's rule: the curves along the axis of 4–7 values closest to 5 (else the closest to 5, the earlier
    on a tie), the pages along every other axis with several values; plot_points, when set, win."""
    errand, points = four(scratch)                                      # generator 2, energies 3, events 3, pdf 5
    conf = errand.pick(None)
    assert sweep_sets.totality(conf, points) == {"pages": {"generator": "all", "energies": "all", "events": "all"},
                                            "curves": {"pdf": "all"}}
    two = parse_at(raw(quantities=FOUR, errand__cfgs__one__sweeps=["generator", "energies"]), scratch / "t2.toml")
    assert sweep_sets.totality(two.pick(None), sweep.points(two, two.pick(None))) == \
        {"pages": {"generator": "all"}, "curves": {"energies": "all"}}          # 3 is closer to 5 than 2
    paged = parse_at(raw(quantities=FOUR, errand__cfgs__one__sweeps=["generator", "pdf"],
                             errand__cfgs__one__plot_points=["pdf"]), scratch / "t3.toml")
    assert sweep_sets.totality(paged.pick(None), sweep.points(paged, paged.pick(None))) == \
        {"pages": {"pdf": "all"}, "curves": {"generator": "all"}}
    alone = parse_at(raw(errand__cfgs__one__sweeps=[]), scratch / "t4.toml")
    assert sweep_sets.totality(alone.pick(None), sweep.points(alone, alone.pick(None))) == {"points": ["all"]}
    strata, notes = cells_of(errand, points, {"name": "totality", **sweep_sets.totality(conf, points)})
    assert len(strata) == 2 * 3 * 3 and all(len(c.members) == 5 for c in strata) and notes == []


def test_sets_may_be_named_tables(scratch):
    """[plot.sets.<name>] (V167): a set table each, or selectors, named by their key; the list form is named so too."""
    from runner.sweep_sets import named_sets, set_entries
    got = set_entries({"lo": [1, 2], "pdfs": {"curves": {"pdf": "all"}}, "one": "pdf=pdf1"}, "w")
    assert [(s.name, s.selectors, s.axes) for s in got] == [("lo", [1, 2], False), ("pdfs", [], True), ("one", ["pdf=pdf1"], False)]
    assert named_sets([[1, 2], "all", {"name": "x", "curves": {"pdf": "all"}}]) == {
        "set1": {"points": [1, 2]}, "all": {"points": ["all"]}, "x": {"curves": {"pdf": "all"}}}
    with pytest.raises(HeimdallError, match="is named by its key"):
        set_entries({"lo": {"name": "hi", "points": [1]}}, "w")


def test_stages_choose_the_stages_and_draw_the_sets(scratch):
    """[errand].stages and .draw (V167): a configuration's own over [errand]'s; left out, all stages but the
    report, and every set."""
    errand = parse_at(raw(errand__stages=["points", "plot"],
                              errand__cfgs__two={"tools": [["pythia", "rivet"]], "draw": ["totality"]}), scratch / "t.toml")
    assert errand.pick("one").stages == {"points", "plot"} and errand.pick("two").draw == ["totality"]
    default = parse_at(raw(), scratch / "u.toml").pick(None)
    assert default.stages == {"pre", "points", "combine", "post", "plot", "stats"} and default.draw is None
    for bad in ({"errand__plot": False}, {"errand__stats": ["totality"]}, {"plot": {"statistics": False}},
                {"plot": {"make_report": True}}):
        with pytest.raises(HeimdallError, match="unknown key"):
            parse_at(raw(**bad), scratch / "v.toml")
    with pytest.raises(HeimdallError, match="must be one of|is not one of"):
        parse_at(raw(errand__stages=["plots"]), scratch / "w.toml")


def test_stats_is_a_section_and_a_gate(scratch):
    """[stats] (V168) is checked when the file is read."""
    errand = parse_at(raw(stats={"normalise": "area", "reference": {"pdf": "NNPDF23lo"}}), scratch / "t.toml")
    assert errand.stats == {"normalise": "area", "reference": {"pdf": "NNPDF23lo"}}
    for bad, message in (({"normalize": "area"}, "unknown key 'normalize'"), ({"reference": "first"}, "must be one of"),
                         ({"reference": {}}, "a filter is a table")):
        with pytest.raises(HeimdallError, match=message):
            parse_at(raw(stats=bad), scratch / "u.toml")


def derived_cells(table: dict, energies: list | None = None) -> tuple[dict, list[str]]:
    """A set's strata on a plot document with [plot.derived] beam_p (energies' part 0) and beam_e (its part 1):
    stratum → (its curves' point names, the axes that label them), and what the stage says."""
    from runner import plotdoc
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
    from runner import plotdoc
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
