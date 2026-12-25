"""The appended tools' final configs (pythia, herwig, delphes): what each tool reads, planned from the fixtures.
An expected card is tests/fixtures/expected_cards/<name>, read in review; it changes only with the rule it shows."""
from __future__ import annotations

import random
import shutil
from pathlib import Path

import pytest

from core.tools import cards
from core.primitives.errors import HeimdallError

from helpers import plan, plans, raw

EXPECTED = Path(__file__).resolve().parents[3] / "tests" / "fixtures" / "expected_cards"


def combined(p, tag: str) -> str:
    return p.writes[p.rendered[tag].card_combined]


def test_pythias_final_config_is_the_expected_one(scratch):
    _, _, p = plan(raw(), scratch)
    assert combined(p, "pythia") == (EXPECTED / "pythia_ep.cmnd").read_text(encoding="utf-8")


def test_pythias_final_config_has_no_comments_and_each_key_once(scratch):
    _, _, p = plan(raw(), scratch)
    lines = combined(p, "pythia").splitlines()
    keys = [cards.normal(line.split("=")[0]) for line in lines]
    assert all(" = " in line and "!" not in line for line in lines)
    assert len(keys) == len(set(keys))


def test_a_pythia_base_reordered_with_other_comments_makes_the_same_card(scratch):
    """One physics, one card: the base's settings in another order, other comments and spacing."""
    _, _, p = plan(raw(), scratch)
    base = p.rendered["pythia"].card_base[0]
    settings = [line for line in base.read_text(encoding="utf-8").splitlines()
                if line.strip() and line.lstrip()[0].isalnum()]
    random.Random(3).shuffle(settings)
    other = scratch / "shuffled.cmnd"
    other.write_text("! another header\n\n" + "\n".join(f"{s.split('!')[0].strip().replace(' = ', '=')}   ! a note"
                                                           for s in settings) + "\n", encoding="utf-8")
    _, _, q = plan(raw(tools__pythia__baseconfig=str(other)), scratch)
    assert combined(q, "pythia") == combined(p, "pythia")


def test_pythia_reads_the_final_config_so_a_renamed_base_is_the_same_identity(scratch):
    from core.tools import identity
    _, _, p = plan(raw(), scratch)
    step = p.rendered["pythia"]
    assert step.argv[-1] == str(step.card_combined) and not any(str(b) in step.argv for b in step.card_base)
    other = scratch / "renamed.cmnd"
    other.write_text(step.card_base[0].read_text(encoding="utf-8"), encoding="utf-8")
    _, _, q = plan(raw(tools__pythia__baseconfig=str(other)), scratch)
    assert identity.identity(q) == identity.identity(p)


def test_a_display_setting_changes_no_identity_and_no_seed_and_stays_in_the_card(scratch):
    """Pythia's [card] inert (doc:tool-contract): Next:numberShowEvent only prints; PhaseSpace:pTHatMin is physics."""
    from core.tools import identity, record
    def planned(**settings):
        _, _, p = plan(raw(tools__pythia__settings=settings), scratch)
        p.identity = identity.identity(p)
        record.assign_seeds([p])
        return p
    plain, shown, cut = planned(), planned(**{"Next:numberShowEvent": 5}), planned(**{"PhaseSpace:pTHatMin": 7.0})
    assert (shown.identity, shown.seed) == (plain.identity, plain.seed)
    assert cut.identity != plain.identity and cut.seed != plain.seed
    assert "Next:numberShowEvent = 5" in combined(shown, "pythia").splitlines()


def test_the_card_view_says_which_settings_are_inert(scratch):
    from core.tools import tools_check
    _, _, p = plan(raw(), scratch)
    view = tools_check.card_view(p, "pythia")
    assert any(line.lstrip().startswith("Next:numberShowEvent") and "(inert: not in the identity)" in line for line in view)
    assert not any(line.lstrip().startswith("Beams:") and "inert" in line for line in view)


