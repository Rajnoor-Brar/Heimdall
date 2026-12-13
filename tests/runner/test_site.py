"""Heimdall's role on a Slurm site (runner/site.py, doc:cluster): a login node, a compute node or a
workstation, and what a login node sends to Slurm. Himinbjorg is the test's own folder; sbatch is a stub first on
PATH that records its call and prints a job id; nothing is built or submitted."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from runner import bifrost, cli, cli_parse, paths, site
from runner.errors import HeimdallError

REPO = Path(__file__).resolve().parents[2]
TEMPLATE = (REPO / "recipes" / "machine.template.toml").read_text(encoding="utf-8")
CLUSTER = '\n[slurm]\naccount = "gen"\npartition = "day"\nsbatch = ["--exclude=n76"]\nsetup = ["module load x"]\n'


@pytest.fixture
def machine(tmp_path, monkeypatch):
    """A Himinbjorg with the template's machine.toml; no Slurm job around; a stub sbatch."""
    root, bin_ = tmp_path / "Himinbjorg", tmp_path / "bin"
    root.mkdir()
    bin_.mkdir()
    (root / "machine.toml").write_text(TEMPLATE, encoding="utf-8")
    (bin_ / "sbatch").write_text('#!/bin/bash\necho "sbatch $*" >> "$STUBLOG"\necho 4321\n', encoding="utf-8")
    (bin_ / "sbatch").chmod(0o755)
    monkeypatch.setenv("HIMINBJORG", str(root))
    monkeypatch.setenv("STUBLOG", str(tmp_path / "stub.log"))
    monkeypatch.setenv("PATH", f"{bin_}{os.pathsep}{os.environ['PATH']}")
    for var in ("SLURM_JOB_ID", "HEIMDALL_CLUSTER_JOB", site.ROLE_VAR):
        monkeypatch.delenv(var, raising=False)
    paths.reset()
    yield root
    paths.reset()


def a_login_node(root: Path, extra: str = "") -> None:
    (root / "machine.toml").write_text(TEMPLATE + CLUSTER + extra, encoding="utf-8")
    paths.reset()


# ── the role ──────────────────────────────────────────────────────────────────────────────────────

def test_machine_tomls_old_cluster_table_still_makes_a_login_node_and_is_said(machine, capsys, monkeypatch):
    from runner import errors
    monkeypatch.setattr(errors, "_SAID", set())
    (machine / "machine.toml").write_text(TEMPLATE + CLUSTER.replace("[slurm]", "[cluster]"), encoding="utf-8")
    paths.reset()
    assert site.role() == "login" and site.machine_cluster()["partition"] == "day"
    assert capsys.readouterr().err.count("[cluster] is now [slurm]") == 1


def test_the_role_is_a_workstation_until_machine_toml_has_slurm(machine, monkeypatch):
    assert site.role() == "workstation"                     # the template's [slurm] is a comment
    a_login_node(machine)
    assert site.role() == "login" and site.on_login() and not site.on_login(here=True)
    monkeypatch.setenv("SLURM_JOB_ID", "77")                 # an sbatch job, or an srun shell
    assert site.role() == "compute" and not site.on_login()
    monkeypatch.delenv("SLURM_JOB_ID")
    monkeypatch.setenv("HEIMDALL_CLUSTER_JOB", "1")
    assert site.role() == "compute"


def test_the_role_can_be_said(machine, monkeypatch):
    monkeypatch.setenv(site.ROLE_VAR, "login")
    assert site.role() == "login"
    monkeypatch.setenv(site.ROLE_VAR, "head")
    with pytest.raises(HeimdallError, match="HEIMDALL_ROLE is 'head'"):
        site.role()


# ── the build job ─────────────────────────────────────────────────────────────────────────────────

def test_a_build_job_needs_a_time_and_takes_eight_cpus_unless_told(machine):
    a_login_node(machine)
    with pytest.raises(HeimdallError, match="a build job needs a time limit") as raised:
        site.build_keys()
    assert "[slurm.build] time" in raised.value.hint
    a_login_node(machine, '[slurm.build]\ntime = "23:00:00"\n')
    keys = site.build_keys()
    assert (keys["cpus"], keys["time"], keys["account"], keys["sbatch"]) == (8, "23:00:00", "gen", ["--exclude=n76"])
    a_login_node(machine, '[slurm.build]\ntime = "12:00:00"\ncpus = 16\npartition = "week"\n')
    assert (site.build_keys()["cpus"], site.build_keys()["partition"]) == (16, "week")


