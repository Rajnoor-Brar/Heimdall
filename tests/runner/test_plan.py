"""Planning one point: cards, argv, the connection rules (C6), consumers (C7/C8) and the
the context file (doc:connections) that replaced standard-configuration exports (V21, C13)."""

from __future__ import annotations

from pathlib import Path

import pytest

from runner.request import RunRequest
from runner import session_plan
from runner.errors import HeimdallError

from helpers import plan, raw

from support import apps  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
CUSTOM = {"tool": "exec", "executable": "/bin/true"}


def test_the_pythia_card_has_builtins_quantities_and_seeds(scratch):
    _, _, p = plan(raw(static={"pdf": "MSTW08lo"}), scratch)
    card = p.writes[p.rendered["pythia"].card_point]
    assert "Main:numberOfEvents = 10\nParallelism:numThreads = 1\n" in card
    assert "PDF:pSet = LHAPDF6:MSTW2008lo68cl" in card
    assert "Random:setSeed = on\nRandom:seed = 12345" in card
    assert "Parallelism:seeds" not in card                 # one thread: Random:seed alone


def test_several_threads_get_one_seed_each(scratch):
    _, _, p = plan(raw(errand__threads=3), scratch)
    card = p.writes[p.rendered["pythia"].card_point]
    assert "Random:seed = 12345" in card and "Parallelism:seeds = {12345,12346,12347}" in card


def test_rivet_argv_writes_partial_then_reads_the_fifo(scratch):
    _, _, p = plan(raw(), scratch)
    argv = p.rendered["rivet"].argv
    assert argv[1:3] == ["-o", str(p.res / "jets.partial.yoda")]
    assert argv[3:5] == ["-a", "photo_eic"] and argv[-1] == str(p.out / "events.hepmc")
    assert p.rendered["rivet"].count_check[1] == p.out / "events.hepmc.json"


def test_an_analysis_option_quantity_reaches_rivet(scratch):
    data = raw(errand__cfgs__one__sweeps=["radius"],
               quantities__radius={"target": "rivet/photo_eic", "key": "R", "values": [0.4, 0.7], "tags": ["r04", "r07"]})
    _, _, p = plan(data, scratch, point=1)
    assert "photo_eic:R=0.7" in p.rendered["rivet"].argv
    assert p.point.name == "r07"



def test_an_inline_analysis_option_beats_the_tables_options(scratch):
    """Child over parent: `analyses = ["photo_eic:R=0.4"]` is the analysis's own value, and the table's
    `options` (for every analysis) give way to it; a quantity, the point's value, is last."""
    data = raw(tools__rivet__analyses=["photo_eic:R=0.4"], tools__rivet__options={"R": 1.0, "ETMIN": 6})
    _, _, p = plan(data, scratch)
    assert "photo_eic:ETMIN=6:R=0.4" in p.rendered["rivet"].argv
    data["errand"]["cfgs"]["one"]["sweeps"] = ["radius"]
    data["quantities"]["radius"] = {"target": "rivet/photo_eic", "key": "R", "values": [0.7], "tags": ["r07"]}
    _, _, p = plan(data, scratch)
    assert "photo_eic:ETMIN=6:R=0.7" in p.rendered["rivet"].argv

def test_rivet_flags_go_before_the_analyses_and_into_the_identity_only_when_given(scratch):
    _, _, bare = plan(raw(), scratch)
    _, _, p = plan(raw(tools__rivet__flags=["--ignore-beams", "--skip-weights"]), scratch)
    argv = p.rendered["rivet"].argv
    assert argv[3:7] == ["--ignore-beams", "--skip-weights", "-a", "photo_eic"]
    assert bare.rendered["rivet"].argv[3:5] == ["-a", "photo_eic"]          # none given: the argv, so the identity, as before
    assert "--ignore-beams" in p.rendered["rivet"].identity_parts["argv"]


@pytest.mark.parametrize("flag", ["-o", "-ojets.yoda", "--histo-file=x.yoda", "-a", "--analysis", "-n", "-n100", "--nevts=5"])
def test_a_rivet_flag_the_runner_sets_itself_is_refused(scratch, flag):
    with pytest.raises(HeimdallError, match="which the runner sets itself"):
        plan(raw(tools__rivet__flags=[flag]), scratch)


