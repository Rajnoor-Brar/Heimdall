"""The commands as the app sees them (round 68, step A; design 34): every command of the parser has one page or a
reason; a line read is the line written; what deletes says so first."""

from __future__ import annotations

import pytest

from core.cli import parse as cli_parse
from core.cli.app import commands_of
from core.ui import commands as c


@pytest.fixture(scope="module")
def known():
    return commands_of(cli_parse.parser())


def test_every_command_has_one_page_or_a_reason(known):
    placed = ["run", "runs", *(name for names in c.PAGES.values() for name in names), *c.LEFT_OUT]
    assert sorted(placed) == sorted(known), set(placed) ^ set(known)
    assert set(c.PAGES) | {"run", "runs", "watch"} == set(c.RAIL)


def test_each_commands_words_are_those_the_cli_reads(known):
    """The rank form's line is one the real parser takes."""
    line = c.parse(known["rank"], "heimdall u-res rank A/E/R --by loss --detail")
    given = cli_parse.parse(line.argv())
    assert (given.command, given.target, given.by, given.detail) == ("rank", "A/E/R", "loss", True)


@pytest.mark.parametrize("name, text", [
    ("run", "heimdall run Demo/jets single -D errand.events=2000 --points 'a b' --rerun"),
    ("run", "heimdall run Demo/jets -D a=1 -D b=2 --keep cache --keep logs"),
    ("rank", "heimdall u-res rank A/E/R --within q=1 w=2 --json"),
    ("overlay", "heimdall u-res overlay a.yoda b.yoda --objects 'x*' y --ratio"),
    ("stack", "heimdall u-env stack status --json"),
])
def test_a_line_read_is_the_line_written(known, name, text):
    line = c.parse(known[name], text)
    assert c.compose(line) == text
    assert c.compose(c.parse(known[name], c.compose(line))) == text


def test_a_line_that_is_not_this_forms_says_so(known):
    with pytest.raises(ValueError, match="a quote is left open"):
        c.parse(known["run"], "heimdall run 'Demo")
    with pytest.raises(ValueError, match="this form is heimdall u-res rank"):
        c.parse(known["rank"], "heimdall run Demo/jets")
    assert c.parse(known["run"], "heimdall run Demo/jets --bogus").unknown == ["--bogus"]


def test_options_are_set_changed_and_taken_away(known):
    line = c.parse(known["run"], "heimdall run Demo/jets single --rerun")
    line = line.with_value("--points", "p1").with_set("errand.events", "10").toggled("--rerun")
    assert c.compose(line) == "heimdall run Demo/jets single --points p1 -D errand.events=10"
    line = line.with_set("errand.events", "20").with_value("--points", "p2")
    assert c.compose(line) == "heimdall run Demo/jets single --points p2 -D errand.events=20"
    assert line.sets() == {"errand.events": "20"}
    assert c.compose(line.with_set("errand.events", None).with_value("--points", "")) == "heimdall run Demo/jets single"
    assert c.compose(line.without("-D", "--points").with_word(1, "")) == "heimdall run Demo/jets"
    assert "--points=-x" in c.compose(line.with_value("--points", "-x"))


def test_an_option_of_several_values_takes_the_words_typed(known):
    run, rank = c.Line(known["run"], ["A/e"]), c.Line(known["rank"], ["A/E/R"])
    assert c.compose(run.with_value("--keep", "cache logs")) == "heimdall run A/e --keep cache --keep logs"
    assert c.compose(run.with_value("-D", "a=1 'b=x y'")) == "heimdall run A/e -D a=1 -D 'b=x y'"
    assert c.compose(rank.with_value("--within", "q=1 w=2")) == "heimdall u-res rank A/E/R --within q=1 w=2"
    assert c.compose(run.with_value("--points", "a b")) == "heimdall run A/e --points 'a b'"


def test_a_missing_argument_is_named(known):
    assert c.Line(known["diff"], ["A/E/R"]).missing().tag == "RUN"
    assert c.Line(known["status"]).missing() is None


@pytest.mark.parametrize("name, say, do", [
    ("clean", "heimdall u-rec clean --plan", "heimdall u-rec clean --yes"),
    ("prune", "heimdall u-lib prune", "heimdall u-lib prune --yes"),
    ("archive", "heimdall u-lib archive A --plan", "heimdall u-lib archive A --yes"),
    ("build", "heimdall utils build --plan", "heimdall utils build"),
])
def test_what_deletes_or_builds_says_so_first(known, name, say, do):
    """Even with `--yes` typed: never at one press."""
    line = c.Line(known[name], ["A"] if name == "archive" else [])
    for typed in (line, line.toggled("--yes")) if known[name].option("--yes") else (line,):
        first, then = c.first_step(typed)
        assert (c.compose(first), c.compose(then)) == (say, do)


def test_every_command_that_takes_yes_is_of_two_steps_or_asks_in_the_terminal(known):
    asks = {name for name, command in known.items() if command.option("--yes")}
    assert asks <= set(c.TWO_STEPS) | {"setup", "bifrost"}, asks
    assert c.in_terminal(c.Line(known["bifrost"])) and c.in_terminal(c.Line(known["stack"], ["build"]))
    assert not c.in_terminal(c.Line(known["stack"], ["status"]))


def test_a_refusals_answers_are_its_flags(known):
    line = c.Line(known["run"], ["Demo/jets"])
    assert c.answers(line, "it has other points\n  hint: --overwrite, or --new-serial") == [
        ("Overwrite", "--overwrite"), ("New serial", "--new-serial")]
    assert c.answers(line, "no such configuration") == []