def test_a_login_node_submits_the_build_and_says_where_its_log_is(machine):
    a_login_node(machine, '[slurm.build]\ntime = "23:00:00"\n')
    said: list[str] = []
    assert site.submit_build(["packages=sherpa@primary"], python="/usr/bin/python3.11", out=said.append) == "4321"
    [script] = (machine / "forge").glob("build-*.sbatch")
    lines = script.read_text(encoding="utf-8").splitlines()
    for line in ("#SBATCH --cpus-per-task=8", "#SBATCH --time=23:00:00", "#SBATCH --account=gen",
                 "#SBATCH --partition=day", "#SBATCH --exclude=n76", "module load x", f"export HIMINBJORG={machine}",
                 f"cd {REPO}", "export HEIMDALL_INSTALL_SH=1",
                 "exec /usr/bin/python3.11 recipes/install.py --yes packages=sherpa@primary"):
        assert line in lines, line
    assert f"#SBATCH --output={machine / 'forge' / 'logs' / 'build-%j.log'}" in lines and "--mem" not in "\n".join(lines)
    assert Path(os.environ["STUBLOG"]).read_text(encoding="utf-8").split() == ["sbatch", "--parsable", str(script)]
    assert said[0].startswith("build: job 4321 (8 CPUs, 23:00:00) on Slurm") and "build-4321.log" in said[0]


def test_a_failing_sbatch_says_so_and_offers_here(machine):
    a_login_node(machine, '[slurm.build]\ntime = "1:00:00"\n')
    stub = Path(os.environ["PATH"].split(os.pathsep)[0]) / "sbatch"
    stub.write_text('#!/bin/bash\necho "invalid account" >&2\nexit 1\n', encoding="utf-8")
    with pytest.raises(HeimdallError, match="sbatch failed: invalid account") as raised:
        site.submit_build([], python="/x", out=lambda _: None)
    assert raised.value.hint == "--here builds on this node"


def test_the_builder_python_is_three_nine_or_newer(machine, monkeypatch, tmp_path):
    old, new = tmp_path / "old", tmp_path / "new"
    for folder, ok in ((old, "False"), (new, "True")):
        folder.mkdir()
        (folder / "python3").write_text(f"#!/bin/sh\necho {ok}\n", encoding="utf-8")
        (folder / "python3").chmod(0o755)
    monkeypatch.delenv("HEIMDALL_PYTHON", raising=False)
    monkeypatch.setenv("PATH", f"{old}{os.pathsep}{new}")
    assert site.builder_python() == str(new / "python3")    # the site's 3.6 first on PATH is passed over


# ── the commands ──────────────────────────────────────────────────────────────────────────────────

def test_stack_build_on_a_login_node_is_a_job_and_here_keeps_it(machine, monkeypatch):
    a_login_node(machine, '[slurm.build]\ntime = "23:00:00"\n')
    submitted: list[list[str]] = []
    ran: list[list[str]] = []
    monkeypatch.setattr(site, "submit_build", lambda argv, **_: submitted.append(argv))
    monkeypatch.setattr(cli.os, "execvp", lambda _, argv: ran.append(argv))
    cli.cmd_stack(cli_parse.parse(["u-env", "stack", "build", "packages=sherpa@primary"]))
    assert submitted == [["packages=sherpa@primary"]] and not ran
    cli.cmd_stack(cli_parse.parse(["u-env", "stack", "build", "packages=sherpa", "--here"]))
    cli.cmd_stack(cli_parse.parse(["u-env", "stack", "build", "--dry-run"]))   # reads only: here
    assert len(submitted) == 1 and [a[1:] for a in ran] == [[str(REPO / "recipes" / "install.py"), "--yes", "packages=sherpa"],
                                                           [str(REPO / "recipes" / "install.py"), "--dry-run"]]
    cli.cmd_stack(cli_parse.parse(["u-env", "stack", "build", "--base", "--here"]))      # no build: the engine's
    assert ran[-1][1:] == [str(REPO / "recipes" / "build_stack.py"), "--base"]


