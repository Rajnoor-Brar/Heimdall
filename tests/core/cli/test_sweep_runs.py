"""Round 66 P1b: every configuration checked first, then one direct chain."""
import json
import os
import signal
import subprocess
import sys
from pathlib import Path
import time

import pytest

from core.cli.__main__ import main
from core.execution import initiator
from core.primitives import paths
from core.watcher import runs as found
from helpers import file_text, raw, trees  # noqa: F401

FAST = {"beat_min": .05, "beat_max": .2, "lost_after": 1., "state_every": .1, "publish_every": .1}


@pytest.fixture
def sweep_file(scratch, trees):
    def write(first="/bin/false", second="/bin/true", names=("a", "b")):
        data = raw(errand__configuration=None, errand__sweep_runs=list(names),
                   errand__cfgs={name: {"tools": ["first" if name == "a" else "second"]} for name in names},
                   tools={"first": {"tool": "exec", "executable": first},
                          "second": {"tool": "exec", "executable": second}},
                   quantities={}, static={}, prelim={}, plot={})
        path = scratch / "chain.toml"
        path.write_text(file_text(data), encoding="utf-8")
        return str(path)
    return write


def command(path, *extra):
    return ["run", path, "--stages", "points", "--runs", json.dumps(FAST), *extra]


def endings():
    return [(e, initiator.attempts(e.record / "logs" / initiator.ATTEMPTS)) for e in found.scan()]


def test_direct_sweep_goes_on_after_a_failed_configuration(sweep_file, capsys):
    assert main(command(sweep_file())) == 1
    entries = endings()
    assert len(entries) == 2
    assert {e.state for e, _ in entries} == {"failed", "done"}
    said = capsys.readouterr().out
    for entry, lines in entries:
        begin = next(line for line in lines if line["kind"] == "begin")
        assert begin["chain_pid"] == os.getpid()
        assert entry.aer in said
    first = next(lines for e, lines in entries if e.state == "failed")
    second = next(lines for e, lines in entries if e.state == "done")
    assert first[-1]["at"] <= next(line["at"] for line in second if line["kind"] == "submitted")


def test_one_bad_configuration_starts_nothing(sweep_file, capsys):
    assert main(command(sweep_file(second="/not/an/executable"))) == 2
    assert "/not/an/executable" in capsys.readouterr().err
    assert not list(paths.records_root().rglob("work.db"))


def test_a_point_selection_on_a_sweep_is_refused_before_writing(sweep_file, capsys):
    assert main(command(sweep_file(), "--points", "1")) == 2
    assert "--points" in capsys.readouterr().err
    assert not list(paths.records_root().rglob("work.db"))


def test_a_detached_chain_has_one_pid_and_a_queued_run_can_be_stopped(sweep_file, scratch, capsys):
    script = scratch / "wait.sh"
    script.write_text("#!/bin/sh\nsleep 2\n", encoding="utf-8")
    script.chmod(0o755)
    marker = scratch / "should-not-run"
    other = scratch / "second.sh"
    other.write_text(f"#!/bin/sh\ntouch '{marker}'\n", encoding="utf-8")
    other.chmod(0o755)
    assert main(command(sweep_file(str(script), str(other)), "--detach")) == 0
    deadline = time.monotonic() + 20
    entries = []
    while time.monotonic() < deadline:
        entries = endings()
        if len(entries) == 2:
            break
        time.sleep(.05)
    assert len(entries) == 2
    queued = next(e for e, _ in entries if e.aer.endswith("_b") or e.aer.endswith("/b"))
    assert main(["runs", queued.aer, "-s"]) == 0
    while time.monotonic() < deadline:
        entries = endings()
        if len(entries) == 2 and all(e.state in ("done", "stopped") for e, _ in entries):
            break
        time.sleep(.05)
    assert {e.state for e, _ in entries} == {"done", "stopped"}
    pids = {next(line for line in lines if line["kind"] == "begin")["chain_pid"] for _, lines in entries}
    assert len(pids) == 1 and os.getpid() not in pids
    assert not marker.exists()
    assert "skip" in capsys.readouterr().out


