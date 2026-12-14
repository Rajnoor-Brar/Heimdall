"""One command line: every command is the runner's (build, help, stack and the
shell verbs too), described, with did-you-mean, `--plan` and `-D` where they belong, `--plain`
anywhere, and record ids in messages only as "(see V93)" ."""

from __future__ import annotations

import ast
import os
import re
import subprocess
from pathlib import Path

import pytest

from runner import cli, cli_parse, cli_plot, groups
from runner.errors import HeimdallError

REPO = Path(__file__).resolve().parents[2]
HEIMDALL = REPO / "framework" / "bin" / "heimdall"


def run(*args, **env) -> subprocess.CompletedProcess:
    return subprocess.run([str(HEIMDALL), *args], capture_output=True, text=True, encoding="utf-8", timeout=120,
                          env={**os.environ, **env})


def test_an_unknown_command_gets_the_nearest():
    done = run("rn")
    assert done.returncode == 2 and "no command 'rn'" in done.stderr and "did you mean 'run'" in done.stderr


@pytest.mark.parametrize("gone", ["doctor", "make"])
def test_a_removed_command_is_an_unknown_one(gone):
    """Scorched earth: no table remembers a removed command's new place; it gets what any unknown word gets."""
    assert not hasattr(cli_parse, "MOVED")
    with pytest.raises(HeimdallError) as caught:
        cli_parse.parse([gone])
    assert caught.value.message == f"no command '{gone}'" and "stack doctor" not in str(caught.value.hint)


def test_every_command_has_a_description_and_heimdall_help_shows_it(capsys):
    top = cli_parse.parser()
    commands = cli_parse._described(top)
    assert all(p.description for p in commands.choices.values())
    assert cli.main(["help", "run"]) == 0 and "Plan and run a configuration." in capsys.readouterr().out
    assert cli.main(["help", "stack"]) == 0 and "heimdall u-env stack build" in capsys.readouterr().out
    assert cli.main(["help", "rn"]) == 2 and "did you mean 'run'" in capsys.readouterr().err


def test_build_parses_its_own_options():
    """argparse, not bash: -j wants a number; --tests is the framework's."""
    done = run("utils", "build", "-j")
    assert done.returncode == 2 and "-j" in done.stderr and "expected one argument" in done.stderr
    with pytest.raises(HeimdallError, match=r"--tests builds Heimdall's C\+\+ tests"):
        cli.cmd_build(cli_parse.parse(["utils", "build", "--tests"]))
    assert "--framework" in run("utils", "build", "--help").stdout


def test_the_shell_verbs_say_to_source_setup():
    done = run("refresh", HEIMDALL_ENV_LOADED="")
    assert done.returncode == 2 and "gjallarhorn.sh's shell function" in done.stderr and "source " in done.stderr


def test_plain_and_plan_anywhere():
    args = cli_parse.parse(["--plain", "run", "Demo/jets", "--plan", "pdf"])
    assert args.plain and args.plan and args.configuration == "pdf"
    assert cli_parse.parse(["status", "-D", "errand.events=10"]).overrides == ["errand.events=10"]
    assert cli_parse.parse(["utils", "check", "-D", "errand.events=10"]).overrides == ["errand.events=10"]
    assert cli_parse.parse(["u-rec", "clean", "-D", "errand.events=10", "--plan"]).overrides == ["errand.events=10"]


def test_check_plans_what_the_set_run_would(capsys):
    assert cli.main(["utils", "check", "Demo/jets", "-D", "errand.events=10"]) == 0
    assert cli.main(["utils", "check", "Demo/jets", "-D", "errand.eventz=10"]) == 2
    assert "unknown key 'eventz'" in capsys.readouterr().out


