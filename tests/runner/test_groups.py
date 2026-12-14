"""The command groups (V487): `utils` and the `u-` groups, the moved commands' hidden aliases, the help's sections,
`heimdall help GROUP [command]`, and a stored argv in the group form."""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

from runner import cli, cli_parse, groups, runs
from runner.errors import HeimdallError

REPO = Path(__file__).resolve().parents[2]

#: Each moved command's least argv after its name.
LEAST = {"stats": ["A/E/R"], "rank": ["A/E/R"], "report": ["A/E/R"], "overlay": ["a.yoda"], "diff": ["A/E/R", "A/E/S"],
         "mark": ["A/E/R"], "reproduce": ["p.json"], "clean": ["X"], "context": [], "tools": [], "explain": ["k"],
         "check": [], "ls": [], "setup": ["d"], "recognise": [], "build": [], "image": [], "where": []}


def _commands():
    return cli_parse._described(cli_parse.parser())


def test_every_name_is_one_command_and_every_grouped_command_parses():
    commands = _commands()
    listed = [a.dest for a in commands._choices_actions]
    grouped = [name for names in groups.GROUPS.values() for name in names]
    assert len(grouped) == len(set(grouped)) == len(groups.GROUP_OF)
    assert not set(grouped) & set(listed) and set(groups.GROUPS) <= set(listed)
    assert set(grouped) <= set(commands.choices) and set(groups.MOVED) == set(LEAST) | {"stack"}
    assert all(commands.choices[n].prog == groups.spelled(n) for n in grouped)
    assert groups.spelled("stats") == "heimdall u-res stats" and groups.spelled("run") == "heimdall run"


@pytest.mark.parametrize("name", sorted(LEAST))
def test_a_moved_command_parses_in_its_group_and_is_refused_bare(name):
    group = groups.GROUP_OF[name]
    grouped = cli_parse.parse([group, name, *LEAST[name]])
    assert grouped.group == group and grouped.command == name and grouped.argv == [group, name, *LEAST[name]]
    with pytest.raises(HeimdallError, match=f"heimdall {name} is heimdall {group} {name} now"):
        cli_parse.parse([name, *LEAST[name]])


def test_the_stack_is_passed_on_in_its_group():
    args = cli_parse.parse(["u-env", "stack", "doctor", "--quick"])
    assert (args.command, args.rest, args.group) == ("stack", ["doctor", "--quick"], "u-env")


@pytest.mark.parametrize("argv, now", [(["stats", "A/E/R"], "heimdall u-res stats"), (["library", "verify"], "heimdall u-lib"),
                                        (["watch"], "heimdall runs -w"), (["stop", "x"], "heimdall runs -s"),
                                        (["cluster", "X.toml"], "heimdall run")])
def test_an_old_spelling_is_refused_naming_its_new_one(argv, now):
    with pytest.raises(HeimdallError, match="now") as refused:
        cli_parse.parse(argv)
    assert now in refused.value.message or now in (refused.value.hint or "")


def test_help_takes_a_command_a_group_or_both(capsys):
    assert cli.main(["help", "stats"]) == 0 and "usage: heimdall u-res stats" in capsys.readouterr().out
    assert cli.main(["help", "u-res", "stats"]) == 0 and "usage: heimdall u-res stats" in capsys.readouterr().out
    assert cli.main(["help", "u-lib"]) == 0 and "heimdall u-lib: " in capsys.readouterr().out
    assert cli.main(["help", "u-env", "stack"]) == 0 and "heimdall u-env stack: " in capsys.readouterr().out
    assert cli.main(["help", "u-res", "run"]) == 2 and "no command 'run' in u-res" in capsys.readouterr().err
    assert cli.main(["help", "run", "x"]) == 2


def test_again_reads_a_stored_stats_job_in_either_form():
    bare = runs.RunEntry.parse({"id": "x", "argv": ["stats", "A/E/R", "--worker", "x"]})
    grouped = runs.RunEntry.parse({"id": "y", "argv": ["u-res", "stats", "A/E/R", "--detach"]})
    assert runs.again(bare) == runs.again(grouped) == ["u-res", "stats", "A/E/R", "--detach"]
    assert runs.again(runs.RunEntry.parse({"id": "z", "argv": ["u-res", "rank", "A/E/R"]})) == []


def _says_alias(text: str, match) -> bool:
    """A line that names an old spelling as such: `once heimdall stop`, or the date the aliases went."""
    line = text[text.rfind("\n", 0, match.start()) + 1:text.find("\n", match.end())]
    return "2027-01-01" in line or "once `heimdall" in line


def test_no_old_spelling_is_left_in_the_framework_or_the_docs():
    """Every `heimdall <moved>` respelled (V487): the aliases' own table is the one place the old names stand."""
    old = re.compile(r"\bheimdall (?:" + "|".join([*groups.MOVED, "watch", "stop", "library"]) + r")(?![-\w/])")
    found = []
    for root in ("framework", "env", "docs/live", "docs/stable", "docs/reference"):
        for path in (REPO / root).rglob("*"):
            if path.is_file() and path.suffix in (".py", ".sh", ".bash", ".md", ".toml") and path.name != "groups.py":
                text = path.read_text(encoding="utf-8", errors="replace")
                found += [f"{path.relative_to(REPO)}: {m.group(0)}" for m in old.finditer(text) if not _says_alias(text, m)]
    found += [f"gjallarhorn.sh: {m.group(0)}" for m in old.finditer((REPO / "gjallarhorn.sh").read_text(encoding="utf-8"))]
    assert not found, "\n".join(found[:20])