def test_a_pending_slurm_configuration_is_cancelled_before_its_job_starts(sweep_file, scratch, monkeypatch):
    import fake_slurm
    env = fake_slurm.install(scratch / "slurm")
    monkeypatch.setenv("PATH", env["PATH"])
    monkeypatch.setenv("FAKE_SLURM", env["FAKE_SLURM"])
    script = scratch / "wait.sh"
    script.write_text("#!/bin/sh\nsleep 2\n", encoding="utf-8")
    script.chmod(0o755)
    state = Path(env["FAKE_SLURM"])
    try:
        assert main(command(sweep_file(str(script)), "--with", "slurm", "-D", 'slurm.time="00:06:00"',
                            "-D", "slurm.sizes=[1]", "-D", 'slurm.advertise="127.0.0.1"')) == 0
        entries = endings()
        queued, lines = next((e, lines) for e, lines in entries if e.aer.endswith("_b") or e.aer.endswith("/b"))
        job = next(line["overseer"]["job"] for line in lines if line["kind"] == "submitted")
        assert main(["runs", queued.aer, "-s"]) == 0
        assert next(j for j in fake_slurm.jobs(state) if j["job"] == job)["ended"] == "CANCELLED"
        lines = initiator.attempts(queued.record / "logs" / initiator.ATTEMPTS)
        assert lines[-1]["verdict"] == "stopped"
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            other = next(e for e, _ in endings() if e.record != queued.record)
            if other.state == "done":
                break
            time.sleep(.1)
        assert other.state == "done"
    finally:
        fake_slurm.stop_all(state)


# ── a chain that stops early ───────────────────────────────────────────────────────────────────────────────

def waiting(what, seconds=20.):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if (got := what()):
            return got
        time.sleep(.05)
    raise AssertionError(f"not within {seconds} s; {[(e.aer, e.state, e.cause) for e, _ in endings()]}")


def of(name):
    return next((e for e, _ in endings() if e.aer.endswith(("_" + name, "/" + name))), None)


def last(name):
    return initiator.attempts(of(name).record / "logs" / initiator.ATTEMPTS)[-1]


def _as_a_terminal_starts_it():
    """A suite run in the background, or under nohup, ignores these, and a child would inherit that."""
    for sent in (signal.SIGINT, signal.SIGHUP):
        signal.signal(sent, signal.SIG_DFL)


@pytest.fixture
def going(sweep_file, scratch):
    """A foreground chain in a process of its own: its first Run going, its second waiting its turn."""
    (scratch / "wait.sh").write_text("#!/bin/sh\nsleep 2\n", encoding="utf-8")
    (scratch / "wait.sh").chmod(0o755)
    (scratch / "next.sh").write_text(f"#!/bin/sh\ntouch '{scratch / 'ran'}'\n", encoding="utf-8")
    (scratch / "next.sh").chmod(0o755)
    env = {**os.environ, "PYTHONPATH": str(Path(initiator.__file__).resolve().parents[2])}
    process = subprocess.Popen([sys.executable, "-P", "-m", "core.cli",
                                *command(sweep_file(str(scratch / "wait.sh"), str(scratch / "next.sh")))],
                               env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               text=True, encoding="utf-8", start_new_session=True, preexec_fn=_as_a_terminal_starts_it)
    waiting(lambda: of("a") and of("a").live and of("b"))
    assert of("b").state == "queued"
    yield process
    process.kill()
    process.communicate()


@pytest.mark.parametrize("sent, cause", [(signal.SIGINT, "interrupted"), (signal.SIGTERM, "SIGTERM"),
                                         (signal.SIGHUP, "SIGHUP")])
def test_a_chain_told_to_stop_ends_what_it_never_started(going, scratch, sent, cause):
    going.send_signal(sent)
    said = going.communicate(timeout=20)[1]
    assert going.returncode != 0
    assert said.count(f"chain: stopped ({cause})") == 1 and of("b").aer in said
    end = last("b")
    assert (end["kind"], end["verdict"], end["by"], end["cause"]) == ("end", "stopped", "chain", cause)
    waiting(lambda: of("a").state == "done")                       # the going Run is left going
    assert not (scratch / "ran").exists()


