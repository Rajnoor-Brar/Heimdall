"""A run TOML's [heimdall] (V188, V190): the preference switches it gives the commands that read it, the command
line over them; modes, targets, selections and the study's own settings refused, with why."""

from __future__ import annotations

import pytest

from core.cli import parse as cli_parse
from core.primitives.errors import HeimdallError

FILE = """[file]
{extra}
[errand]
name    = "f"
assignment = "Demo"

[heimdall]
plain = true
keep  = ["cache"]

[heimdall.run]
rerun = true
wait  = true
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
    assert (args.rerun, args.wait) == (True, True) and not hasattr(args, "keep")     # keep is plot's (V697)
    assert given == ["--plain", "--rerun", "--wait"]
    args, given = flagged(["plot", path])
    assert args.keep == ["cache"] and given == ["--plain", "--keep cache"] and not hasattr(args, "rerun")
    args, given = flagged(["plot", path, "--keep", "style"])
    assert args.keep == ["style"] and given == ["--plain"]


def test_an_import_gives_its_flags_the_file_its_own_over_them(tmp_path):
    common = written(tmp_path, '[file]\n\n[heimdall.run]\nrerun = false\nwait = false\n', "common.toml")
    path = written(tmp_path, FILE.format(extra=f'import = ["{common}"]'))
    args, _ = flagged(["run", path])
    assert args.rerun and args.wait                                          # the file's over the import's


def test_every_option_is_a_preference_or_says_why_it_is_not():
    """Each option of a command that reads a config is a preference a file may set, or has its reason."""
    dests = {action.dest for options in cli_parse._options().values() for action in options.values()}
    assert set(cli_parse.PREFERENCES) <= dests
    assert not dests - set(cli_parse.PREFERENCES) - set(cli_parse.NOT_PREFERENCES)


@pytest.mark.parametrize("table, message", [
    ('[heimdall]\nrerunn = true\n', "no command that reads a config has that option"),
    ('[heimdall.run]\ndraw = "x"\n', "heimdall run has no such option"),
    ('[heimdall.runs]\nplain = true\n', "no such command reads a config"),
    ('[heimdall]\nrerun = "yes"\n', "is a switch: true or false"),
    ('[heimdall]\njournal = true\n', "every event is in the Run's logstreams"),
    ('[heimdall.run]\nkeep = ["work"]\n', "until round 66"),
    ('[heimdall.run]\nset = ["errand.events=1"]\n', "heimdall run has no such option"),
    ('[heimdall.run]\nplan = true\n', "a mode"),
    ('[heimdall.run]\nforce = true\n', "a Slurm site's"),
    ('[heimdall.run]\nvia = "slurm"\n', "G25's"),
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


def test_queued_to_and_priority_are_refused_naming_g25(tmp_path):
    """Once preferences of a run's queue (V486); the queue is G25's now (Q4 a)."""
    base = '[file]\n\n[errand]\nname = "f"\nassignment = "Demo"\n\n'
    for key in ("queued_to = 2", "priority = true"):
        with pytest.raises(HeimdallError, match="G25's"):
            flagged(["run", written(tmp_path, base + f"[heimdall.run]\n{key}\n")])


@pytest.mark.parametrize("table, snake, then", [('[heimdall]\nhead-to-head = "all"\n', "head_to_head", "the study's own setting")])
def test_a_dashed_key_is_refused_naming_its_snake_case_form(tmp_path, table, snake, then):
    """`head-to-head` is refused naming `head_to_head`; written so, a key is read as any other: refused for its own reason."""
    base = '[file]\n\n[errand]\nname = "f"\nassignment = "Demo"\n\n'
    with pytest.raises(HeimdallError, match="a \\[heimdall\\] key is written in snake_case") as caught:
        flagged(["run", written(tmp_path, base + table)])
    assert caught.value.hint == f"did you mean '{snake}'?"
    fixed = written(tmp_path, base + table.replace(snake.replace("_", "-"), snake), "g.toml")
    with pytest.raises(HeimdallError, match=then):
        flagged(["run", fixed])
