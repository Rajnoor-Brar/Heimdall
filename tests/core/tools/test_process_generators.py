"""P4 S3 at plan time: Whizard and MadGraph cards, the @generator chain and its C7 rule, and two
plot-stage fixes the new tools exposed. render.py is exercised with the runner's Override (L26)."""

from __future__ import annotations

import shutil

import pytest

from core.primitives import hepfiles
from core.errand import quantities
from core.errand import sweep
from core.tools import tools
from core.tools import tools_folders
from core.primitives.errors import HeimdallError
from core.errand.quantities import Override

from helpers import parse, plans, raw, render_context


# ── Whizard (L13) ─────────────────────────────────────────────────────────────────────────────

WHIZARD_BASE = "# heimdall: beam_structure = pdf_builtin, epa\nmodel = SM\nintegrate (x)\nsimulate (x)\n"


@pytest.mark.skipif(not shutil.which("whizard"), reason="gjallarhorn: whizard (its model file names the beams)")
def test_whizard_card_sets_everything_then_holds_the_base_without_its_comments():
    """SINDARIN runs in order: the point's settings first (sorted by the runner), then the base inlined, comments gone.
    The beam structure is the base's directive, read by the runner (`[card] directives`) before the comments go."""
    from core.tools import cards
    folder = tools_folders.folders()["whizard"]
    plugin = folder.plugin
    directives = {name: value for name, (value, _) in cards.directives(WHIZARD_BASE, folder.spec["card"], "ep.sin").items()}
    text = plugin.card([WHIZARD_BASE], [Override("beams", [2212, -11], "q"), Override("beams_momentum", [275, 18], "q"),
                                        Override("n_events", 100, "built-in")],
                       render_context("whizard", tag="whizard", output="/p/events.hepmc", base_paths=["/c/ep.sin"],
                                      rules=folder.spec["card"], directives=directives))
    lines = text.splitlines()
    assert "beams = p, E1 => pdf_builtin, epa" in lines
    assert "beams_momentum = 275.0 GeV, 18.0 GeV" in lines
    assert lines.index("seed = {seed}") < lines.index("model = SM") and lines[-1] == "simulate (x)"
    assert '$sample = "/p/events"' in lines                     # Whizard appends .hepmc itself
    assert not any("#" in line or "include(" in line for line in lines)
    integration = plugin.prepare_card(lines, [WHIZARD_BASE], {})
    assert "n_events" not in integration and "$sample" not in integration and "integrate (x)" in integration


def test_whizard_refuses_a_base_that_sets_what_the_plan_owns():
    plugin = tools_folders.folders()["whizard"].plugin
    with pytest.raises(HeimdallError, match="n_events"):
        plugin.card([WHIZARD_BASE + "n_events = 5\n"], [], render_context("whizard", tag="whizard", base_paths=["/b"]))


def test_whizard_refuses_a_base_that_sets_what_a_quantity_sets_too():
    """Whizard runs the base last, so its value would replace the point's without a word."""
    plugin = tools_folders.folders()["whizard"].plugin
    base = WHIZARD_BASE + "# mW = 1\n?alphas_is_fixed = false\nmW = 80.4\n"
    context = render_context("whizard", tag="whizard", base_paths=["/c/ep.sin"], base_names=["ep.sin"])
    with pytest.raises(HeimdallError, match=r"the base card sets mW, which \[quantities.mw\] = hi sets too") as caught:
        plugin.card([base], [Override("MW", 81.0, "[quantities.mw] = hi")], context)
    assert caught.value.where == "ep.sin:7" and "take it out of the base card" in caught.value.hint
    assert "alphas_is_fixed = 1" in plugin.card([base], [Override("alphas_is_fixed", 1, "q")], context)      # `?` is another name


@pytest.mark.parametrize("line", ["mZ = 91.2  mW = 80.4", "if true then mW = 80.4 endif", "scan mW = (80.4) { show(mW) }"])
def test_whizard_refuses_what_a_quantity_sets_wherever_the_base_sets_it(line):
    """SINDARIN takes several commands on a line (each run against Whizard 3.2.0: it read 80.4, not the point's 81)."""
    plugin = tools_folders.folders()["whizard"].plugin
    context = render_context("whizard", tag="whizard", base_paths=["/c/ep.sin"], base_names=["ep.sin"])
    with pytest.raises(HeimdallError, match="the base card sets mW, which") as caught:
        plugin.card([WHIZARD_BASE + line + "\n"], [Override("mW", 81.0, "[quantities.mw] = hi")], context)
    assert caught.value.where == "ep.sin:5"


def test_whizard_refuses_what_the_plan_owns_second_on_a_line_too():
    context = render_context("whizard", tag="whizard", base_paths=["/c/ep.sin"], base_names=["ep.sin"])
    with pytest.raises(HeimdallError, match="sets n_events, which the plan owns"):
        tools_folders.folders()["whizard"].plugin.card([WHIZARD_BASE + "mZ = 91.2 n_events = 5\n"], [], context)


@pytest.mark.parametrize("line", ['$title = "mW = 80.4"', "mZ = 91.2  # mW = 80.4", "mZ = 91.2  ! mW = 80.4", "if mW == 80.4 then mZ = 91.2 endif"])
def test_what_only_looks_like_an_assignment_in_a_whizard_base_is_read(line):
    plugin = tools_folders.folders()["whizard"].plugin
    context = render_context("whizard", tag="whizard", base_paths=["/c/ep.sin"], base_names=["ep.sin"])
    assert "mW = 81.0" in plugin.card([WHIZARD_BASE + line + "\n"], [Override("mW", 81.0, "[quantities.mw] = hi")], context)


