"""The commands' names (round 67.1): the help's sections, which are the console's pages; `library` and its actions; the
aliases; the view flags; and every old name refused, naming what it is now."""

from __future__ import annotations

import re

import pytest

from core.cli import commands as cli
from core.cli import groups, view
from core.cli import parse as cli_parse
from core.primitives.errors import HeimdallError
from core.ui import commands as pages

from conftest import REPO  # noqa: E402


def _commands():
    return cli_parse._described(cli_parse.parser())


def test_every_command_is_in_one_section_and_the_sections_are_the_consoles_pages():
    listed = [name for names in groups.SECTIONS.values() for name in names]
    assert len(listed) == len(set(listed)) and set(listed) == set(_commands().choices) - set(groups.GROUP_OF)
    assert set(groups.SECTIONS) == {*pages.RAIL, "this shell"}
    for page, names in pages.PAGES.items():
        assert {n for name in names for n in (groups.GROUP_OF.get(name, name),)} == set(groups.SECTIONS[page]), page


def test_every_name_is_one_command_spelled_whole():
    commands = _commands()
    assert set(groups.GROUP_OF) <= set(commands.choices) and not set(groups.OLD) & (set(commands.choices) - set(groups.GROUP_OF))
    assert all(commands.choices[n].prog == groups.spelled(n) for n in commands.choices if n not in groups.GROUPS)
    assert groups.spelled("verify") == "heimdall library verify" and groups.spelled("rank") == "heimdall rank"


def test_library_alone_lists_and_its_actions_parse():
    alone = cli_parse.parse(["library"])
    assert (alone.command, alone.group, alone.argv) == ("list", "library", ["library", "list"])
    assert cli_parse.parse(["library", "--json"]).argv == ["library", "list", "--json"]
    pruned = cli_parse.parse(["library", "prune", "--yes"])
    assert pruned.command == "prune" and pruned.yes and pruned.argv == ["library", "prune", "--yes"]
    with pytest.raises(HeimdallError, match="no command 'lsit' in library"):
        cli_parse.parse(["library", "lsit"])


@pytest.mark.parametrize("argv, now", [
    (["plot", "A/E/R"], "heimdall draw now"), (["stats", "A/E/R"], "heimdall draw -s now"), (["status"], "heimdall show now"),
    (["ls"], "heimdall show now"), (["sites"], "heimdall site test now"), (["verify"], "heimdall library verify now"),
    (["cluster", "X.toml"], "heimdall run"), (["utils", "check"], "heimdall utils check is heimdall check now"),
    (["utils", "ls"], "is heimdall show now"), (["u-res", "stats", "A/E/R"], "is heimdall draw -s now"),
    (["u-rec", "clean"], "is heimdall clean now"), (["u-lib", "prune", "--yes"], "is heimdall library prune now"),
    (["u-env", "stack", "doctor"], "is heimdall stack now"), (["u-env"], "its commands stand alone")])
def test_an_old_name_is_refused_naming_its_new_one(argv, now):
    with pytest.raises(HeimdallError) as refused:
        cli_parse.parse(argv)
    assert now in refused.value.message, refused.value.message


@pytest.mark.parametrize("argv, stands_for", [
    (["stop", "A/E/R"], ["runs", "-s", "A/E/R"]), (["stop", "A/E/R", "--force"], ["runs", "-s", "A/E/R", "--force"]),
    (["pause", "A/E/R"], ["runs", "-p", "A/E/R"]), (["resume", "A/E/R"], ["runs", "-r", "A/E/R"]),
    (["cancel", "A/E/R", "p1"], ["runs", "-c", "p1", "A/E/R"]), (["watch"], ["runs", "-w"]), (["watch", "R"], ["runs", "-w", "R"]),
    (["plan", "A/E", "one"], ["run", "A/E", "one", "--plan"]), (["plan", "A/E", "--why"], ["run", "A/E", "--why"])])
def test_an_alias_is_its_commands_words(argv, stands_for):
    args = cli_parse.parse(argv)
    assert args.argv == stands_for and args.command == stands_for[0]


