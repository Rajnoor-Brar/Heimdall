"""A form's fields and lit flags (round 68), and the line they make, without a screen."""

from __future__ import annotations

import pytest

from core.cli import app as cli
from core.cli import parse
from core.ui import commands as c
from core.ui.given import Given


@pytest.fixture(scope="module")
def known():
    return cli.commands_of(parse.parser())


def words(command, name):
    return next(a for a in command.positionals if a.dest == name)


def test_overlay_starts_with_two_files_and_blank_ones_are_not_on_the_line(known):
    overlay = known["overlay"]
    given, files = Given(overlay), words(overlay, "files")
    assert given.shown(files) == ["", ""] and given.wants() == (files, 0)
    given.put(files, 1, "b.yoda")
    given.count(files, 1)
    assert given.shown(files) == ["", "b.yoda", ""] and given.wants() is None
    assert c.compose(given.line(c.Line(overlay))) == "heimdall u-res overlay b.yoda"


def test_a_field_less_takes_a_blank_one_first_and_never_the_last_required(known):
    given, files = Given(known["overlay"]), words(known["overlay"], "files")
    given.put(files, 0, "a.yoda")
    given.count(files, 1)
    given.count(files, -1)
    given.count(files, -1)
    assert given.shown(files) == ["a.yoda"]
    given.count(files, -1)
    assert given.shown(files) == ["a.yoda"]


def test_picks_fill_the_blank_fields_then_new_ones_and_a_given_one_goes(known):
    given, files = Given(known["overlay"]), words(known["overlay"], "files")
    assert given.pick(files, None, "a") == 1 and given.pick(files, 1, "b") is None
    given.pick(files, None, "c")
    assert given.shown(files) == ["a", "b", "c"]
    given.pick(files, 1, "d")                          # the field one is in is replaced
    given.pick(files, None, "a")
    assert given.shown(files) == ["", "d", "c"]


def test_a_flag_stays_lit_without_a_value_and_keeps_it_when_put_out(known):
    run = known["run"]
    given, points = Given(run), run.option("--points")
    given.read(c.parse(run, "heimdall run Demo/jets"))
    given.press(points)
    line = given.line(c.Line(run))
    assert given.lit == ["--points"] and c.compose(line) == "heimdall run Demo/jets" and given.wants() == (points, 0)
    given.read(line)
    assert given.lit == ["--points"]                   # the line does not have it yet: still lit
    given.put(points, 0, "p1")
    given.press(points)
    assert c.compose(given.line(line)) == "heimdall run Demo/jets"
    given.press(points)
    assert c.compose(given.line(line)) == "heimdall run Demo/jets --points p1"


def test_a_line_typed_lights_its_flags_and_puts_out_what_it_drops(known):
    run = known["run"]
    given = Given(run)
    given.read(c.parse(run, "heimdall run Demo/jets --rerun -D a=1 -D b=2"))
    assert given.lit == ["-D", "--rerun"] and given.shown(run.option("-D")) == ["a=1", "b=2"]
    given.read(c.parse(run, "heimdall run Demo/jets"))
    assert given.lit == []


def test_a_set_counts_once_it_has_a_value(known):
    run = known["run"]
    given, sets = Given(run), run.option("-D")
    given.read(c.parse(run, "heimdall run Demo/jets"))
    given.press(sets)
    given.put(sets, 0, "errand.events=")
    assert c.compose(given.line(c.Line(run))) == "heimdall run Demo/jets"
    given.put(sets, 0, "errand.events=10")
    assert c.compose(given.line(c.Line(run))) == "heimdall run Demo/jets -D errand.events=10"


def test_a_word_after_a_blank_one_waits_for_it(known):
    status = known["status"]
    given = Given(status)
    given.put(words(status, "configuration"), 0, "single")
    assert given.line(c.Line(status)).words == [] and given.wants()[0].dest == "config"


@pytest.mark.parametrize("name, tail", [
    ("run", "Demo/jets single --keep logs,cache -D a=1 --rerun --points p1"),
    ("overlay", "a.yoda b.yoda --objects x y --ratio --ref 2"), ("rank", "A/E/R --within q=1 w=2 --json"),
    ("mark", "A/E/R good one"), ("site", "do lab -- runs --10"), ("site", "do lab --via vpn -- run A/E --plan -D a=1"), ("setup", "here --git --name x"), ("runs", "A/E/R --stop")])
def test_a_line_through_the_fields_is_the_line(known, name, tail):
    text = " ".join(["heimdall", *known[name].words, tail])
    given, line = Given(known[name]), c.parse(known[name], text)
    given.read(line)
    assert c.compose(given.line(line)) == text


def test_set_words_are_chosen_one_or_several(known):
    run = known["run"]
    stages, level, packing, keep = (run.option(f) for f in ("--stages", "--log-intensity", "--log-packaging", "--keep"))
    assert stages.several and keep.several and not level.several and not packing.several
    assert stages.choices[0] == "pre" and "report" in stages.choices and keep.choices[0] == "logs" and level.default == "standard"
    assert stages.pressed("plot", "stats") == "stats,plot"                       # in their own order
    assert stages.pressed("stats,plot", "plot") == "stats" and stages.pressed("stats", "stats") == ""
    assert stages.pressed("plto", "pre") == "pre,plto"                           # a word typed amiss is not lost
    assert level.pressed("debug", "traces") == "traces" and level.pressed("traces", "traces") == ""
    assert level.chosen("4") == ("verbose",) and packing.choices == ("throughput", "normal", "archive")
    for command in ("plot", "stats", "report"):
        assert known[command].option("--stages").choices == ("stats", "plot", "report")
    assert known["overlay"].option("--formats").several


def test_keep_given_again_for_each_word_is_one_value(known):
    run = known["run"]
    given = Given(run)
    given.read(c.parse(run, "heimdall run Demo/jets --keep logs --keep cache --intensity 4"))
    assert given.shown(run.option("--keep")) == ["logs,cache"]
    assert c.compose(given.line(c.Line(run))) == "heimdall run Demo/jets --keep logs,cache --log-intensity 4"