def test_a_pythia_key_twice_in_one_base_is_refused_at_plan_naming_both_lines(scratch):
    base = scratch / "twice.cmnd"
    base.write_text("HeavyIon:SigFitNGen = 200\n! a comment\nHeavyIon:SigFitNGen = 0\n", encoding="utf-8")
    with pytest.raises(HeimdallError, match="'HeavyIon:SigFitNGen' is set twice") as caught:
        plan(raw(tools__pythia__baseconfig=str(base)), scratch)
    assert caught.value.where == "twice.cmnd:1 and twice.cmnd:3"


def test_a_tune_leads_and_a_particles_commands_keep_their_order(scratch):
    base = scratch / "tuned.cmnd"
    base.write_text("PDF:pSet = 13\n3122:onMode = off\n3122:onIfMatch = 2212 -211\nTune:pp = 14\n", encoding="utf-8")
    _, _, p = plan(raw(tools__pythia__baseconfig=str(base)), scratch)
    lines = combined(p, "pythia").splitlines()
    assert lines[0] == "Tune:pp = 14"
    assert lines.index("3122:onMode = off") + 1 == lines.index("3122:onIfMatch = 2212 -211")


FIRST = {"Init:plugins": "{libx.so::X}", "Tune:pp": "14", "Tune:ee": "1", "Vincia:Tune": "0",
         "include": "tunes/ATLAS-A14-NNPDF23LO.cmnd"}


def test_what_changes_other_settings_when_read_stands_before_them_in_its_order(scratch):
    """Pythia's [card.gravity] (doc:tool-contract), each run against Pythia 8.319: a tune or an include read after a
    setting resets it, Tune:pp sets an ee tune too, and a plugin's settings are unknown before Init:plugins."""
    base = scratch / "all.cmnd"
    base.write_text("Beams:eCM = 200.\nMultipartonInteractions:pT0Ref = 2.4\n"
                    + "".join(f"{k} = {v}\n" for k, v in reversed(FIRST.items())), encoding="utf-8")
    _, _, p = plan(raw(tools__pythia__baseconfig=str(base)), scratch)
    lines = combined(p, "pythia").splitlines()
    assert lines[:5] == [f"{k} = {v}" for k, v in FIRST.items()]


def test_a_quantity_over_tunes_stands_before_the_settings(scratch):
    base = scratch / "b.cmnd"
    base.write_text("Beams:eCM = 200.\n", encoding="utf-8")
    for key in FIRST:
        data = raw(tools__pythia__baseconfig=str(base), errand__cfgs__one__sweeps=["tune"],
                   quantities__tune={"values": [FIRST[key]], "tags": ["a"], "key": {"pythia": key}})
        _, _, p = plan(data, scratch)
        assert combined(p, "pythia").splitlines()[0] == f"{key} = {FIRST[key]}"


@pytest.mark.parametrize("line, why", [
    ("/* switched off", "block"), ("*/", "block"), ("Main:subrun = 1", "after Main:subrun"),
    ("HeavyIon:SigFitDefPar = {1.0,2.0", "over the next lines"), ("include = common.cmnd", "reads"),
    ("Tune::pp = 14", "reads :: in a setting's name as :"), ("main::subrun = 1", "reads ::")])
def test_a_pythia_line_that_would_change_others_unsaid_is_refused_at_plan(scratch, line, why):
    """Each run against Pythia 8.319: what followed the line was dropped, or ran at another value, without a word."""
    base = scratch / "b.cmnd"
    base.write_text(f"Beams:eCM = 200.\n{line}\n", encoding="utf-8")
    with pytest.raises(HeimdallError, match=why) as caught:
        plan(raw(tools__pythia__baseconfig=str(base)), scratch)
    assert caught.value.where == "b.cmnd:2" and caught.value.hint