def test_record_ids_in_messages_follow_their_explanation():
    """an error is read without the decision notes; an id, when there is one, comes last as "(see V93)"."""
    roots = [REPO / "framework" / "runner", REPO / "framework" / "plot", REPO / "framework" / "tools"]
    bad = []
    for path in sorted(p for root in roots for p in root.rglob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call) and getattr(node.func, "id", getattr(node.func, "attr", "")) == "HeimdallError":
                text = " ".join(s.value for s in ast.walk(node) if isinstance(s, ast.Constant) and isinstance(s.value, str))
                for found in re.finditer(r"\b[VCLU]\d{1,3}\b", text):
                    if not re.search(r"\(see [^()]*$", text[:found.start()]):
                        bad.append(f"{path.relative_to(REPO)}:{node.lineno}: {found.group(0)}")
    assert not bad, "record ids not as (see …):\n  " + "\n  ".join(bad)


def test_d_is_the_one_override_on_every_command_that_reads_an_errand_file():
    """-D/--define KEY=VALUE, declared once (cli_parse.add_overrides); --set is unknown."""
    import pytest
    for argv in (["run", "X"], ["status", "X"], ["u-rec", "clean", "X"], ["utils", "check", "X"], ["run", "X", "--with", "slurm"]):
        assert cli_parse.parse([*argv, "-D", "a=b", "--define", "c=d"]).overrides == ["a=b", "c=d"]
        with pytest.raises(SystemExit):
            cli_parse.parse([*argv, "--set", "a=b"])


def test_keep_is_one_flag_whose_words_are_each_commands_own_and_plain_is_global():
    """--keep WHAT, declared once (cli_parse.add_keep): a word another command takes is refused naming it; --plain parses
    anywhere, though only the top parser declares it."""
    import pytest
    from runner.errors import HeimdallError
    assert cli_plot.kept_words(cli_parse.parse(["run", "X", "--keep", "logs,work"])) == {"logs", "work"}
    assert cli_parse.parse(["run", "X", "--plain"]).plain and cli_parse.parse(["runs", "--plain"]).plain
    with pytest.raises(HeimdallError, match="--keep style is plot's"):
        cli._ask_keep(cli_parse.parse(["run", "X", "--keep", "style"]))
    with pytest.raises(HeimdallError, match="--keep work is run's"):
        cli._ask_keep(cli_parse.parse(["plot", "A/E/R", "--keep", "work"]))
    cli._ask_keep(cli_parse.parse(["plot", "A/E/R", "--with", "A/E", "--keep", "style"]))   # style: plot's, no run keep
    assert "style" not in cli.paths.keep()


def test_plan_is_the_one_look_and_yes_the_one_confirm():
    """--plan says what a command would do, --yes does what it would ask; --list only lists (recognise); no
    --dry-run, --apply or --confirm anywhere."""
    import pytest
    for argv in (["run", "X"], ["u-res", "report", "A/E/R"], ["u-rec", "clean", "X"], ["u-lib", "prune"], ["run", "X", "--with", "slurm"],
                 ["utils", "build"], ["plot", "A/E/R"], ["u-res", "stats", "A/E/R"]):
        assert cli_parse.parse([*argv, "--plan"]).plan is True
        with pytest.raises(SystemExit):
            cli_parse.parse([*argv, "--dry-run"])
    commands = next(a for a in cli_parse.parser()._actions if a.dest == "command").choices
    having = lambda option: {name for name, sub in commands.items()
                             if any(option in a.option_strings for a in sub._actions)}
    assert having("--yes") == {"clean", "prune", "adopt", "archive", "reinstate", "setup", "bifrost", "runs",
                                  "retrieve"}
    assert having("--list") == {"recognise", "hepdata"}                 # hepdata: a saved record's objects (round 51)
    assert not having("--dry-run") | having("--apply") | having("--confirm")


