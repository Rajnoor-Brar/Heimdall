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
    assert set(c.PAGES) | {"run", "runs", "watch", "jobs"} == set(c.RAIL)


def test_each_commands_words_are_those_the_cli_reads(known):
    """The rank form's line is one the real parser takes."""
    line = c.parse(known["rank"], "heimdall rank A/E/R --by loss --detail")
    given = cli_parse.parse(line.argv())
    assert (given.command, given.target, given.by, given.detail) == ("rank", "A/E/R", "loss", True)


@pytest.mark.parametrize("name, text", [
    ("run", "heimdall run Demo/jets single -D errand.events=2000 --points 'a b' --rerun"),
    ("run", "heimdall run Demo/jets -D a=1 -D b=2 --keep cache --keep logs"),
    ("rank", "heimdall rank A/E/R --within q=1 w=2 --json"),
    ("overlay", "heimdall overlay a.yoda b.yoda --objects 'x*' y --ratio"),
    ("stack", "heimdall stack status --json"),
])
def test_a_line_read_is_the_line_written(known, name, text):
    line = c.parse(known[name], text)
    assert c.compose(line) == text
    assert c.compose(c.parse(known[name], c.compose(line))) == text


def test_a_line_that_is_not_this_forms_says_so(known):
    with pytest.raises(ValueError, match="a quote is left open"):
        c.parse(known["run"], "heimdall run 'Demo")
    with pytest.raises(ValueError, match="this form is heimdall rank"):
        c.parse(known["rank"], "heimdall run Demo/jets")
    assert c.parse(known["run"], "heimdall run Demo/jets --bogus").unknown == ["--bogus"]


def test_options_are_changed_and_taken_away(known):
    line = c.parse(known["run"], "heimdall run Demo/jets single --points p1 --rerun")
    assert c.compose(line.with_values("--points", ["p2"])) == "heimdall run Demo/jets single --points p2 --rerun"
    assert c.compose(line.with_values("--points", [])) == "heimdall run Demo/jets single --rerun"
    assert c.compose(line.without("--rerun", "--points").with_word(1, "")) == "heimdall run Demo/jets"
    assert "--points=-x" in c.compose(line.with_values("--points", ["-x"]))


def test_an_option_of_several_values_is_written_as_the_cli_takes_it(known):
    run, rank = c.Line(known["run"], ["A/e"]), c.Line(known["rank"], ["A/E/R"])
    assert c.compose(run.with_values("--keep", ["cache", "logs"])) == "heimdall run A/e --keep cache --keep logs"
    assert c.compose(run.with_values("-D", ["a=1", "b=x y"])) == "heimdall run A/e -D a=1 -D 'b=x y'"
    assert c.compose(rank.with_values("--within", ["q=1", "w=2"])) == "heimdall rank A/E/R --within q=1 w=2"


@pytest.mark.parametrize("name, say, do", [
    ("clean", "heimdall clean --plan", "heimdall clean --yes"),
    ("prune", "heimdall library prune", "heimdall library prune --yes"),
    ("archive", "heimdall library archive A --plan", "heimdall library archive A --yes"),
    ("build", "heimdall build --plan", "heimdall build"),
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
        ("New serial", "--new-serial"), ("Overwrite", "--overwrite")]                  # what replaces a Run, last
    assert c.answers(line, "no such configuration") == []


def test_an_option_means_here_what_it_means_to_the_command(known):
    """`--rerun=false` was made `--rerun false`, which is another request; `-Dkey=value` was no option at all."""
    line = c.parse(known["run"], "heimdall run Demo/jets -Derrand.events=10")
    assert line.values("-D") == ["errand.events=10"] and not line.unknown
    line = c.parse(known["run"], "heimdall run Demo/jets --rerun=false")
    assert line.unknown == ["--rerun=false"] and not line.has("--rerun")
