"""Round 66 P1b: every configuration checked first, then one direct chain."""
import json
import os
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
    def write(first="/bin/false", second="/bin/true"):
        data = raw(errand__configuration=None, errand__sweep_runs=["a", "b"],
                   errand__cfgs={"a": {"tools": ["first"]}, "b": {"tools": ["second"]}},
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
        assert main(command(sweep_file(str(script)), "--with", "slurm", "-D", 'slurm.time="00:01:00"',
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