def test_image_build_is_the_installers_image_mode_and_on_a_login_node_a_job(machine, monkeypatch):
    a_login_node(machine, '[slurm.build]\ntime = "23:00:00"\n')
    submitted: list[list[str]] = []
    ran: list[list[str]] = []
    monkeypatch.setattr(site, "submit_build", lambda argv, **_: submitted.append(argv))
    monkeypatch.setattr(cli.os, "execvp", lambda _, argv: ran.append(argv))
    cli.cmd_image(cli_parse.parse(["u-env", "image", "build", "packages=@core-conda", "--name", "core"]))
    assert submitted == [["--mode", "image", "--name", "core", "packages=@core-conda"]] and not ran
    cli.cmd_image(cli_parse.parse(["u-env", "image", "build", "--dirty", "--here"]))
    assert [a[1:] for a in ran] == [[str(REPO / "recipes" / "install.py"), "--yes", "--mode", "image", "--dirty",
                                     "packages=@primary"]]


def test_bifrost_build_on_a_login_node_is_a_job(machine, monkeypatch):
    a_login_node(machine, '[slurm.build]\ntime = "23:00:00"\n')
    submitted: list[list[str]] = []
    monkeypatch.setattr(site, "submit_build", lambda argv, **_: submitted.append(argv))
    monkeypatch.setattr(bifrost, "build", lambda argv: pytest.fail("built on the login node"))
    said: list[str] = []
    assert bifrost.tools(["sherpa"], conda=False, toolkit="primary", out=said.append) == 0
    assert submitted == [["packages=sherpa@primary"]]
    assert not any("machine.toml holds the choice" in s for s in said)   # sherpa is built anyway: no choice
    built: list[list[str]] = []
    monkeypatch.setattr(bifrost, "build", lambda argv: built.append(argv))
    bifrost.tools(["sherpa"], conda=False, out=lambda _: None, here=True)
    assert built == [["packages=sherpa"]] and len(submitted) == 1
    assert cli_parse.parse(["bifrost", "-b@primary", "sherpa", "--here"]).here


def test_utils_build_on_a_login_node_takes_its_login_cores(machine, monkeypatch, tmp_path):
    work = tmp_path / "W"
    work.mkdir()
    (work / "heimdall.toml").write_text('[work]\nname = "w"\n', encoding="utf-8")
    monkeypatch.setenv("HEIMDALL_WORK", str(work))
    monkeypatch.setattr(cli.os, "cpu_count", lambda: 40)
    monkeypatch.setattr(cli.os, "sched_getaffinity", lambda pid: set(range(40)))   # K3: the usable cores are counted
    ran: list[list[str]] = []
    monkeypatch.setattr(cli.os, "execvp", lambda _, argv: ran.append(argv))
    monkeypatch.setattr(cli, "_build_line", lambda make, jobs: f"build: make -j {jobs}")
    paths.reset()
    cli.cmd_build(cli_parse.parse(["utils", "build"]))
    a_login_node(machine)
    cli.cmd_build(cli_parse.parse(["utils", "build"]))
    a_login_node(machine, "login_cores = 6\n")             # still in [slurm]: CLUSTER ends inside it
    cli.cmd_build(cli_parse.parse(["utils", "build"]))
    cli.cmd_build(cli_parse.parse(["utils", "build", "-j", "12"]))
    jobs = [argv[argv.index("-j") + 1] for argv in ran]
    assert jobs == ["40", "4", "6", "12"]                    # a workstation's all; a login node's 4, 6; -j as given


def test_run_on_a_login_node_goes_to_slurm_and_here_keeps_it(machine, monkeypatch):
    a_login_node(machine)
    clustered: list[object] = []
    monkeypatch.setattr(cli, "cmd_cluster", lambda args: clustered.append(args) or 0)
    monkeypatch.setattr(cli.session, "run_command", lambda request: 9)
    assert cli.cmd_run(cli_parse.parse(["run", "Demo/jets", "pdf"])) == 0
    [args] = clustered
    assert (args.config, args.configuration, args.force) == ("Demo/jets", "pdf", False)
    for line in (["run", "Demo/jets", "--here"], ["run", "Demo/jets", "--plan"], ["run", "Demo/jets", "--stages", "plot"]):
        assert cli.cmd_run(cli_parse.parse(line)) == 9, line   # here: run_command's
    with pytest.raises(HeimdallError, match="takes no --detach") as raised:
        cli.cmd_run(cli_parse.parse(["run", "Demo/jets", "--detach"]))
    assert raised.value.hint.startswith("--here runs it on this login node")
    monkeypatch.setenv("SLURM_JOB_ID", "5")                  # a compute node never submits
    assert cli.cmd_run(cli_parse.parse(["run", "Demo/jets"])) == 9 and len(clustered) == 1