def test_rivet_flags_are_a_list_of_strings(scratch):
    with pytest.raises(HeimdallError, match="list of strings"):
        plan(raw(tools__rivet__flags=["--ignore-beams", 3]), scratch)

# ── C6: connections ────────────────────────────────────────────────────────────────────────────

def test_c6_a_fifo_into_a_non_streamable_tool_is_refused(scratch):
    data = raw(tools__rivet=None, errand__cfgs__one__tools=[["pythia", "slow"]],
               tools__slow={**CUSTOM, "input": "events.hepmc", "streamable": False})
    with pytest.raises(HeimdallError, match="cannot read a FIFO"):
        plan(data, scratch)


def test_c6_a_fifo_has_one_reader(scratch):
    data = raw(errand__cfgs__one__tools=[["pythia", "rivet", "second"]],
               tools__second={**CUSTOM, "input": "events.hepmc"})
    with pytest.raises(HeimdallError, match="2 readers") as caught:
        plan(data, scratch)
    assert "fan out" in caught.value.hint


def test_c6_an_input_needs_a_writer(scratch):
    with pytest.raises(HeimdallError, match="which nothing writes and does not exist"):
        plan(raw(errand__cfgs__one__tools=[["rivet"]]), scratch)


def test_c6_an_output_has_one_writer(scratch):
    data = raw(errand__cfgs__one__tools=[["pythia", "rivet"], "again"],
               tools__again={**CUSTOM, "output_file": "jets.yoda"})
    with pytest.raises(HeimdallError, match="written by both"):
        plan(data, scratch)


def test_fan_out_gives_each_reader_its_own_fifo(scratch):
    data = raw(prelim={"fifo": ["a.hepmc", "b.hepmc"]}, errand__cfgs__one__tools=[["pythia", "rivet", "other"]],
               tools__pythia__output_file=["a.hepmc", "b.hepmc"], tools__rivet__input="a.hepmc",
               tools__other={**CUSTOM, "input": "b.hepmc", "streamable": True})
    _, _, p = plan(data, scratch)
    assert p.rendered["pythia"].argv[1] == f"{p.out / 'a.hepmc'},{p.out / 'b.hepmc'}"


# ── C7, C8: consumers ──────────────────────────────────────────────────────────────────────────

def test_c7_a_quantity_nobody_consumes_is_refused(scratch):
    data = raw(errand__cfgs__one__sweeps=["nothing"], quantities__nothing={"values": [1, 2], "tags": ["a", "b"]})
    with pytest.raises(HeimdallError, match="no tool in this chain consumes it"):
        plan(data, scratch)


def test_c8_two_sources_for_one_key_are_refused(scratch):
    data = raw(static={"pdf": "MSTW08lo", "alias": "x"},
               quantities__alias={"values": ["x"], "key": {"pythia": "PDF:pSet"}})
    with pytest.raises(HeimdallError, match="set by both"):
        plan(data, scratch)


# ── V21, C13: standard configurations for custom tools ─────────────────────────────────────────

def context_of(p) -> dict:
    import tomllib
    return tomllib.loads(p.writes[p.out / "context.toml"])["tools"]


def test_the_context_file_gives_every_tool_its_card_and_config(scratch):
    """doc:connections: one file per point, the chain's tools in it; reached by $HEIMDALL_CONTEXT or {context}."""
    data = raw(errand__cfgs__one__tools=[["pythia", "rivet"], "probe"],
               tools__probe={**CUSTOM, "config": {"model": "gauss"}, "arguments": ["{context}", "{context:pythia.card}"]})
    _, _, p = plan(data, scratch)
    tools_ = context_of(p)
    pythia = p.rendered["pythia"]
    assert set(tools_) == {"pythia", "rivet", "probe"} and tools_["pythia"]["tool"] == "pythia"
    assert tools_["pythia"]["card"] == str(pythia.card_combined)
    assert tools_["pythia"]["card_parts"] == [str(x) for x in pythia.card_base] + [str(pythia.card_point)]
    assert pythia.argv[2:] == [tools_["pythia"]["card"]]               # App_Pythia reads the final config alone
    assert tools_["rivet"]["analyses"] == ["photo_eic"] and tools_["rivet"]["plugin_path"].endswith("build/Rivet")
    assert tools_["probe"]["config"] == str(p.rendered["probe"].config_path)
    assert p.rendered["probe"].argv[-2:] == [str(p.out / "context.toml"), str(pythia.card_combined)]
    import tomllib
    assert "standard" not in tomllib.loads(p.writes[p.rendered["probe"].config_path])


