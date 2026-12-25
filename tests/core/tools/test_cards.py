"""The card model (runner/cards.py): a card parsed into entries, sources merged by priority, the final
config written in the folder's order, and the sidecar. Hand-made cards and [card] tables, no tool run."""
import random

import pytest

from core.tools import cards
from core.primitives.errors import HeimdallError

PYTHIA = {"order": "free", "comment": "!", "drop": r"^\s*[^A-Za-z0-9\s]", "trailing": r"\s+!.*$",
          "gravity": {"Tune:pp": -100, "Tune:ee": -95}, "group": r"^(-?\d+):",
          "repeatable": ["onIfAny", "onIfMatch", "all", "new"]}
SET = {"order": "sequential", "comment": "#", "line": "set {key} {value}"}

BASE = """! a base card
Beams:eCM = 13000.   ! the energy
SoftQCD:nonDiffractive = on

3122:mayDecay = on
3122:onMode = off
3122:onIfMatch = 2212 -211
Tune:pp = 14
PDF:pSet = 13
"""


def base(text=BASE, rules=PYTHIA, name="base.cmnd"):
    return cards.parse(text, rules, name)


def point(*pairs, rules=PYTHIA, origin="[tools.pythia].settings"):
    return cards.Source(tuple(cards.setting(k, v, origin, rules) for k, v in pairs), sort=True)


def final(sources, rules=PYTHIA):
    return cards.write(cards.merge(sources, rules), rules)


# ── parse ──────────────────────────────────────────────────────────────────────────────────────

def test_parse_drops_comments_and_blank_lines_and_keeps_where_each_line_is():
    entries = base().entries
    assert [e.key for e in entries] == ["Beams:eCM", "SoftQCD:nonDiffractive", "3122:mayDecay", "3122:onMode",
                                        "3122:onIfMatch", "Tune:pp", "PDF:pSet"]
    assert entries[0].value == "13000." and entries[0].origin == "base.cmnd:2"


def test_parse_reads_a_set_grammar_and_keeps_a_command_as_a_line_without_a_key():
    entries = cards.parse("cd /Herwig/Generators\nset EventGenerator:EventHandler:LuminosityFunction:Energy 318\n", SET, "b.in").entries
    assert entries[0].key == "" and entries[0].line == "cd /Herwig/Generators"
    assert entries[1].key == "EventGenerator:EventHandler:LuminosityFunction:Energy" and entries[1].value == "318"


def test_directives_are_read_before_the_comments_go():
    rules = {**SET, "directives": r"^\s*#\s*heimdall:\s*(\w+)\s*=\s*(.*)$"}
    text = "# heimdall: beam_structure = pdf_builtin, epa\nsqrts = 318 GeV\n"
    assert cards.directives(text, rules, "ep.sin") == {"beam_structure": ("pdf_builtin, epa", "ep.sin:1")}
    assert [e.line for e in cards.parse(text, rules, "ep.sin").entries] == ["sqrts = 318 GeV"]


def test_a_directive_given_twice_is_refused():
    rules = {"directives": r"^#\s*heimdall:\s*(\w+)\s*=\s*(.*)$"}
    with pytest.raises(HeimdallError, match="twice"):
        cards.directives("# heimdall: a = 1\n# heimdall: a = 2\n", rules, "x.sin")


REFUSED = {**PYTHIA, "refused": [{"pattern": r"^\s*(/\*|\*/)", "why": "a block", "hint": "put ! before each line of it"},
                                 {"pattern": r"(?i)^\s*Main:subrun\b", "why": "a subrun", "hint": "a card a run"}]}


@pytest.mark.parametrize("line", ["/*", "/* text", "*/", "  */ text", "main:subrun = 1"])
def test_a_line_the_folder_refuses_is_refused_with_its_place(line):
    """[card] refused (doc:tool-contract), read before the comments go: Pythia's drop takes /* for one."""
    with pytest.raises(HeimdallError, match="a block|a subrun") as caught:
        base(f"Beams:eCM = 200.\n{line}\n", REFUSED)
    assert caught.value.where == "base.cmnd:2" and caught.value.hint