def test_a_pythia_subrun_is_refused_from_a_setting_and_a_quantity(scratch):
    with pytest.raises(HeimdallError, match="Main:subrun") as caught:
        plan(raw(tools__pythia__settings={"Main:subrun": 1}), scratch)
    assert caught.value.where == "[tools.pythia].settings"
    with pytest.raises(HeimdallError, match="Main:subrun") as caught:
        plan(raw(errand__cfgs__one__sweeps=["sub"], quantities__sub={"values": [1], "tags": ["a"], "key": {"pythia": "Main:subrun"}}), scratch)
    assert caught.value.where == "[quantities.sub] = a"


def test_what_only_looks_like_a_refused_pythia_line_is_read(scratch):
    base = scratch / "b.cmnd"
    base.write_text("! /* text\n! a set {\n# another {\nHeavyIon:SigFitDefPar = {1.0,2.0}   ! or {\nPDF:pSet = LHAPDF6:a/*b\n"
                    "Init:plugins = {libx.so::X}\n! Tune::pp = 14\n"
                    "include = setups/AngantyrCascade.cmnd\n", encoding="utf-8")
    _, _, p = plan(raw(tools__pythia__baseconfig=str(base)), scratch)
    lines = combined(p, "pythia").splitlines()
    assert lines[:2] == ["Init:plugins = {libx.so::X}", "include = setups/AngantyrCascade.cmnd"] and "HeavyIon:SigFitDefPar = {1.0,2.0}" in lines


def test_the_sidecar_says_what_a_point_value_overrode(scratch):
    import json
    base = scratch / "b.cmnd"
    base.write_text("PDF:pSet = 13\n", encoding="utf-8")
    _, _, p = plan(raw(tools__pythia__baseconfig=str(base), tools__pythia__settings={"PDF:pSet": 8}), scratch)
    sidecar = json.loads(p.writes[p.rendered["pythia"].card_combined.with_suffix(".json")])
    assert sidecar["PDF:pSet"] == {"value": "8", "from": "[tools.pythia].settings",
                                   "overrode": [{"value": "13", "from": "b.cmnd:1"}]}


def test_herwigs_final_config_is_the_base_as_written_then_the_points_lines_sorted():
    [p] = plans("Demo/herwig")
    assert combined(p, "herwig") == (EXPECTED / "herwig_dis_ep.in").read_text(encoding="utf-8")


def test_delphes_final_config_is_its_base_without_comments_then_its_seed():
    [p] = plans("Demo/jets", "delphes")
    step = p.rendered["delphes"]
    rules = step.folder.spec["card"]
    base = [line.strip() for _, line in cards.cleaned(step.card_base[0].read_text(encoding="utf-8"), rules)]
    assert combined(p, "delphes").splitlines() == base + [f"set RandomSeed {p.seed}"]


# ── a quantity's gravity ──────────────────────────────────────────────────────────────────────

def _three(tool: str, prefix: str = "", gravities=(-1, 0, 2)) -> dict:
    """Three quantities whose names' order is against their gravities': z, m, a."""
    return {name: {"values": [1], "tags": ["t"], "key": {tool: f"{prefix}{name}"}, "gravity": gravity}
            for name, gravity in zip(("zz", "mm", "aa"), gravities)}


def _sets(quantities: dict) -> list[str]:
    return [f'quantities.{name}={{to={{{next(iter(q["key"]))}="{next(iter(q["key"].values()))}"}}, gravity={q["gravity"]}, '
            f'fixed="t", points=[{{tag="t", value=1}}]}}' for name, q in quantities.items()]


def test_a_quantitys_gravity_orders_a_pythia_card_and_stays_after_a_tune(scratch):
    base = scratch / "tuned.cmnd"
    base.write_text("Main:numberOfEvents = 1\nTune:pp = 14\nBeams:eCM = 200.\n", encoding="utf-8")
    three = _three("pythia", "Q:")
    _, _, p = plan(raw(tools__pythia__baseconfig=str(base), quantities=three, static={name: "t" for name in three}), scratch)
    keys = [line.split(" = ")[0] for line in combined(p, "pythia").splitlines()]
    assert keys[:3] == ["Tune:pp", "Q:zz", "Beams:eCM"]
    assert keys.index("Q:zz") < keys.index("Q:mm") < keys.index("Q:aa") == len(keys) - 1