def test_generate_cards_renders_a_tool_without_running_it(scratch):
    data = raw(errand__cfgs__one__tools=["probe"], errand__cfgs__one__generate_cards=["pythia"], prelim={},
               static={"pdf": "MSTW08lo"}, tools__probe=dict(CUSTOM))
    _, _, p = plan(data, scratch)
    assert [s.tag for g in p.groups for s in g] == ["probe"]
    assert "PDF:pSet = LHAPDF6:MSTW2008lo68cl" in p.writes[p.rendered["pythia"].card_point]   # C7 passes into its card
    assert "Random:seed = 12345" in p.writes[p.rendered["pythia"].card_combined]
    assert set(context_of(p)) == {"probe", "pythia"} and "rivet" not in p.rendered         # unused: no card


def test_a_product_is_asked_for_by_tag_and_name(scratch):
    data = raw(errand__cfgs__one__tools=[["pythia", "rivet"], "probe"],
               errand__cfgs__one__generate_cards=["pythia:run"], tools__probe=dict(CUSTOM))
    with pytest.raises(HeimdallError, match="pythia makes no product 'run'") as caught:
        plan(data, scratch)
    assert '"pythia" alone' in caught.value.hint
    data = raw(errand__cfgs__one__tools=[["pythia", "rivet"]], errand__cfgs__one__generate_cards=["nope"])
    with pytest.raises(HeimdallError, match="generate_cards names 'nope'"):
        plan(data, scratch)


def test_a_custom_tool_gets_its_config_and_consumed_quantities(scratch):
    data = raw(errand__cfgs__one__tools=[["pythia", "rivet"], "fit"], static={"pdf": "MSTW08lo"},
               tools__fit={**CUSTOM, "consumes": ["pdf"], "config": {"model": "gauss"}, "arguments": ["{res}/fit.json"]})
    _, _, p = plan(data, scratch)
    import tomllib
    written = tomllib.loads(p.writes[p.rendered["fit"].config_path])
    assert written == {"model": "gauss", "quantities": {"pdf": "LHAPDF6:MSTW2008lo68cl"}}
    assert p.rendered["fit"].argv[-1] == f"{p.res}/fit.json"


# ── V54: an executable is built, or asked for on PATH by name ─────────────────────────────────

def test_a_bare_executable_must_be_built_and_never_falls_back_to_path(scratch):
    data = raw(errand__cfgs__one__tools=[["pythia", "rivet"], "probe"], tools__probe={"tool": "exec", "executable": "true"})
    with pytest.raises(HeimdallError, match="is not built") as caught:
        plan(data, scratch)
    assert 'path:true' in caught.value.hint


def test_path_prefix_takes_the_command_from_path(scratch):
    data = raw(errand__cfgs__one__tools=[["pythia", "rivet"], "probe"], tools__probe={"tool": "exec", "executable": "path:true"})
    _, _, p = plan(data, scratch)
    assert p.rendered["probe"].exe.name == "true" and p.rendered["probe"].exe.is_absolute()
    data["tools"]["probe"]["executable"] = "path:no-such-command-here"
    with pytest.raises(HeimdallError, match="is not a command on PATH"):
        plan(data, scratch)