def test_a_line_the_folder_refuses_is_refused_from_a_setting_too():
    with pytest.raises(HeimdallError, match="a subrun") as caught:
        point(("Main:subrun", "1"), rules=REFUSED)
    assert caught.value.where == "[tools.pythia].settings"
    assert len(base("! /* text\nWord:x = a/*b\n", REFUSED).entries) == 1


READS = {**PYTHIA, "reads": {"include": ["tunes/", "setups/"]}}


@pytest.mark.parametrize("value", ["common.cmnd", "./x.cmnd", "/abs/x.cmnd"])
def test_a_file_heimdall_cannot_see_is_refused_wherever_it_is_named(value):
    for source in (base(f"Beams:eCM = 200.\nInclude = {value}\n", READS), point(("include", value), rules=READS)):
        with pytest.raises(HeimdallError, match="(?i)include.*reads") as caught:
            cards.merge([source], READS, "shower")
        assert caught.value.where in ("base.cmnd:2", "[tools.pythia].settings")
        assert "[tools.shower]" in caught.value.hint and "card = [" in caught.value.hint


def test_a_tools_own_file_is_read_and_a_later_card_replaces_it():
    first, later = (base(f"include = {v}\n", READS, n) for v, n in (("tunes/A.cmnd", "a.cmnd"), ("setups/B.cmnd", "b.cmnd")))
    assert final([first, later], READS) == ["include = setups/B.cmnd"]


# ── merge ──────────────────────────────────────────────────────────────────────────────────────

def test_a_setting_twice_in_one_card_is_refused_naming_both_lines():
    with pytest.raises(HeimdallError, match="'heavyion:sigfitngen' is set twice") as caught:
        cards.merge([base("HeavyIon:SigFitNGen = 200\nHeavyIon:mode = 1\nheavyion:sigfitngen = 0\n")], PYTHIA)
    assert "base.cmnd:1 and base.cmnd:3" in caught.value.where


def test_a_later_source_wins_and_the_loser_is_kept():
    merged = cards.merge([base(), point(("PDF:pSet", "8"))], PYTHIA)
    pdf = [e for e in merged.entries if e.normal == "pdf:pset"]
    assert [e.value for e in pdf] == ["8"]
    assert [(e.value, e.origin) for e in merged.overrode["pdf:pset"]] == [("13", "base.cmnd:9")]


def test_a_later_base_beats_an_earlier_one():
    merged = cards.merge([base("PDF:pSet = 13\n", name="a.cmnd"), base("PDF:pSet = 7\n", name="b.cmnd")], PYTHIA)
    assert [(e.value, e.origin) for e in merged.entries] == [("7", "b.cmnd:1")]


def test_a_repeatable_command_is_kept_every_time():
    merged = cards.merge([base("23:onMode = off\n23:onIfMatch = 11 -11\n23:onIfMatch = 13 -13\n")], PYTHIA)
    assert [e.value for e in merged.entries] == ["off", "11 -11", "13 -13"]


def test_a_free_card_refuses_a_line_that_is_not_a_setting():
    with pytest.raises(HeimdallError, match="not a setting"):
        cards.merge([cards.parse("Main:timesAllowErrors 10\n", {**PYTHIA, "drop": r"^\s*!"}, "x.cmnd")], PYTHIA)


def test_a_sequential_card_replaces_nothing_and_sorts_only_a_sorted_source():
    sources = [cards.parse("set B 1\ncd /X\nset A 2\n", SET, "b.in"),
               point(("Z", "1"), ("A", "3"), rules=SET),
               cards.Source((cards.Entry("", "", "the runner", "saverun point EventGenerator"),))]
    assert final(sources, SET) == ["set B 1", "cd /X", "set A 2", "set A 3", "set Z 1", "saverun point EventGenerator"]


# ── write ──────────────────────────────────────────────────────────────────────────────────────

