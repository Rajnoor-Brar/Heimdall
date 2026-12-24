"""A Run's plot document keeps only what its points use (`[plot] only_import_used`, doc:plots): the looks of the tags
they use, the sets that select one of them; a kept document gains a new value's look and keeps the user's."""

from __future__ import annotations

import re
import tomllib

from core.tools import identity
from plots import plotdoc
from core.errand import quantities
from core.errand import sweep
from core.tools import tools

from helpers import parse, raw

TAGS = [f"pt{n}" for n in (26, 28, 30, 32, 34, 36, 38, 40)]
EIGHT = {"values": [n / 10 for n in (26, 28, 30, 32, 34, 36, 38, 40)], "tags": TAGS,
         "key": {"pythia": "MultipartonInteractions:pT0Ref"}}
LOOKS = {tag: f"#00000{k}" for k, tag in enumerate(TAGS)}


def written(scratch, name: str, used: list[str], fresh: bool = False, **changes):
    """plotdoc.write over the Run folder of `name` for points sweeping `used` of ptref's eight values (`fresh`: its
    document removed first, the results root outliving a session): (the document, the notes)."""
    data = raw(quantities__ptref=EIGHT, errand__cfgs__one__sweeps={"ptref": used}, errand__name=name,
               plot={"looks": {"ptref": dict(LOOKS)}, "sets": [{"name": "late", "curves": {"ptref": ["pt38", "pt40"]}},
                                                              {"name": "early", "curves": {"ptref": "pt2*"}}],
                     "draw": ["totality", "late", "early"], **changes})
    errand = parse(data, scratch)
    conf = errand.pick(None)
    master = quantities.load_master(errand.assignment, errand.master_toml)
    plans = [tools.plan_point(errand, conf, point, master) for point in sweep.points(errand, conf)]
    for plan in plans:
        plan.identity = identity.identity(plan)
    if fresh:
        plotdoc.path_of(plans[0].folders.results).unlink(missing_ok=True)
    target, notes = plotdoc.write(errand, conf, plans)
    return target, tomllib.loads(target.read_text(encoding="utf-8")), notes


def test_eight_looks_four_used_four_written_and_a_set_selecting_none_left_out_and_said(scratch):
    target, doc, notes = written(scratch, "trim_four", TAGS[:4], fresh=True)
    assert list(doc["plot"]["looks"]["ptref"]) == TAGS[:4]
    assert [r["tag"] for r in doc["quantities"]["ptref"]["points"]] == TAGS          # [quantities] keeps every value
    assert set(doc["plot"]["sets"]) == {"totality", "early"} and doc["plot"]["draw"] == ["totality", "early"]
    assert notes == ["plot: late in draw select(s) none of this Run's points: left out"]


def test_a_fifth_value_gains_its_look_a_hand_edit_stays_and_nothing_changed_says_nothing(scratch):
    target, _, _ = written(scratch, "trim_kept", TAGS[:4], fresh=True)
    text = target.read_text(encoding="utf-8")
    edited = text.replace(f'{TAGS[0]} = "{LOOKS[TAGS[0]]}"', f'{TAGS[0]} = "#ff0000"')
    assert edited != text
    target.write_text(edited, encoding="utf-8")
    _, doc, notes = written(scratch, "trim_kept", TAGS[:5])
    assert doc["plot"]["looks"]["ptref"][TAGS[0]] == "#ff0000"                     # the user's look is never changed
    assert doc["plot"]["looks"]["ptref"][TAGS[4]] == LOOKS[TAGS[4]]
    assert "plot: 1 new value(s) take their look from the config: pt34" in notes
    target.write_text(target.read_text(encoding="utf-8").replace('"#ff0000"', f'"{LOOKS[TAGS[0]]}"'), encoding="utf-8")
    _, _, notes = written(scratch, "trim_kept", TAGS[:5])
    assert not [n for n in notes if "differs" in n]                                # trimmed against trimmed


def test_only_import_used_false_writes_the_config_s_whole_plot(scratch):
    _, doc, notes = written(scratch, "trim_whole", TAGS[:4], fresh=True, only_import_used=False)
    assert list(doc["plot"]["looks"]["ptref"]) == TAGS
    assert set(doc["plot"]["sets"]) == {"totality", "late", "early"} and notes == []