def test_the_combined_card_holds_each_key_once(scratch):
    """V54, V59: the card on disk is the final config: the base's settings and the point's merged, each key
    once (a base value the point sets is replaced, and the sidecar says so), and no comments."""
    import json
    from runner import tools_argv
    _, _, p = plan(raw(), scratch)
    step = p.rendered["pythia"]
    combined = p.writes[step.card_combined].splitlines()
    assert not any(line.lstrip().startswith("!") for line in combined)
    parse = tools_argv.card_parser(step.folder)
    keys = [parsed[0] for parsed in map(parse, combined) if parsed]
    assert len(keys) == len(set(keys))                                         # every key once
    assert "main:numberofevents" in keys and not any(" ! " in l for l in combined if not l.startswith("!"))
    settings = json.loads(p.writes[step.card_combined.with_suffix(".json")])
    assert settings["Main:numberOfEvents"] == {"value": "10", "from": "built-in events"}
    assert settings["PhaseSpace:pTHatMin"]["from"].startswith("ep.cmnd:")
    card = step.card_base[0].read_text(encoding="utf-8")                 # a setting line, not a comment's mention
    assert any("which the runner sets" in note for note in p.notes) is any(
        line.startswith("Random:seed") for line in card.splitlines())


def test_repeatable_commands_are_kept_every_time(scratch):
    base = scratch / "b.cmnd"
    base.write_text("23:onMode = off\n23:onIfMatch = 11 -11\n23:onIfMatch = 13 -13\nPDF:pSet = 13\n", encoding="utf-8")
    data = raw(tools__pythia__baseconfig=str(base), tools__pythia__settings={"23:onIfMatch": "15 -15", "PDF:pSet": 8})
    _, _, p = plan(data, scratch)
    card = p.writes[p.rendered["pythia"].card_combined]
    assert card.count("23:onIfMatch") == 3 and card.count("PDF:pSet") == 1 and "PDF:pSet = 8" in card


def test_settings_reach_the_card_and_a_second_source_is_refused(scratch):
    _, _, p = plan(raw(tools__pythia__settings={"HeavyIon:mode": 1}), scratch)
    assert "HeavyIon:mode = 1" in p.writes[p.rendered["pythia"].card_point]
    data = raw(tools__pythia__settings={"PDF:pSet": 8}, errand__cfgs__one__sweeps=["pdf"])
    with pytest.raises(HeimdallError, match="set by both"):
        plan(data, scratch)
    with pytest.raises(HeimdallError, match="no card for settings"):
        plan(raw(tools__rivet__settings={"x": 1}), scratch)


def test_a_tcl_comment_line_inside_braces_is_kept():
    from runner import cards, tools_folders
    text = "# top\nset ExecutionPath {\n  A\n#  B\n}\n\n# end\nset X 1  # not a comment in Tcl\n"
    rules = tools_folders.folders()["delphes"].spec["card"]
    assert [line for _, line in cards.cleaned(text, rules)] == ["set ExecutionPath {", "  A", "#  B", "}",
                                                                "set X 1  # not a comment in Tcl"]


@pytest.mark.skipif(not (apps() / "App_PythiaCheck.exe").exists(), reason="heimdall utils build --framework")
def test_pythia_reads_the_card_and_a_rejected_line_names_its_source(scratch, monkeypatch):
    """V59: [checks] card. Pythia's own reader, so a nucleus or an id:new particle needs no list of ours."""
    from runner import tools, tools_check
    monkeypatch.setenv("HEIMDALL_RECORDS", str(scratch / "records"))
    monkeypatch.setenv("HEIMDALL_CACHE", str(scratch / "cache"))
    _, _, good = plan(raw(tools__pythia__settings={"9999999:new": "x void 1 0 0 1.0", "9999999:m0": 2.0,
                                                    "HeavyIon:mode": 1}), scratch)
    tools_check.check_cards(good)                                                 # no error: every line read
    _, _, bad = plan(raw(tools__pythia__settings={"PDF:pSett": 13}), scratch)
    with pytest.raises(HeimdallError, match=r"rejects 1 line.*'PDF:pSett = 13' \(\[tools.pythia\].settings\)"):
        tools_check.check_cards(bad)
    assert not list((scratch / "cache").glob("*/checks/pythia/*.json"))   # V149: on disk only when kept
    from runner import paths
    tools_check._CHECKED.clear()
    paths.ask_keep(["cache"])
    tools_check.check_cards(good)
    assert list((scratch / "cache").glob("*/checks/pythia/*.json"))    # kept: cached by the card's text