def test_equal_gravities_are_ordered_by_name_and_a_zero_is_over_the_tools(scratch):
    three = _three("pythia", "Q:", (1, 1, 1))
    tune = {"values": [14], "tags": ["t"], "key": {"pythia": "Tune:pp"}, "gravity": 0}
    _, _, p = plan(raw(quantities={**three, "tune": tune}, static=dict.fromkeys([*three, "tune"], "t")), scratch)
    keys = [line.split(" = ")[0] for line in combined(p, "pythia").splitlines()]
    assert keys[-3:] == ["Q:aa", "Q:mm", "Q:zz"]
    assert keys[0] != "Tune:pp" and keys[:-3] == sorted(keys[:-3], key=str.lower)


def test_a_quantitys_gravity_orders_a_herwig_points_lines_after_the_base():
    before, = plans("Demo/herwig", "single")
    p, = plans("Demo/herwig", "single", sets=_sets(_three("herwig", "/Herwig/Q:")))
    old, new = combined(before, "herwig").splitlines(), combined(p, "herwig").splitlines()
    added = [line for line in new if "/Herwig/Q:" in line]
    assert [line.split("Q:")[1].split()[0] for line in added] == ["zz", "mm", "aa"]
    assert [line for line in new if line not in added] == old            # the base, the footer and the seed as they were


@pytest.mark.skipif(not shutil.which("mg5_aMC"), reason="gjallarhorn: mg5_aMC")
def test_a_quantitys_gravity_orders_a_madgraph_card():
    p, = plans("Demo/madgraph", sets=_sets(_three("madgraph")))
    keys = [line.split()[1] for line in combined(p, "madgraph").splitlines() if line.split()[1:2] and line.split()[1] in ("zz", "mm", "aa")]
    assert keys == ["zz", "mm", "aa"]


@pytest.mark.skipif(not shutil.which("mg5_aMC"), reason="gjallarhorn: mg5_aMC")
def test_a_table_of_gravities_moves_one_tools_card_alone():
    def cards_with(gravity: str):
        many = [f'quantities.{q}={{to={{madgraph="{q}", shower="Q:{q}"}}, gravity={g}, fixed="t", points=[{{tag="t", value=1}}]}}'
                for q, g in (("aa", gravity), ("zz", "0"))]
        p, = plans("Demo/madgraph", sets=many)
        return [[line for line in combined(p, tag).splitlines() if "seed" not in line] for tag in ("madgraph", "shower")]
    (mg, py), (mg2, py2) = cards_with("0"), cards_with("{ madgraph = 2, pythia = 0 }")
    assert py2 == py and mg2 != mg
    assert mg2.index("set aa 1") > mg2.index("set zz 1") and mg.index("set aa 1") < mg.index("set zz 1")


def test_a_gravity_that_moves_no_line_keeps_the_identity(scratch):
    from core.tools import identity
    q = {"values": [1], "tags": ["t"], "key": {"pythia": "ZZ:last"}}
    _, _, p = plan(raw(quantities={"cut": q}, static={"cut": "t"}), scratch)
    _, _, same = plan(raw(quantities={"cut": {**q, "gravity": 3}}, static={"cut": "t"}), scratch)
    _, _, moved = plan(raw(quantities={"cut": {**q, "gravity": -3}}, static={"cut": "t"}), scratch)
    assert identity.identity(same) == identity.identity(p) != identity.identity(moved)