def test_a_document_s_sets_check_with_a_fixed_quantity_it_keeps_no_table_for(scratch):
    """A combined Run's document keeps no [quantities] table for a quantity fixed in its own table (a merged point's
    choice is its varied quantities alone), yet names it in [axes].fixed: its own sets are checked all the same, not a
    KeyError (static_values over a drawing)."""
    from plots import plot_checks
    data = raw(quantities__ptref=EIGHT, errand__cfgs__one__sweeps={"ptref": TAGS[:2]}, errand__name="trim_fixed",
               quantities__beam={"values": [2212], "tags": ["p"], "fixed": "p", "key": {"pythia": "Beams:idA"}},
               plot={"sets": [{"name": "late", "curves": {"ptref": ["pt28"]}}], "draw": ["totality", "late"]})
    errand = parse(data, scratch)
    conf = errand.pick(None)
    master = quantities.load_master(errand.assignment, errand.master_toml)
    plans = [tools.plan_point(errand, conf, point, master) for point in sweep.points(errand, conf)]
    for plan in plans:
        plan.identity = identity.identity(plan)
    plotdoc.path_of(plans[0].folders.results).unlink(missing_ok=True)
    target, _ = plotdoc.write(errand, conf, plans)
    text = target.read_text(encoding="utf-8")
    table = re.search(r"\n\[quantities\.beam\]\n.*?(?=\n\[)", text, re.S)
    target.write_text(text.replace(table.group(0), ""), encoding="utf-8")         # as a combined Run's document
    doc = tomllib.loads(target.read_text(encoding="utf-8"))
    assert doc["axes"]["fixed"]["beam"] and "beam" not in doc["quantities"]
    drawn, configuration, _ = plotdoc.load(target)
    plot_checks.check_figures(drawn, configuration)


BEAM = {"values": [2212, 11], "tags": ["p", "e"], "fixed": "p", "key": {"pythia": "Beams:idA"}}


def merged(scratch, **changes):
    """A Run's document for merged points of two shards, `beam` fixed: the shards take it, the merge does not read it."""
    from core.errand.quantities import load_master
    from core.tools.planning import _planned_points
    data = raw(quantities__ptref=EIGHT, quantities__beam=BEAM, errand__name="trim_merged", errand__event_count=4,
               errand__cfgs__one__shards=2, errand__cfgs__one__sweeps={"ptref": TAGS[:2]},
               plot={"sets": [{"name": "protons", "where": {"beam": "p"}, "curves": {"ptref": "all"}},
                              {"name": "electrons", "where": {"beam": "e"}, "curves": {"ptref": "all"}}],
                     "draw": ["protons"], **changes})
    errand = parse(data, scratch)
    conf = errand.pick(None)
    points = sweep.points(errand, conf)
    _, plans = _planned_points(errand, conf, load_master(errand.assignment, errand.master_toml), points,
                               tools.units(errand, conf, points))
    assert plans[0].shards and "beam" not in plans[0].values
    plotdoc.path_of(plans[0].folders.results).unlink(missing_ok=True)
    target, notes = plotdoc.write(errand, conf, plans)
    return target, tomllib.loads(target.read_text(encoding="utf-8")), notes


def test_a_set_naming_a_fixed_quantity_of_a_merged_point_is_kept(scratch):
    target, doc, notes = merged(scratch)
    assert set(doc["plot"]["sets"]) == {"totality", "protons"} and doc["plot"]["draw"] == ["protons"] and notes == []
    assert {m["values"]["beam"] for m in doc["members"].values()} == {"p"}
    assert [r["tag"] for r in doc["quantities"]["beam"]["points"]] == ["p", "e"]
    plotdoc.load(target)                                                            # read back as it is


def test_a_draw_whose_every_set_selects_nothing_is_kept_and_said(scratch):
    _, doc, notes = merged(scratch, draw=["electrons"])
    assert doc["plot"]["draw"] == ["electrons"] and "electrons" in doc["plot"]["sets"]
    assert notes == ["plot: draw's electrons select(s) none of this Run's points: nothing is drawn"]


def test_a_style_kept_on_a_written_document_keeps_the_sets_its_points_match(scratch):
    """A document read back names its members' values by tag, where a plan's are indices."""
    target, doc, _ = written(scratch, "trim_style", TAGS[:4], fresh=True)
    assert all(isinstance(m["values"]["ptref"], str) for m in doc["members"].values())
    left = plotdoc.write_chosen(target, {"looks": {"ptref": dict(LOOKS)}, "draw": ["early", "late"], "sets": {
        "early": {"curves": {"ptref": "pt2*"}}, "late": {"curves": {"ptref": ["pt38", "pt40"]}}}}, {})
    plot = tomllib.loads(target.read_text(encoding="utf-8"))["plot"]
    assert list(plot["looks"]["ptref"]) == TAGS[:4]
    assert set(plot["sets"]) == {"early"} and plot["draw"] == ["early"] and left == ["late"]


def test_nothing_to_draw_says_why_and_the_plan_lists_no_page_that_is_not_drawn(scratch, monkeypatch):
    from plots import plot
    target, _, _ = merged(scratch, draw=["electrons"])
    drawn, configuration, members = plotdoc.load(target)
    said = []
    plot.listed(drawn, configuration, members, said.append)
    assert said[-1] == "plot: no complete point has a YODA product to draw"          # none has run
    monkeypatch.setattr(plot, "drawable", lambda plans: (list(plans), []))
    monkeypatch.setattr(plot, "pages", lambda *a, **k: [])
    plot.listed(drawn, configuration, members, said.append)
    assert said[-1] == "plot: nothing to draw: electrons select(s) none of the 2 complete point(s)"
    drawn.plot["draw"] = []
    plot.listed(drawn, configuration, members, said.append)
    assert said[-1] == "plot: nothing to draw: [plot].draw names no set"
    lines = plot.plan_lines(drawn, configuration, members)
    assert "nothing to draw: [plot].draw names no set" in lines and not any(line.startswith("no sets:") for line in lines)