def test_a_tables_own_filters_file_replaces_the_folders(scratch, monkeypatch):
    """V61: filters = "<file>" (configs/<P>/…, ./… from the repo) in place of status = "filters:<file>"."""
    rules = scratch / "mine.toml"
    rules.write_text('[[rule]]\nmatch = "^Done"\nemit = "phase"\n', encoding="utf-8")
    _, _, p = plan(raw(tools__rivet__filters=str(rules)), scratch)
    assert p.rendered["rivet"].status == "filters" and p.rendered["rivet"].filters == [{"match": "^Done", "emit": "phase"}]
    with pytest.raises(HeimdallError, match="status must be one of"):
        plan(raw(tools__rivet__status="filters:mine.toml"), scratch)


def test_rivet_gives_the_pages_its_options_with_the_info_defaults(scratch):
    """V66: {opt:NAME} is the option at the point, given or the .info's "(default X)"."""
    data = raw(tools__rivet__options={"ETMIN": 17})
    _, _, p = plan(data, scratch)
    texts = p.rendered["rivet"].texts
    assert texts["opt:ETMIN"] == texts["opt:photo_eic:ETMIN"] == "17"
    assert texts["opt:ETMIN2"] == "10.0" and texts["opt:Q2MAX"] == "1.0"     # photo_eic.info's defaults


GRID = """
[quantities.pt0ref]
to     = { pythia = "MultipartonInteractions:pT0Ref" }
fixed  = "pt30"
points = [{ tag = "pt30", value = 3.0 }, { tag = "pt32", value = 3.2 }]

[cfgs.grid]
points = { pdf = "all", pt0ref = "all" }
"""


def _grid(scratch, text: str):
    from test_errand_file import V3, written
    path = written(scratch, V3.replace('name    = "pair"', 'name    = "grid"') + text, "grid.toml")
    return session_plan.build_plans(RunRequest(config=path), "grid")


@pytest.mark.skipif(not (apps() / "App_PythiaCheck.exe").exists(), reason="heimdall utils build --framework")
def test_cards_are_checked_for_a_covering_set_in_configuration_and_a_bad_value_is_refused_there(scratch, monkeypatch):
    """Every value of every swept quantity is in some covering point, so a line one value writes is read there; the
    other points are marked for their start."""
    from runner import tools, tools_check
    monkeypatch.setenv("HEIMDALL_RECORDS", str(scratch / "records"))
    monkeypatch.setenv("HEIMDALL_CACHE", str(scratch / "cache"))
    planned = _grid(scratch, GRID)
    covering = tools_check.covering_points(planned.every)
    assert len(planned.every) == 4 and [p.point.index for p in covering] == [1, 4]
    assert [p.card_checked for p in planned.every] == [True, False, False, True]
    calls = []
    real = tools_check.check_cards
    monkeypatch.setattr(tools_check, "check_cards", lambda plan: calls.append(plan.point.name) or real(plan))
    with pytest.raises(HeimdallError, match=r"rejects 1 line.*MultipartonInteractions:pT0Ref = x"):
        _grid(scratch, GRID.replace("value = 3.2", 'value = "x"'))
    assert len(calls) <= 2                                                     # configuration reads two cards, not four


@pytest.mark.skipif(not (apps() / "App_PythiaCheck.exe").exists(), reason="heimdall utils build --framework")
def test_a_worker_plans_its_run_as_configured_reading_each_points_checks_and_marking_a_changed_one(scratch, monkeypatch):
    """Execution plans into the Run configuration chose (`into`): no card read, each point's card_checked as its
    point.toml says, and a point whose identity is not the recorded one marked, not run."""
    import tomllib
    from runner import record_snapshot, tools, tools_check
    from test_errand_file import V3, written
    monkeypatch.setenv("HEIMDALL_RECORDS", str(scratch / "records"))
    monkeypatch.setenv("HEIMDALL_CACHE", str(scratch / "cache"))
    planned = _grid(scratch, GRID)
    record_snapshot.write_snapshot(planned.errand, planned.configuration, planned.every)
    run = planned.every[0].folders.record
    given = run / "config" / planned.every[1].point.name / record_snapshot.POINT
    assert tomllib.loads(given.read_text(encoding="utf-8"))["card_checked"] is False
    given.write_text(given.read_text(encoding="utf-8").replace(planned.every[1].identity, "0" * 64), encoding="utf-8")
    monkeypatch.setattr(tools_check, "check_cards", lambda plan: pytest.fail("a card read in execution's plan"))
    path = written(scratch, V3.replace('name    = "pair"', 'name    = "grid"') + GRID, "grid.toml")
    again = session_plan.build_plans(RunRequest(config=path, into=run), "grid")
    assert [p.card_checked for p in again.every] == [True, False, False, True]
    assert [bool(p.changed) for p in again.every] == [False, True, False, False]
    assert again.every[1].changed.startswith("inputs changed since configuration: heimdall run ")
    assert again.configuration.serial == planned.configuration.serial