def test_a_marker_puts_a_herwig_points_lines_before_the_bases_insert_and_leaves_the_footer_last(scratch):
    before, = plans("Demo/herwig", "single")
    base = before.rendered["herwig"].card_base[0]
    marked = scratch / "marked.in"
    marked.write_text(base.read_text(encoding="utf-8").replace("insert SubProcess", "# heimdall: settings\ninsert SubProcess", 1), encoding="utf-8")
    p, = plans("Demo/herwig", "single", sets=[f'tools.herwig.card="{marked}"'])
    old, new = combined(before, "herwig").splitlines(), combined(p, "herwig").splitlines()
    insert = "insert SubProcess:MatrixElements[0] MEDISNC"
    assert new.index(insert) > new.index(next(line for line in new if "BeamEMaxA" in line)) and old.index(insert) < new.index(insert)
    assert new[-5:] == old[-5:] and sorted(new) == sorted(old)


@pytest.mark.skipif(not shutil.which("mg5_aMC"), reason="gjallarhorn: mg5_aMC")
def test_a_marker_in_a_rendered_card_is_refused(scratch):
    base = plans("Demo/madgraph")[0].rendered["madgraph"].card_base[0]
    marked = scratch / "marked.mg5"
    marked.write_text("# heimdall: settings\n" + base.read_text(encoding="utf-8"), encoding="utf-8")
    with pytest.raises(HeimdallError, match="madgraph's folder writes this card") as caught:
        plans("Demo/madgraph", sets=[f'tools.madgraph.card="{marked}"'])
    assert caught.value.where == "marked.mg5:1"


# ── a card as a point: to = { "<tool>/card" = true } ──────────────────────────────────────────

def _card(scratch, name: str, text: str) -> str:
    (scratch / name).write_text(text, encoding="utf-8")
    return str(scratch / name)


def _setups(scratch, **quantity) -> dict:
    """Two rows, each its own cards, over the table's one."""
    base = _card(scratch, "common.cmnd", "Main:numberOfEvents = 1\nBeams:eCM = 200.\nPhaseSpace:pTHatMin = 5.\n")
    soft = _card(scratch, "soft.cmnd", "SoftQCD:all = on\n")
    hard = [_card(scratch, "hard.cmnd", "HardQCD:all = on\nPhaseSpace:pTHatMin = 20.\n"), _card(scratch, "more.cmnd", "PhaseSpace:pTHatMin = 30.\n")]
    return raw(tools__pythia__baseconfig=base, errand__cfgs__one__sweeps=["setup"],
               quantities={"setup": {"values": [soft, hard], "tags": ["soft", "hard"], "target": "pythia/card", **quantity}})


def _identities(data, scratch) -> list[str]:
    from core.tools import identity
    return [identity.identity(plan(data, scratch, point=i)[2]) for i in range(2)]


def test_each_point_reads_the_tables_cards_then_its_own_the_later_winning(scratch):
    data = _setups(scratch)
    soft, hard = (plan(data, scratch, point=i)[2] for i in range(2))
    assert "SoftQCD:all = on" in combined(soft, "pythia") and "PhaseSpace:pTHatMin = 5.0" in combined(soft, "pythia")
    assert "HardQCD:all = on" in combined(hard, "pythia") and "PhaseSpace:pTHatMin = 30.0" in combined(hard, "pythia")
    step = hard.rendered["pythia"]
    assert [p.name for p in step.card_base] == ["common.cmnd", "hard.cmnd", "more.cmnd"] and step.card_shared == 1


def test_an_edit_of_one_points_card_moves_its_identity_alone(scratch):
    data = _setups(scratch)
    soft, hard = _identities(data, scratch)
    assert soft != hard
    (scratch / "soft.cmnd").write_text("SoftQCD:all = on\nPartonLevel:MPI = off\n", encoding="utf-8")
    again, same = _identities(data, scratch)
    assert again != soft and same == hard


def test_a_points_card_is_the_identity_that_the_same_card_in_the_table_gives(scratch):
    from core.tools import identity
    data = _setups(scratch)
    given = identity.identity(plan(data, scratch, point=1)[2])
    cards_ = [data["tools"]["pythia"]["baseconfig"], *data["quantities"]["setup"]["values"][1]]
    _, _, p = plan(raw(tools__pythia__baseconfig=cards_, quantities=None), scratch)
    assert identity.identity(p) == given