def test_a_chain_killed_outright_leaves_a_run_that_reads_stopped_and_can_be_ended(going, scratch, capsys):
    going.kill()
    going.wait()
    waiting(lambda: of("a").state == "done")
    assert (of("b").state, of("b").cause) == ("stopped", "chain gone") and last("b")["kind"] == "begin"
    assert main(["runs"]) == 0
    assert "(chain gone)" in capsys.readouterr().out
    assert main(["runs", of("b").aer, "-s"]) == 0
    assert "its chain is gone" in capsys.readouterr().out
    assert (last("b")["verdict"], last("b")["cause"]) == ("stopped", "chain gone")
    assert not list((of("b").record / "live" / "asks").glob("*.ask")) and not (scratch / "ran").exists()


def test_a_reused_pid_is_not_taken_for_the_chain(going):
    from core.primitives import processes
    since = processes.started(going.pid)
    assert since and processes.alive(going.pid, since)
    assert not processes.alive(os.getpid(), since) and not processes.alive(going.pid, "")


def test_a_refused_sbatch_ends_the_runs_after_it(sweep_file, scratch, monkeypatch, capsys):
    import fake_slurm
    from core.execution import slurm
    env = fake_slurm.install(scratch / "slurm")
    monkeypatch.setenv("PATH", env["PATH"])
    monkeypatch.setenv("FAKE_SLURM", env["FAKE_SLURM"])
    state, real = Path(env["FAKE_SLURM"]), slurm.sbatch

    def limited(*args, **given):                                    # a user's job limit, reached by the first job
        job = real(*args, **given)
        (state / "fail").write_text("9", encoding="utf-8")
        return job
    monkeypatch.setattr(slurm, "sbatch", limited)
    try:
        assert main(command(sweep_file("/bin/true", names=("a", "b", "c")), "--with", "slurm", "-D", 'slurm.time="00:06:00"', "-D", "slurm.sizes=[1]",
                            "-D", 'slurm.advertise="127.0.0.1"')) == 2
        assert "QOSMaxSubmitJobPerUserLimit" in capsys.readouterr().err
        assert of("b").state == "failed" and last("b")["failure"]["code"] == "slurm.submit"
        assert of("c").state == "stopped" and "sbatch" in last("c")["cause"] and last("c")["by"] == "chain"
        assert fake_slurm.jobs(state)[0].get("ended") != "CANCELLED"        # the submitted one stays
    finally:
        fake_slurm.stop_all(state)


def test_a_direct_chain_says_once_that_another_run_is_live_here(sweep_file, monkeypatch):
    from core.cli import run
    notice, given = [{"code": "run.beside_live", "crit": 3, "args": {"aer": "A/E/R"}}], []
    monkeypatch.setattr(run, "beside_live", lambda: notice)
    real = initiator.initiate
    monkeypatch.setattr(initiator, "initiate", lambda *a, **k: given.append(k.get("notices")) or real(*a, **k))
    assert main(command(sweep_file("/bin/true"))) == 0
    assert given == [notice, None]


def test_waiting_on_slurm_follows_the_attempts_it_submitted(sweep_file, monkeypatch):
    from core.execution import slurm
    from core.ui.printers import plain
    jobs, followed = iter(("71", "72")), []
    monkeypatch.setattr(slurm, "sbatch", lambda *a, **k: next(jobs))
    monkeypatch.setattr(plain, "follow", lambda record, **k: followed.append((record.name, k["attempt"])) or "done")
    assert main(command(sweep_file("/bin/true"), "--with", "slurm", "--wait", "-D", 'slurm.time="00:06:00"',
                        "-D", "slurm.sizes=[1]")) == 0
    assert len(followed) == 2 and {attempt for _, attempt in followed} == {1}