def test_plot_plan_names_a_sets_derived_axes_and_their_sources_once():
    from runner import plot, plotdoc
    from test_derived_axes import a_document
    grid = [{"tag": "18x275", "value": [275, 18]}, {"tag": "18x100", "value": [100, 18]},
            {"tag": "5x275", "value": [275, 5]}, {"tag": "5x100", "value": [100, 5]}]
    derived = {"beam_p": {"from": "energies", "part": 0, "tag": "p{}", "label": "E_p = {}"},
               "beam_e": {"from": "energies", "part": 1, "tag": "e{}", "label": "E_e = {}"}}
    sets = {"by_beam": {"where": {"pdf": "MSTW08lo"}, "pages": [{"beam_e": "all"}, {"beam_p": "all"}]}}
    target = a_document(derived, energies=grid, bare=False, plot={"sets": sets, "draw": ["by_beam"]}, yodas=True)
    doc, configuration, members = plotdoc.load(target)
    lines = plot.plan_lines(doc, configuration, members)
    head = next((line for line in lines if line.startswith("set by_beam")), str(lines))     # all of them, when it is not
    assert head.startswith("set by_beam ([plot]): 4 batch(es), 8 curve(s), from [plot.derived] beam_e (energies, part 1) "
                           "and beam_p (energies, part 0)")
    assert "  by_beam/e18: 2 curve(s): E_p = 100; E_p = 275" in lines      # a list of pages: curves by value
    assert "  by_beam/p100: 2 curve(s): E_e = 5; E_e = 18" in lines


def test_a_plot_plan_reads_each_style_file_once(monkeypatch, capsys):
    """`heimdall plot --plan` of a Run parses base.toml (and each house style.toml) once, however often it asks."""
    import tomllib
    from runner import cli, plot_style
    from runner.paths import heimdall_root
    from test_derived_axes import a_document
    target = a_document({}, energies=[{"tag": "a", "value": [275, 18]}, {"tag": "b", "value": [100, 18]}], bare=False,
                        yodas=True)
    plot_style._parsed_style.cache_clear()
    parsed, loads = [], tomllib.loads
    monkeypatch.setattr(plot_style.tomllib, "loads", lambda text, **k: parsed.append(text) or loads(text, **k))
    asked = []
    real = plot_style.base_style
    monkeypatch.setattr(plot_style, "base_style", lambda: asked.append(1) or real())
    cli._main(["plot", str(target.parent), "--plan"])
    capsys.readouterr()
    text = (heimdall_root() / "framework" / "plot" / "style" / "base.toml").read_text(encoding="utf-8")
    assert len(asked) > 1 and parsed.count(text) == 1, (len(asked), parsed.count(text))


def test_plan_states_what_the_run_will_write(scratch, capsys):
    from types import SimpleNamespace
    from runner import record
    configuration = SimpleNamespace(events=1_000_000, threads=1)
    assert session_plan.writes_line(10_000, configuration, set()) == "records and logs: about 400.0 MB in 150,000 files"
    line = session_plan.writes_line(10_000, configuration, {"journal", "logs"})
    assert line.endswith(", and each tool's whole output; the journal: about 20.4 GB for a Pythia chain")
    assert record.RECORD_BYTES == 40_000 and record.RECORD_FILES == 15
    from helpers import plans_of
    errand, conf, _, plans = plans_of("Demo/jets", "pdf")
    session_plan.print_plan(errand, conf, plans)
    assert session_plan.writes_line(len(plans), conf, set()) in capsys.readouterr().out.splitlines()