def test_the_free_writer_leads_with_tunes_sorts_the_rest_then_each_particle_in_written_order():
    assert final([base(), point(("Beams:idA", "11"))]) == [
        "Tune:pp = 14", "Beams:eCM = 13000.0", "Beams:idA = 11", "PDF:pSet = 13", "SoftQCD:nonDiffractive = on",
        "3122:mayDecay = on", "3122:onMode = off", "3122:onIfMatch = 2212 -211"]


def test_particles_sort_by_number_and_a_point_command_follows_the_base_ones():
    text = "23:onMode = off\n113:mayDecay = off\n5:mayDecay = on\n"
    assert final([base(text), point(("23:onIfAny", "11"))]) == [
        "5:mayDecay = on", "23:onMode = off", "23:onIfAny = 11", "113:mayDecay = off"]


def test_a_shuffled_free_card_with_other_comments_and_layout_writes_the_same_config():
    lines = [line for line in BASE.splitlines() if line.strip() and not line.startswith("!")]
    settings = [l for l in lines if not l.startswith("3122")]
    particle = [l for l in lines if l.startswith("3122")]
    random.Random(7).shuffle(settings)
    other = "\n".join(["! another comment", *(f"   {l.replace(' = ', '=')}   ! note" for l in settings), "", *particle])
    assert final([base(other)]) == final([base()])


def test_a_shuffled_sequential_card_is_another_config():
    text = "cd /Herwig/MatrixElements/\ninsert SubProcess:MatrixElements[0] MEDISNC\n"
    swapped = "\n".join(reversed(text.splitlines()))
    assert final([cards.parse(text, SET, "b.in")], SET) != final([cards.parse(swapped, SET, "b.in")], SET)


def test_reordering_a_particles_commands_is_another_config():
    a = "3122:onMode = off\n3122:onIfMatch = 2212 -211\n"
    b = "3122:onIfMatch = 2212 -211\n3122:onMode = off\n"
    assert final([base(a)]) != final([base(b)])


def test_an_unknown_order_is_refused():
    with pytest.raises(HeimdallError, match="order"):
        cards.merge([], {"order": "sorted"})


def test_a_folders_gravity_places_a_setting_wherever_it_is_written():
    """[card.gravity]: a base card's line, a setting's or a quantity's; what the table does not name is 0, by name."""
    rules = {**PYTHIA, "gravity": {"Tune:pp": -100, "z:LATE": 5, "Early:x": -1}}
    assert final([base("Z:late = 1\nBeams:eCM = 200.\nTune:pp = 14\n", rules), point(("Early:x", "2"), rules=rules)], rules) == [
        "Tune:pp = 14", "Early:x = 2", "Beams:eCM = 200.0", "Z:late = 1"]


def test_a_folders_gravity_orders_a_scripts_point_lines_and_leaves_its_base():
    rules = {**SET, "gravity": {"Z": -1, "B": -9}}
    assert final([cards.parse("set C 1\nset B 1\n", rules, "b.in"), point(("A", "3"), ("Z", "1"), rules=rules)], rules) == [
        "set C 1", "set B 1", "set Z 1", "set A 3"]


# ── sidecar ────────────────────────────────────────────────────────────────────────────────────

def test_the_sidecar_says_each_value_where_it_comes_from_and_what_it_overrode():
    merged = cards.merge([base("PDF:pSet = 13\n23:onIfAny = 11\n23:onIfAny = 13\n"), point(("PDF:pSet", "8"))], PYTHIA)
    assert cards.sidecar(merged) == {
        "23:onIfAny": {"value": "11", "from": "base.cmnd:2"},
        "23:onIfAny #2": {"value": "13", "from": "base.cmnd:3"},
        "PDF:pSet": {"value": "8", "from": "[tools.pythia].settings", "overrode": [{"value": "13", "from": "base.cmnd:1"}]}}


INERT = {**PYTHIA, "inert": ["Init:show*", "Next:*", "Print:*", "Stat:*"]}