def test_the_machine_commands_live_under_stack_and_build(monkeypatch):
    """`heimdall u-env stack doctor` and `stack status` are the stack's checks, `heimdall utils build --framework docs` the
    docs' build: `doctor`, `make` and `status --stack` are gone (test_a_removed_command_is_an_unknown_one)."""
    with pytest.raises(SystemExit):
        cli_parse.parse(["status", "--stack"])
    seen = {}
    monkeypatch.setattr(cli.doctormod, "main", lambda **kw: seen.update(kw) or 0)
    assert cli.cmd_stack(cli_parse.parse(["u-env", "stack", "doctor", "--quick"])) == 0
    assert seen == {"quick": True, "record_it": False, "show_matrix": False}

    class Exec(Exception):
        pass

    def execvp(name, argv):
        raise Exec(argv)
    monkeypatch.setattr(cli.os, "execvp", execvp)
    monkeypatch.setattr(cli.shutil, "which", lambda name: "/usr/bin/make")
    with pytest.raises(Exec) as done:
        cli.cmd_build(cli_parse.parse(["utils", "build", "--framework", "docs", "--plan", "-j", "2"]))
    argv = done.value.args[0]
    assert argv[:2] == ["make", "-C"] and argv[3:] == ["--no-print-directory", "-j", "2", "-n", "docs"]


def test_a_run_request_is_read_once_and_frozen():
    """RunRequest.of reads the parsed command line once; the request is frozen, hashable, and varied by replace."""
    import dataclasses
    from runner.request import RunRequest
    request = RunRequest.of(cli_parse.parse(["run", "X", "-D", "a=b", "--rerun"]))
    assert request.overrides == ("a=b",) and request.rerun is True and request.command == "run"
    assert hash(request) == hash(dataclasses.replace(request))
    with pytest.raises(dataclasses.FrozenInstanceError):
        request.rerun = False
    assert RunRequest.of(cli_parse.parse(["run", "X", "--rerun-since", "12.5"])).rerun == 12.5
    with pytest.raises(HeimdallError, match="heimdall cluster is heimdall run … --with slurm now"):   # the old command: refused
        cli_parse.parse(["cluster", "X", "--points", "1"])
    clustered = cli_parse.parse(["run", "X", "--with", "slurm", "--points", "1"])
    assert (clustered.command, clustered.via, clustered.points, clustered.config) == ("run", "slurm", "1", "X")


def test_the_command_set():
    """The audit's commands, the library's four and the archive's two (u-lib, V487, V488), and the groups' words; the shell verbs aside. Each command has its handler in HANDLERS, by its name, and _main
    calls it: no branch a command, and the parser binds none. A group's word has none: parse reads past it."""
    commands = next(a for a in cli_parse.parser()._actions if a.dest == "command").choices
    assert set(commands) - {"refresh", "quit", "cd"} == {
        "run", "plot", "stats", "report", "rank", "overlay", "diff", "runs", "status", "show", "log", "mark",
        "list", "verify", "prune", "adopt", "archive", "reinstate", "clean", "check", "ls", "explain", "help", "context",
        "docs", "where", "setup", "tools", "build", "stack", "image", "bifrost", "recognise", "reproduce",
        "site", "sites", "retrieve", "unify", "hepdata", *groups.GROUPS}         # round 46 P11: a work dir's twins; round 51: hepdata
    assert set(cli.HANDLERS) == set(commands) - set(groups.GROUPS) and all(map(callable, cli.HANDLERS.values()))
    assert not any(sub.get_default("handler") for sub in commands.values())
    assert cli.HANDLERS[cli_parse.parse(["run", "X"]).command] is cli.cmd_run
    assert cli.HANDLERS[cli_parse.parse(["u-env", "stack", "doctor"]).command] is cli.cmd_stack
    assert cli.HANDLERS[cli_parse.parse(["refresh"]).command] is cli.cmd_shell_verb                # passed on, unparsed
    source = (REPO / "framework" / "runner" / "cli.py").read_text(encoding="utf-8")
    assert source.count("if args.command") < 5 and source.count("getattr(args") < 10