@pytest.mark.parametrize("typed", ["-p", "--p", "--plain"])
def test_a_view_flag_counts_right_after_heimdall_alone(typed):
    assert cli_parse.parse([typed, "runs", "-p", "A/E/R"]).argv == ["runs", "-p", "A/E/R"] and view.asked() == "plain"
    assert not cli_parse.parse(["runs", "-p", "A/E/R"]).plain and view.asked() is None
    with pytest.raises(HeimdallError) as refused:
        cli_parse.parse(["runs", "--plain"])
    assert refused.value.hint == "heimdall --plain runs …"
    assert cli_parse.parse(["site", "do", "lab", "--", "--plain", "runs"]).rest[-2:] == ["--plain", "runs"]
    with pytest.raises(HeimdallError, match="one or the other"):
        cli_parse.parse([typed, "-d", "runs"])


def test_off_a_terminal_a_view_is_plain_unless_the_dashboard_is_asked_for(monkeypatch):
    monkeypatch.setattr(view, "on_terminal", lambda: False)
    assert view.view() == "plain" and view.view("console", live=True) == "plain"
    with view.asking("dashboard"):
        assert view.view() == "dashboard" and view.view(live=True) == "plain"
    monkeypatch.setattr(view, "on_terminal", lambda: True)
    assert view.view() == "dashboard" and view.view("console", live=True) == "console"
    with view.asking("plain"):
        assert view.view("console") == "plain"
    assert view.asked() is None


def test_help_takes_a_command_or_library_and_an_action(capsys):
    assert cli.main(["help", "rank"]) == 0 and "usage: heimdall rank" in capsys.readouterr().out
    assert cli.main(["help", "library"]) == 0 and "heimdall library: " in capsys.readouterr().out
    assert cli.main(["help", "library", "prune"]) == 0 and "usage: heimdall library prune" in capsys.readouterr().out
    assert cli.main(["help", "prune"]) == 0 and "usage: heimdall library prune" in capsys.readouterr().out
    assert cli.main(["help", "stack"]) == 0 and "heimdall stack: " in capsys.readouterr().out
    assert cli.main(["help", "stats"]) == 2 and "heimdall draw -s now" in capsys.readouterr().err
    assert cli.main(["help", "run", "x"]) == 2


#: The files that name an old spelling as such: the table itself, and the history of the names; and `formats.py`, whose
#: bytes every rt2yd identity holds (`standard/tools/rt2yd/render.py`): a comment changed there would run them all again.
SAYS_OLD = ("groups.py", "INVENTORY.toml", "history.md", "commands.md", "formats.py")


def test_no_old_spelling_is_left_in_the_framework_or_the_docs():
    old = re.compile(r"\bheimdall (?:" + "|".join([*groups.OLD, *groups.OLD_GROUPS]) + r")(?![-\w/])")
    found = []
    for root in ("framework", "env", "recipes", "docs/live", "docs/stable", "docs/reference"):
        for path in (REPO / root).rglob("*"):
            if path.is_file() and path.suffix in (".py", ".sh", ".bash", ".md", ".toml", ".def") and path.name not in SAYS_OLD \
                    and "decisions" not in path.parts:
                text = path.read_text(encoding="utf-8", errors="replace")
                found += [f"{path.relative_to(REPO)}: {m.group(0)}" for m in old.finditer(text)]
    found += [f"gjallarhorn.sh: {m.group(0)}" for m in old.finditer((REPO / "gjallarhorn.sh").read_text(encoding="utf-8"))]
    assert not found, "\n".join(found[:20])


@pytest.mark.parametrize("argv", [["library", "prune", "--ye"], ["run", "Demo/jets", "--over"], ["records", "clean", "--rec"], ["build", "--conf"],
                                  ["runs", "--wat"], ["show", "--js"]])
def test_an_option_is_given_by_its_whole_name(argv, capsys):
    """argparse took any beginning of one: `prune --ye` deleted where the console, seeing no --yes, asked for a plan."""
    with pytest.raises((SystemExit, HeimdallError)):
        cli_parse.parse(argv)
    assert cli_parse.parse(["library", "prune", "--yes"]).yes
