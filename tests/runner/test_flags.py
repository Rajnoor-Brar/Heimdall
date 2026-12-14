"""A run TOML's [heimdall] (V188, V190): the preference switches it gives the commands that read it, the command
line over them; modes, targets, selections and the study's own settings refused, with why."""

from __future__ import annotations

import pytest

from runner import cli_parse
from runner.errors import HeimdallError

FILE = """[file]
{extra}
[errand]
name    = "f"
assignment = "Demo"

[heimdall]
journal = true
keep    = ["work"]

[heimdall.run]
rerun = true
wait  = true

[heimdall.plot]
detach = true
"""


def written(tmp_path, text: str, name: str = "f.toml") -> str:
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return str(path)


def flagged(argv: list[str]):
    args = cli_parse.parse(argv)
    return args, cli_parse.config_flags(args)


def test_a_file_gives_the_command_its_preferences_and_the_command_line_wins(tmp_path):
    path = written(tmp_path, FILE.format(extra=""))
    args, given = flagged(["run", path])
    assert (args.journal, args.keep, args.rerun, args.wait) == (True, ["work"], True, True)
    assert given == ["--journal", "--keep work", "--rerun", "--wait"]
    args, given = flagged(["run", path, "--keep", "logs"])
    assert args.keep == ["logs"] and "--keep work" not in given
    args, _ = flagged(["plot", path])
    assert args.detach and not hasattr(args, "rerun")                       # plot's own; run's left to run


def test_an_import_gives_its_flags_the_file_its_own_over_them(tmp_path):
    common = written(tmp_path, '[file]\n\n[heimdall]\nplain = true\njournal = false\n', "common.toml")
    path = written(tmp_path, FILE.format(extra=f'import = ["{common}"]'))
    args, _ = flagged(["run", path])
    assert args.plain and args.journal                                       # the file's journal over the import's


def test_every_option_is_a_preference_or_says_why_it_is_not():
    """Each option of a command that reads a config is a preference a file may set, or has its reason."""
    dests = {action.dest for options in cli_parse._options().values() for action in options.values()}
    assert set(cli_parse.PREFERENCES) <= dests
    assert not dests - set(cli_parse.PREFERENCES) - set(cli_parse.NOT_PREFERENCES)


@pytest.mark.parametrize("table, message", [
    ('[heimdall]\njournl = true\n', "no command that reads a config has that option"),
    ('[heimdall.run]\ndraw = "x"\n', "heimdall run has no such option"),
    ('[heimdall.runs]\nplain = true\n', "no such command reads a config"),
    ('[heimdall]\njournal = "yes"\n', "is a switch: true or false"),
    ('[heimdall.run]\nset = ["errand.events=1"]\n', "heimdall run has no such option"),
    ('[heimdall.run]\nplan = true\n', "a mode"),
    ('[heimdall.run]\nforce = true\n', "a mode"),
    ('[heimdall.run]\nvia = "slurm"\n', r"\[run\] with"),
    ('[heimdall.watch]\nfile = "status.jsonl"\n', "no such command reads a config"),
    ('[heimdall.run]\npoints = "1"\n', "a selection"),
    ('[heimdall]\nsets = "totality"\n', "a selection"),
    ('[heimdall.run]\nno_plot = true\n', "heimdall run has no such option"),
    ('[heimdall.run]\nmark = "x"\n', r"the study's own setting"),
])
def test_what_heimdall_refuses(tmp_path, table, message):
    path = written(tmp_path, f'[file]\n\n[errand]\nname = "f"\nassignment = "Demo"\n\n{table}')
    with pytest.raises(HeimdallError, match=message):
        flagged(["run", path])


def test_the_study_s_own_settings_point_to_run(tmp_path):
    path = written(tmp_path, '[file]\n\n[errand]\nname = "f"\nassignment = "Demo"\n\n[heimdall]\nmark = "x"\n')
    with pytest.raises(HeimdallError) as caught:
        flagged(["run", path])
    assert "a configuration's mark key" in caught.value.hint


def test_queued_to_is_a_preference_false_is_none_and_the_command_line_wins(tmp_path):
    """`[heimdall.run] queued_to` gives `--queued-to` its value (a run in any form); `false` is none; a typed
    `--queued-to` or `-D heimdall.run.queued_to=false` is over it; a worker never takes it from the file."""
    base = '[file]\n\n[errand]\nname = "f"\nassignment = "Demo"\n\n'
    path = written(tmp_path, base + '[heimdall.run]\nqueued_to = 2\n')
    args, given = flagged(["run", path])
    assert args.queued_to == "2" and given == ["--queued-to 2"] and args.from_file == {"queued_to"}
    assert flagged(["run", path, "--queued-to", "3"])[0].queued_to == "3"
    args, given = flagged(["run", path, "-D", "heimdall.run.queued_to=false"])
    assert args.queued_to is False and given == []
    assert flagged(["run", path, "--worker", "x"])[0].queued_to is None
    args, _ = flagged(["run", written(tmp_path, base + '[heimdall.run]\nqueued_to = "id:e17e"\n', "g.toml")])
    assert args.queued_to == "id:e17e"
    assert flagged(["run", written(tmp_path, base + '[heimdall.run]\nqueued_to = false\n', "h.toml")])[0].queued_to is False


@pytest.mark.parametrize("table, snake, then", [('[heimdall.run]\nqueued-to = 2\n', "queued_to", None),
                                                ('[heimdall]\nhead-to-head = "all"\n', "head_to_head", "the study's own setting")])
def test_a_dashed_key_is_refused_naming_its_snake_case_form(tmp_path, table, snake, then):
    """`queued-to` is refused naming `queued_to`; written so, a key is read as any other: taken, or refused for its own reason."""
    base = '[file]\n\n[errand]\nname = "f"\nassignment = "Demo"\n\n'
    with pytest.raises(HeimdallError, match="a \\[heimdall\\] key is written in snake_case") as caught:
        flagged(["run", written(tmp_path, base + table)])
    assert caught.value.hint == f"did you mean '{snake}'?"
    fixed = written(tmp_path, base + table.replace(snake.replace("_", "-"), snake), "g.toml")
    if then is None:
        assert flagged(["run", fixed])[0].queued_to == "2"
    else:
        with pytest.raises(HeimdallError, match=then):
            flagged(["run", fixed])


def test_priority_is_a_preference_taken_beside_queued_to(tmp_path):
    base = '[file]\n\n[errand]\nname = "f"\nassignment = "Demo"\n\n'
    args, given = flagged(["run", written(tmp_path, base + '[heimdall.run]\nqueued_to = 2\npriority = true\n')])
    assert args.queued_to == "2" and args.priority is True and args.from_file == {"queued_to", "priority"}
    assert "--priority" in given
