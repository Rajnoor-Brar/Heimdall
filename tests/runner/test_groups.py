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
def test_a_moved_command_parses_alike_in_its_group_and_bare(name):
    group = groups.GROUP_OF[name]
    grouped = cli_parse.parse([group, name, *LEAST[name]])
    bare = cli_parse.parse([name, *LEAST[name]])
    assert grouped.group == bare.group == group and grouped.command == bare.command == name
    assert vars(grouped) == vars(bare)
    assert grouped.argv == [group, name, *LEAST[name]] == groups.canonical([name, *LEAST[name]])


def test_the_stack_is_passed_on_in_its_group():
    args = cli_parse.parse(["u-env", "stack", "doctor", "--quick"])
    assert (args.command, args.rest, args.group) == ("stack", ["doctor", "--quick"], "u-env")


def test_an_alias_says_its_new_spelling_on_a_terminal_only_and_never_in_a_worker(monkeypatch, capsys):
    monkeypatch.setattr(sys.stderr, "isatty", lambda: True, raising=False)
    cli_parse.parse(["stats", "A/E/R"])
    assert capsys.readouterr().err == "now heimdall u-res stats (the old name goes on 2027-01-01)\n"
    cli_parse.parse(["u-res", "stats", "A/E/R"])
    cli_parse.parse(["stats", "A/E/R", "--worker", "x"])
    assert capsys.readouterr().err == ""
    cli_parse.parse(["library", "verify"])
    assert "now heimdall u-lib verify" in capsys.readouterr().err
    cli_parse.parse(["watch"])
    assert "now heimdall runs -w" in capsys.readouterr().err
    monkeypatch.setattr(sys.stderr, "isatty", lambda: False, raising=False)
    cli_parse.parse(["stats", "A/E/R"])
    assert capsys.readouterr().err == ""


def test_the_library_s_actions_are_u_lib_s_commands():
    args = cli_parse.parse(["library", "prune", "A", "--yes"])
    assert (args.command, args.group, args.scope, args.yes) == ("prune", "u-lib", "A", True)
    assert args.argv == ["u-lib", "prune", "A", "--yes"]
    assert cli.HANDLERS["adopt"] is cli.cmd_library
    with pytest.raises(HeimdallError, match="heimdall library is heimdall u-lib now"):
        cli_parse.parse(["library"])
    with pytest.raises(HeimdallError, match="no command 'list'") as refused:
        cli_parse.parse(["list"])
    assert refused.value.hint == "did you mean 'heimdall u-lib list'?"
    with pytest.raises(SystemExit):
        cli_parse.parse(["u-lib", "list", "--yes"])               # --yes is prune's and adopt's


def test_a_bare_group_lists_its_commands_and_a_wrong_one_is_refused(capsys):
    with pytest.raises(SystemExit):
        cli_parse.parse(["u-res"])
    out = capsys.readouterr().out
    assert out.startswith("heimdall u-res: results") and all(f"\n  {n} " in out for n in groups.GROUPS["u-res"])
    with pytest.raises(HeimdallError, match="no command 'stat' in u-res") as refused:
        cli_parse.parse(["u-res", "stat"])
    assert "stats" in refused.value.hint


def test_the_help_lists_the_top_level_then_a_section_a_group_and_no_alias(capsys):
    assert cli.main(["--plain", "help"]) == 0
    out = capsys.readouterr().out
    listing, _, sections = out.partition("\nheimdall utils:")
    assert re.search(r"^\s+u-res\s+results", listing, re.M) and re.search(r"^\s+run\s+plan and run", listing, re.M)
    assert not re.search(r"^\s+(stats|watch|stop|library|list)\s", listing, re.M)
    assert all(f"heimdall {g}:" in out for g in groups.GROUPS) and "\n  archive " in sections


def test_help_takes_a_command_a_group_or_both(capsys):
    assert cli.main(["help", "stats"]) == 0 and "usage: heimdall u-res stats" in capsys.readouterr().out
    assert cli.main(["help", "u-res", "stats"]) == 0 and "usage: heimdall u-res stats" in capsys.readouterr().out
    assert cli.main(["help", "u-lib"]) == 0 and "heimdall u-lib: " in capsys.readouterr().out
    assert cli.main(["help", "u-env", "stack"]) == 0 and "heimdall u-env stack: " in capsys.readouterr().out
    assert cli.main(["help", "u-res", "run"]) == 2 and "no command 'run' in u-res" in capsys.readouterr().err
    assert cli.main(["help", "run", "x"]) == 2


def test_canonical_and_command_of_read_either_form():
    assert groups.canonical(["--plain", "rank", "A"]) == ["--plain", "u-res", "rank", "A"]
    assert groups.canonical(["run", "X"]) == ["run", "X"] and groups.canonical(["u-res", "stats"]) == ["u-res", "stats"]
    assert groups.canonical(["library", "adopt", "A/E/R"]) == ["u-lib", "adopt", "A/E/R"]
    assert [groups.command_of(a) for a in (["stats"], ["u-res", "stats"], ["run", "X"], ["u-res"], [])] == \
        ["stats", "stats", "run", None, None]


def test_again_reads_a_stored_stats_job_in_either_form():
    bare = runs.RunEntry.parse({"id": "x", "argv": ["stats", "A/E/R", "--worker", "x"]})
    grouped = runs.RunEntry.parse({"id": "y", "argv": ["u-res", "stats", "A/E/R", "--detach"]})
    assert runs.again(bare) == runs.again(grouped) == ["u-res", "stats", "A/E/R", "--detach"]
    assert runs.again(runs.RunEntry.parse({"id": "z", "argv": ["u-res", "rank", "A/E/R"]})) == []


def _says_alias(text: str, match) -> bool:
    """A line that names an old spelling as such: `once heimdall stop`, or the date the aliases go."""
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