# ── MadGraph (L14) ────────────────────────────────────────────────────────────────────────────

PROC = "import model sm\ngenerate p e- > e- j\n"


def test_madgraph_launch_script_and_proc_card():
    plugin = tools_folders.folders()["madgraph"].plugin
    launch = plugin.card([PROC], [Override("beams", [2212, 11], "q"), Override("ebeam1", 275, "q"),
                                  Override("nevents", 1000, "built-in")], render_context("madgraph", tag="madgraph")).splitlines()
    assert launch[:2] == ["set automatic_html_opening False", "launch {prepared}/process -n r{seed}"]
    assert {"set lpp1 1", "set lpp2 0", "set ebeam1 275", "set nevents 1000", "set iseed {seed}"} <= set(launch)
    proc = plugin.prepare_card(launch, [PROC], {"prepared": "/cache/k"}).splitlines()
    assert proc[0] == "set automatic_html_opening False" and proc[-1] == "output /cache/k/process -f"
    with pytest.raises(HeimdallError, match="own `output` line"):
        plugin.card([PROC + "output here\n"], [], render_context("madgraph", tag="madgraph"))


@pytest.mark.skipif(not shutil.which("mg5_aMC"), reason="gjallarhorn: mg5_aMC")
def test_madgraph_is_built_once_per_proc_card_and_showered_from_a_file():
    few, many = plans("Demo/madgraph", sets=["errand.events=10"]), plans("Demo/madgraph")
    mg = few[0].rendered["madgraph"]
    assert mg.prepare_dir == many[0].rendered["madgraph"].prepare_dir      # key = "base": the proc card only
    assert f"r{few[0].seed}" in mg.argv[-2] and mg.argv[-1] == str(few[0].interfaces["unweighted.lhe"].path)
    card = few[0].writes[few[0].rendered["shower"].card_combined]
    assert f"Beams:LHEF = {few[0].interfaces['unweighted.lhe'].path}" in card and "Beams:eCM" not in card
    assert "{prepared}" not in few[0].writes[mg.card_combined]


def test_a_pythia_card_without_an_input_has_no_lhef_line(scratch):
    from helpers import plan
    _, _, p = plan(raw(), scratch)
    assert "Beams:LHEF" not in p.writes[p.rendered["pythia"].card_combined]


# ── @generator (V19) and C7 ───────────────────────────────────────────────────────────────────

@pytest.mark.skipif(not (shutil.which("Herwig") and shutil.which("Sherpa")), reason="gjallarhorn: Herwig and Sherpa")
def test_each_point_runs_its_own_generator_and_takes_what_it_consumes():
    try:
        by = {p.point.name: p for p in plans("Generators/generators")}
    except HeimdallError as error:
        pytest.skip(error.message)                                    # Herwig's repository: heimdall build
    assert [s.tag for s in by["hw7"].groups[0]] == ["herwig", "spectra"]
    assert by["hw7"].consumers["beams"] == []                           # Herwig's snippet fixes its beams
    assert [m.tag for m in by["sh3"].consumers["beams"]] == ["sherpa"]
    assert "BEAM_ENERGIES: [6500.0, 6500.0]" in by["sh3"].writes[by["sh3"].rendered["sherpa"].card_combined]
    assert "Beams:eCM = 13000.0" in by["py8"].writes[by["py8"].rendered["pythia"].card_combined]


def test_an_at_chain_still_refuses_a_value_no_alternative_consumes(scratch):
    data = raw(errand__cfgs__one__tools=[["@gen", "rivet"]], errand__cfgs__one__sweeps=["gen"],
               quantities__gen={"values": ["pythia"], "tags": ["py"]},
               quantities__nothing={"values": [1], "key": {"herwig": "X"}}, static={"nothing": 1})
    errand = parse(data, scratch)
    conf = errand.pick(None)
    with pytest.raises(HeimdallError, match="no tool in this chain consumes"):
        tools.plan_point(errand, conf, sweep.points(errand, conf)[0], quantities.load_master(errand.assignment, errand.master_toml))


# ── the plot stage ────────────────────────────────────────────────────────────────────────────

def test_weight_variations_and_estimate_raws_are_not_pages_or_entries(scratch):
    yoda = scratch / "w.yoda"
    yoda.write_text("BEGIN YODA_ESTIMATE1D_V3 /A/x\nEND YODA_ESTIMATE1D_V3\n"
                    "BEGIN YODA_ESTIMATE1D_V3 /A/x[EXTRA__NTrials]\nEND YODA_ESTIMATE1D_V3\n"
                    "BEGIN YODA_HISTO1D_V3 /RAW/A/x\nEND YODA_HISTO1D_V3\n"
                    "BEGIN YODA_ESTIMATE1D_V3 /A/ratio\nEND YODA_ESTIMATE1D_V3\n"
                    "BEGIN YODA_ESTIMATE1D_V3 /RAW/A/ratio\nEND YODA_ESTIMATE1D_V3\n", encoding="utf-8")
    assert hepfiles.objects(yoda) == ["/A/x", "/A/ratio"]
    assert hepfiles.raw_twins(yoda) == {"/RAW/A/x"}