@pytest.mark.skipif(not os.environ.get("HEIMDALL"), reason="the stack's environment: work.mk is under $HEIMDALL")
def test_a_work_dir_build_says_what_it_makes_before_make_runs(scratch, monkeypatch, capsys):
    work = scratch / "w"
    (work / "modules" / "P" / "Rivet").mkdir(parents=True)
    (work / "Makefile").write_text((Path(cli.__file__).parents[1] / "templates" / "work" / "Makefile").read_text(encoding="utf-8"),
                                   encoding="utf-8")
    (work / "modules" / "P" / "T.cc").write_text("int main() { return 0; }\n", encoding="utf-8")
    (work / "modules" / "P" / "Rivet" / "P_X.cc").write_text("// a plugin\n", encoding="utf-8")
    monkeypatch.setattr("runner.paths.work_root", lambda: work)

    class Exec(Exception):
        pass

    def execvp(name, argv):
        raise Exec(argv)
    monkeypatch.setattr(cli.os, "execvp", execvp)
    with pytest.raises(Exec):
        cli.cmd_build(cli_parse.parse(["utils", "build", "-j", "2"]))
    assert capsys.readouterr().err == "build: 1 module program(s) and 1 Rivet plugin(s), make -j 2; what is up to date is not made again\n"
    assert not (work / "build" / "P").exists()                                        # nothing compiled to count
    with pytest.raises(Exec):
        cli.cmd_build(cli_parse.parse(["utils", "build", "--plan"]))
    assert capsys.readouterr().err == ""                                               # --plan is make -n's own


def test_run_s_help_says_a_sweep_is_a_queue_on_a_terminal_and_one_process_without(capsys):
    with pytest.raises(SystemExit):
        cli_parse.parse(["run", "--help"])
    text = " ".join(capsys.readouterr().out.split())
    assert "a sweep of runs ([errand].sweep_runs) is a queue: a job, an entry in heimdall runs and a log a configuration" in text
    assert "With --plain, a pipe, cron, a Slurm job or HEIMDALL_DETACH=never, it runs in this process: a sweep is one job" in text


def test_working_is_a_flag_of_plot_and_on_only_inside_the_command():
    """Round 35 P7d.2: `plot --working` sets the drawing's "working" for that command alone; a mode, not a preference."""
    from runner import plot_figures
    assert cli_parse.parse(["plot", "A/E/R", "--working"]).working
    assert not cli_parse.parse(["plot", "A/E/R"]).working
    assert "working" in cli_parse.NOT_PREFERENCES
    seen = []
    old = cli.HANDLERS["plot"]
    cli.HANDLERS["plot"] = lambda args: seen.append(plot_figures.drawing_settings({"workers": 2})) or 0
    try:
        cli._main(["plot", "A/E/R", "--working", "--plain"])
        cli._main(["plot", "A/E/R", "--plain"])
    finally:
        cli.HANDLERS["plot"] = old
    assert seen == [{"workers": 2, "working": True}, {"workers": 2}]
    assert plot_figures.WORKING.get() is False


def test_a_retired_flag_is_refused_naming_what_took_its_place():
    """Round 50 P2.1: a removed flag gets its own line, not argparse's bare error: --no-stat-bars names the strata view (round
    50 P2.1), run's submission flags name heimdall runs and utils sites (round 47)."""
    for argv in (["u-res", "stats", "A/E"], ["plot", "A/E/R"], ["u-res", "report", "A/E/R"]):
        with pytest.raises(HeimdallError, match="--no-stat-bars is gone .*strata view"):
            cli_parse.parse([*argv, "--no-stat-bars"])
    with pytest.raises(HeimdallError, match=r"heimdall runs JOB\|<A>/<E>/<R> shows a submission"):
        cli_parse.parse(["run", "--status", "7"])
    with pytest.raises(HeimdallError, match="heimdall utils sites --probe"):
        cli_parse.parse(["run", "--probe-wait=5"])
    with pytest.raises(SystemExit):
        cli_parse.parse(["u-res", "stats", "A/E", "--no-such-flag"])               # any other unknown flag: argparse's error