def test_an_inert_setting_leaves_the_identity_s_card_and_stays_in_the_written_one():
    """doc:tool-contract: [card] inert, fnmatch patterns on the key, read as the tool reads a key (case and spaces)."""
    merged = cards.merge([base(BASE + "next:NumberShowEvent = 5\nInit:plugins = {a::B}\n", INERT)], INERT)
    assert "next:NumberShowEvent = 5" in cards.write(merged, INERT)
    assert "next:NumberShowEvent = 5" not in cards.identity_lines(merged, INERT)
    assert "Init:plugins = {a::B}" in cards.identity_lines(merged, INERT)         # Init:show* only: plugins change events
    assert cards.identity_lines(merged, PYTHIA) == cards.write(merged, PYTHIA)    # no inert: the card is the identity's


def test_the_sidecar_marks_an_inert_setting():
    merged = cards.merge([base("Next:numberCount = 100\nPDF:pSet = 13\n", INERT)], INERT)
    assert cards.sidecar(merged, INERT) == {"Next:numberCount": {"value": "100", "from": "base.cmnd:1", "inert": True},
                                            "PDF:pSet": {"value": "13", "from": "base.cmnd:2"}}


# ── trees (YAML) ──────────────────────────────────────────────────────────────────────────────

def test_a_tree_refuses_a_key_twice_in_one_mapping():
    with pytest.raises(HeimdallError, match="'EVENTS' is set twice") as caught:
        cards.load_tree("EVENTS: 1\nBEAMS: [11, 2212]\nEVENTS: 2\n", "ep.yaml")
    assert caught.value.where == "ep.yaml:1 and ep.yaml:3"


def test_a_tree_dumps_sorted_mappings_and_keeps_list_order():
    a = cards.load_tree("# c\nPDF_SET: [NNPDF31, CT18]\nBEAMS: [11, 2212]\nME: {b: 1, a: 2}\n", "a.yaml")
    b = cards.load_tree("ME: {a: 2, b: 1}\nBEAMS: [11, 2212]\n\nPDF_SET: [NNPDF31, CT18]\n", "b.yaml")
    assert cards.dump_tree(a) == cards.dump_tree(b)
    assert cards.dump_tree(a).index("BEAMS") < cards.dump_tree(a).index("ME") < cards.dump_tree(a).index("PDF_SET")
    assert cards.dump_tree(cards.load_tree("L: [2, 1]\n", "c.yaml")) != cards.dump_tree(cards.load_tree("L: [1, 2]\n", "c.yaml"))


def test_a_free_value_has_one_spelling():
    rules = {**PYTHIA, "bools": ["on", "off"]}
    assert [cards.canonical(v, rules) for v in ["6.", "6.00", "+15", "1e3", "true", "No", "LHAPDF6:CT18", "1.67,20.13"]] == \
        ["6.0", "6.0", "15", "1000.0", "on", "off", "LHAPDF6:CT18", "1.67,20.13"]
    a = final([base("PhaseSpace:pTHatMin = 6.\nHardQCD:all = true\n")], rules)
    assert a == final([base("PhaseSpace:pTHatMin = 6.0\nHardQCD:all = on\n")], rules) == ["HardQCD:all = on", "PhaseSpace:pTHatMin = 6.0"]


def test_an_entrys_own_gravity_stands_over_the_folders_and_a_particles_lines_are_stable_by_it():
    """A quantity's gravity, a 0 too, over [card.gravity]; a particle's commands keep their written order but for it."""
    entries = (cards.setting("Tune:pp", "14", "q", PYTHIA, gravity=0), cards.setting("Beams:eCM", "1", "q", PYTHIA),
               cards.setting("23:onMode", "off", "q", PYTHIA), cards.setting("23:mayDecay", "on", "q", PYTHIA),
               cards.setting("23:m0", "91", "q", PYTHIA, gravity=-1))
    lines = cards.write(cards.merge([cards.Source(entries, sort=True)], PYTHIA), PYTHIA)
    assert [line.split(" = ")[0] for line in lines] == ["Beams:eCM", "Tune:pp", "23:m0", "23:onMode", "23:mayDecay"]


# ── the marker: where a script's point lines go ───────────────────────────────────────────────