def test_two_cards_that_set_one_key_are_read_in_the_order_written(scratch):
    data = _setups(scratch)
    hard, more = data["quantities"]["setup"]["values"][1]
    for order, value in (([hard, more], "30.0"), ([more, hard], "20.0")):
        data["quantities"]["setup"]["values"][1] = order
        assert f"PhaseSpace:pTHatMin = {value}" in combined(plan(data, scratch, point=1)[2], "pythia")


def test_two_quantities_cards_are_read_by_gravity_then_name(scratch):
    a, b = _card(scratch, "a.cmnd", "PhaseSpace:pTHatMin = 1.\n"), _card(scratch, "b.cmnd", "PhaseSpace:pTHatMin = 2.\n")
    def got(**gravity):
        q = {n: {"values": [v], "tags": ["t"], "target": "pythia/card", **({"gravity": gravity[n]} if n in gravity else {})}
             for n, v in (("qa", a), ("qb", b))}
        _, _, p = plan(raw(quantities=q, static={"qa": "t", "qb": "t"}), scratch)
        return [line for line in combined(p, "pythia").splitlines() if "pTHatMin" in line]
    assert got() == ["PhaseSpace:pTHatMin = 2.0"] and got(qa=1) == ["PhaseSpace:pTHatMin = 1.0"]


def test_a_points_card_that_is_not_there_is_refused_naming_its_row(scratch):
    data = _setups(scratch)
    (scratch / "soft.cmnd").unlink()
    with pytest.raises(HeimdallError, match="base config not found") as caught:
        plan(data, scratch)
    assert "[quantities.setup] = soft" in caught.value.where and "soft.cmnd" in caught.value.where


def test_a_card_for_a_tool_that_has_none_is_refused(scratch):
    data = _setups(scratch, target="rivet/card")
    with pytest.raises(HeimdallError, match="rivet has no card") as caught:
        plan(data, scratch)
    assert "[quantities.setup] = soft" in caught.value.where


def test_a_herwig_point_reads_its_own_card_after_the_tables(scratch):
    extra = _card(scratch, "own.in", "set /Herwig/Q:x 1\n")
    p, = plans("Demo/herwig", "single", sets=[f'quantities.setup={{to={{"herwig/card"=true}}, fixed="t", points=[{{tag="t", value="{extra}"}}]}}'])
    lines = combined(p, "herwig").splitlines()
    assert lines.index("insert SubProcess:MatrixElements[0] MEDISNC") + 1 == lines.index("set /Herwig/Q:x 1") < next(
        i for i, line in enumerate(lines) if "BeamEMaxA" in line)


@pytest.mark.skipif(not shutil.which("Sherpa"), reason="gjallarhorn: Sherpa")
def test_a_sherpa_points_card_is_laid_over_the_tables(scratch):
    extra = _card(scratch, "own.yaml", "MI_HANDLER: None\nMY_KEY: 3\n")
    p, = plans("Demo/sherpa", "single", sets=[f'quantities.setup={{to={{"sherpa/card"=true}}, fixed="t", points=[{{tag="t", value="{extra}"}}]}}'])
    assert "MY_KEY: 3" in combined(p, "sherpa")


@pytest.mark.skipif(not shutil.which("whizard"), reason="gjallarhorn: whizard")
def test_a_whizard_table_with_a_card_leaves_none_for_a_point_and_says_so(scratch):
    extra = _card(scratch, "own.sin", "model = SM\n")
    setup = f'quantities.setup={{to={{"whizard/card"=true}}, fixed="t", points=[{{tag="t", value="{extra}"}}]}}'
    with pytest.raises(HeimdallError, match="one base card") as caught:
        plans("Demo/whizard", "single", sets=[setup])
    assert "its table has none" in caught.value.hint
