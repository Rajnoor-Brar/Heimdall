"""Round 66 P1c: the old sync argv, copy-links, retry policy and final marker on new Run folders."""
import json
import os
import shutil
import subprocess
import tomllib
from pathlib import Path

import pytest

from core.cli import stage
from core.offices import site
from core.primitives import home, paths
from core.primitives.errors import HeimdallError
from graphs import made, point, task

RSYNC = shutil.which("rsync")


@pytest.fixture
def sync_run(scratch, monkeypatch):
    work = scratch / "work"
    work.mkdir()
    (work / "heimdall.toml").write_text('[work]\nname = "fixture"\n', encoding="utf-8")
    machine = scratch / "machine"
    machine.mkdir()
    (machine / "machine.toml").write_text('[clients.lab]\nssh = "lab"\ninbox = "inbox"\nsite = "hpc"\n', encoding="utf-8")
    for var, value in (("HEIMDALL_WORK", work), ("HIMINBJORG", machine), ("HEIMDALL_MACHINE", machine),
                       ("HEIMDALL_RECORDS", work / "records"), ("HEIMDALL_RESULTS", work / "results"),
                       ("HEIMDALL_REPORTS", work / "reports"), ("HEIMDALL_CACHE", work / ".cache")):
        monkeypatch.setenv(var, str(value))
    paths.reset()
    run = work / "records/A/E/R"
    (run / "run").mkdir(parents=True)
    (run / "run/slurm.json").write_text(json.dumps({"sync": ["lab"]}), encoding="utf-8")
    (run / "logs").mkdir()
    (run / "logs/private.log").write_text("not sent", encoding="utf-8")
    (run / "logs/attempts.jsonl").write_text('{"kind": "begin", "attempt": 1, "host": "node1"}\n', encoding="utf-8")
    (run / "run/keys").mkdir()
    (run / "live/foremen").mkdir(parents=True)
    for name in ("run/keys/server.key_secret", "run/keys/client.key_secret", "live/endpoint", "live/overseer.state",
                 "live/overseer.lock", "live/foremen/f01.state", "live/work.db.77.tmp"):
        (run / name).write_text("home", encoding="utf-8")
    conn = made(run, [task("p")], [point("p")])
    conn.execute("UPDATE tasks SET state = 'done'")
    conn.execute("UPDATE points SET state = 'complete'")
    conn.close()
    library = work / "library/p"
    library.mkdir(parents=True)
    (library / ".complete").write_text("identity\n", encoding="utf-8")
    (run / "points").mkdir()
    (run / "points/p").symlink_to(library, target_is_directory=True)
    result = work / "results/A/E/R"
    result.mkdir(parents=True)
    (result / "product.txt").write_text("done", encoding="utf-8")
    yield run, work
    paths.reset()


@pytest.mark.skipif(RSYNC is None, reason="rsync")
def test_sync_stage_sends_without_logs_and_its_marker_last(sync_run, scratch, monkeypatch):
    run, work = sync_run
    inbox = scratch / "client"
    calls = []
    real = subprocess.run
    def local(argv, **kwargs):
        if argv[0] != "rsync":
            return real(argv, **kwargs)
        assert argv[:5] == ["rsync", "-a", "--copy-links", "--partial", "-e"]
        assert argv[5] == site.SSH
        calls.append(argv)
        return real([RSYNC, *argv[1:4], *argv[6:-1], str(inbox) + "/"], **kwargs)
    inbox.mkdir()
    monkeypatch.setattr(site.subprocess, "run", local)
    assert stage.main(["sync", "A/E/R", "--attempt", "1"]) == 0
    sent = inbox / "hpc/fixture/records/A/E/R"
    assert (sent / "points/p/.complete").read_text(encoding="utf-8") == "identity\n"
    assert not (sent / "points/p").is_symlink()
    assert sorted(p.relative_to(sent).as_posix() for p in sent.rglob("*") if p.is_file()) == [
        "live/work.db", "logs/attempts.jsonl", "points/p/.complete", "run/slurm.json", "sync.toml"]
    begin, end = [json.loads(line) for line in (sent / "logs/attempts.jsonl").read_text(encoding="utf-8").splitlines()]
    assert begin["kind"] == "begin" and (end["kind"], end["attempt"], end["verdict"], end["by"]) == ("end", 1, "done", "sync")
    assert end["points"] == {"complete": 1, "failed": 0}
    assert len((run / "logs/attempts.jsonl").read_text(encoding="utf-8").splitlines()) == 1      # the Run's own: not ended yet
    assert (inbox / "hpc/fixture/results/A/E/R/product.txt").read_text(encoding="utf-8") == "done"
    note = tomllib.loads((sent / "sync.toml").read_text(encoding="utf-8"))
    assert note["site"] == "hpc" and note["work"] == "fixture" and note["run"] == "A/E/R"
    assert len(calls) == 2 and "--exclude=/hpc/fixture/records/A/E/R/logs/" in calls[0]
    assert not any(arg.startswith("--exclude") for arg in calls[1])


def test_sync_failure_retries_without_changing_the_run(sync_run, monkeypatch):
    run, _ = sync_run
    slept = []
    monkeypatch.setattr(site, "_rsync", lambda *args: subprocess.CompletedProcess(args, 255, "", "Connection refused"))
    assert site.sync(run, attempt=1, end=lambda: {"kind": "end"}, sleep=slept.append) == 1
    assert slept == list(site.WAITS)
    saved = tomllib.loads((run / "logs/001/sync.toml").read_text(encoding="utf-8"))
    assert saved["synced"]["lab"].startswith("failed: Connection refused")
    assert '"end"' not in (run / "logs/attempts.jsonl").read_text(encoding="utf-8")


def test_unknown_sync_client_is_refused_before_submission(sync_run):
    with pytest.raises(HeimdallError, match="sync names the client 'office'"):
        site.checked(["office"])


@pytest.mark.skipif(RSYNC is None, reason="rsync")
@pytest.mark.parametrize("logs", [False, True])
def test_a_retrieve_leaves_home_what_a_sync_does(sync_run, scratch, logs):
    run, work = sync_run
    subprocess.run([RSYNC, "-aR", "--copy-links", *home.home_filters("/records/*/*/*", logs=logs), "./records/", f"{scratch}/got/"],
                   cwd=work, check=True)
    got = scratch / "got/records/A/E/R"
    names = {p.relative_to(got).as_posix() for p in got.rglob("*") if p.is_file()}
    assert names == {"live/work.db", "logs/attempts.jsonl", "points/p/.complete", "run/slurm.json"} | (
        {"logs/private.log"} if logs else set())
    every = {p.relative_to(run).as_posix() for p in run.rglob("*") if p.is_file()}
    assert {n for n in every if not home.stays_home(n, logs=logs)} == {n for n in names if not n.startswith("points/")}