MARKED = "cd /A\nset X 1\n# heimdall: settings\ninsert Y 2\n"


def _script(*bases: str, keys=("Q", "B")):
    point = cards.Source(tuple(cards.setting(k, "9", f"[quantities.{k}]", SET) for k in keys), sort=True)
    footer = cards.given(["saverun p"], SET, "the footer")
    return cards.write(cards.merge([*(cards.parse(b, SET, f"b{i}.in") for i, b in enumerate(bases, start=1)), point, footer], SET), SET)


def test_a_marker_in_a_scripts_base_is_where_the_points_lines_go():
    assert _script(MARKED) == ["cd /A", "set X 1", "set B 9", "set Q 9", "insert Y 2", "saverun p"]
    assert _script(MARKED, "insert Z 3") == ["cd /A", "set X 1", "set B 9", "set Q 9", "insert Y 2", "insert Z 3", "saverun p"]
    assert _script("insert Z 3", MARKED)[:4] == ["insert Z 3", "cd /A", "set X 1", "set B 9"]
    assert _script(MARKED.replace("# heimdall: settings", "##  Heimdall:settings ")) == _script(MARKED)


def test_a_card_without_a_marker_has_the_points_lines_after_its_base():
    other = MARKED.replace("# heimdall: settings", "# heimdall: settings go here")
    assert _script(other) == ["cd /A", "set X 1", "insert Y 2", "set B 9", "set Q 9", "saverun p"]


@pytest.mark.parametrize(("bases", "where"), [
    ((MARKED + "# heimdall: settings\n",), "b1.in:3 and b1.in:5"), ((MARKED, MARKED), "b1.in:3 and b2.in:3")])
def test_two_markers_are_refused_naming_both(bases, where):
    with pytest.raises(HeimdallError, match="two 'heimdall: settings' lines") as caught:
        _script(*bases)
    assert caught.value.where == where


def test_a_marker_inside_braces_is_refused():
    with pytest.raises(HeimdallError, match=r"inside \{") as caught:
        _script("module M {\n  # heimdall: settings\n  set X 1\n}\n")
    assert caught.value.where == "b1.in:2"


def test_a_marker_in_a_card_that_is_sorted_is_refused():
    with pytest.raises(HeimdallError, match="this card's lines are sorted") as caught:
        cards.parse("Beams:eCM = 1\n! heimdall: settings\n", PYTHIA, "ep.cmnd")
    assert caught.value.where == "ep.cmnd:2" and "gravity" in caught.value.hint


def test_a_line_after_the_marker_may_not_set_what_the_point_sets_too():
    """It is read after the point's, so its value would win without a word."""
    with pytest.raises(HeimdallError, match=r"sets Q after the marker, which \[quantities.Q\] sets too") as caught:
        _script(MARKED + "set Q 1\n")
    assert caught.value.where == "b1.in:5"
    assert _script("set Q 1\n" + MARKED)[0] == "set Q 1"                    # above it, the point's wins, as ever


@pytest.mark.parametrize(("line", "key"), [
    ("cd /A/B\nset C:x 1\n", "/A/B/C:x"), ("cd /A\nset B/C:x 1\n", "/A/B/C:x"), ("set /A/B/C:x 1\n", "C:x")])
def test_a_line_after_the_marker_may_not_set_it_by_a_name_from_its_folder_either(line, key):
    """Herwig puts the folder `cd` went into before a name with no / first (run: the base's value was the one it kept)."""
    with pytest.raises(HeimdallError, match="after the marker, and .* sets .*: they may be one") as caught:
        _script(MARKED + line, keys=(key,))
    assert caught.value.where.startswith("b1.in:") and "from the root" in caught.value.hint


@pytest.mark.parametrize(("line", "key"), [("set /A/D/C:x 1", "/A/B/C:x"), ("set OtherC:x 1", "/A/B/C:x"), ("set C:y 1", "/A/B/C:x")])
def test_another_name_after_the_marker_is_read(line, key):
    assert line in _script(MARKED + line + "\n", keys=(key,))
