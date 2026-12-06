"""A Run pushed to an always-on client when it ends (design 19 P5, round 46 P9): machine.toml's [clients], `[slurm]
sync`, the sync job after the finish job, `--sync` by hand, the outcome in jobs.toml and --status. sbatch is a stub and
rsync one that sends into the test's scratch (the client's root) with the real rsync; nothing leaves the machine."""

from __future__ import annotations

import os
import shutil
import tomllib
from pathlib import Path

import pytest

from runner import cluster, paths, site
from runner.errors import HeimdallError
from test_cluster import RUN, Work

RSYNC = shutil.which("rsync")
pytestmark = pytest.mark.skipif(RSYNC is None, reason="rsync")

#: rsync as the site runs it, its `<client>:<path>` sent under $CLIENT_ROOT instead; logged; failing on demand.
STUB = f'''#!/usr/bin/env python3
import os, subprocess, sys
args = sys.argv[1:]
with open(os.environ["STUBLOG"], "a") as log:
    log.write("rsync " + " ".join(args) + "\\n")
if os.path.exists(os.environ["STUBLOG"] + ".rsyncfail"):
    print("ssh: connect to host lab port 22: Connection refused", file=sys.stderr)
    sys.exit(255)
out, skip = [], False
for a in args:
    if skip:
        skip = False
    elif a == "-e":
        skip = True
    else:
        out.append(a)
out[-1] = os.path.join(os.environ["CLIENT_ROOT"], out[-1].partition(":")[2])
sys.exit(subprocess.run(["{RSYNC}", *out]).returncode)
'''
MACHINE = '[clients.lab]\nssh = "lab"\ninbox = "Himinbjorg/inbox"\nsite = "hpc"\n'


class Site(Work):
    """test_cluster's work dir, with this site's machine.toml naming the client and rsync's stub."""

    def __init__(self, root: Path, **toml):
        super().__init__(root, **toml)
        self.machine, self.client = root / "machine", root / "client"
        self.machine.mkdir()
        (self.machine / "machine.toml").write_text(MACHINE, encoding="utf-8")
        (self.client / "Himinbjorg" / "inbox").mkdir(parents=True)
        (root / "bin" / "rsync").write_text(STUB, encoding="utf-8")
        (root / "bin" / "rsync").chmod(0o755)
        self.env.update(HIMINBJORG=str(self.machine), HEIMDALL_MACHINE=str(self.machine), CLIENT_ROOT=str(self.client))

    def inbox(self) -> Path:
        return self.client / "Himinbjorg" / "inbox" / "hpc" / "t"


@pytest.fixture
def work(scratch):
    return Site(scratch, cluster_lines='time = "00:10:00"\nsync = ["lab"]')


@pytest.fixture
def inside(work, monkeypatch):
    for var, value in (("HEIMDALL_WORK", work.root), ("HEIMDALL_RECORDS", work.root / "records"),
                       ("HEIMDALL_CACHE", work.root / "cache"), ("HEIMDALL_RESULTS", work.root / "results"),
                       ("HIMINBJORG", work.machine), ("HEIMDALL_MACHINE", work.machine), ("PATH", work.env["PATH"]),
                       ("STUBLOG", str(work.log)), ("CLIENT_ROOT", str(work.client))):
        monkeypatch.setenv(var, str(value))
    paths.reset()
    yield work
    paths.reset()


def submitted_and_run(work: Site) -> Path:
    """A submission (stub sbatch), then its points run here, as its workers would: the Run's records and results."""
    done = work.heimdall("run", "--with", "slurm", "P/c")
    assert done.returncode == 0, done.stdout + done.stderr
    ran = work.heimdall("run", "P/c", "--stages", "points", "--plain")
    assert ran.returncode == 0, ran.stdout + ran.stderr
    return work.submissions()[-1]


def test_the_sync_job_follows_the_finish_job_after_any(work):
    done = work.heimdall("run", "--with", "slurm", "P/c")
    assert done.returncode == 0, done.stderr
    calls = [c for c in work.calls() if c.startswith("sbatch")]
    assert calls[-1].endswith("sync.sbatch") and "--dependency=afterany:102 " in calls[-1]     # the finish job's id
    folder = work.submissions()[-1]
    saved = tomllib.loads((folder / cluster.RECORD).read_text(encoding="utf-8"))
    assert saved["jobs"]["sync"] == "103" and saved["sync"] == ["lab"]
    script = (folder / "sync.sbatch").read_text(encoding="utf-8")
    assert "--cpus-per-task=1" in script and "#SBATCH --time=00:30:00" in script
    assert script.rstrip().endswith(f"{work.root / 'records' / 'P' / 'c' / RUN} --with slurm --sync")


def test_no_sync_job_without_sync(scratch):
    work = Site(scratch)
    assert work.heimdall("run", "--with", "slurm", "P/c").returncode == 0
    assert not any(c.endswith("sync.sbatch") for c in work.calls())
    assert "sync" not in tomllib.loads((work.submissions()[-1] / cluster.RECORD).read_text(encoding="utf-8"))["jobs"]


def test_a_client_this_machine_does_not_know_is_refused_at_plan(scratch):
    work = Site(scratch, cluster_lines='time = "00:10:00"\nsync = ["office"]')
    done = work.heimdall("run", "--with", "slurm", "P/c", "--plan")
    assert done.returncode == 2 and "[slurm] sync names the client 'office'" in done.stderr
    assert "[clients.office]" in done.stderr and not work.submissions()


def test_sync_by_hand_sends_the_run_without_logs_then_sync_toml(work):
    folder = submitted_and_run(work)
    run = work.root / "records" / "P" / "c" / RUN
    library = run.parent.parent / "library" / "k1"                       # a pooled point's link (X5)
    library.mkdir(parents=True)
    (library / "x.txt").write_text("pooled\n", encoding="utf-8")
    (run / "points" / "pooled").symlink_to(Path("../../../library/k1"))
    done = work.heimdall("run", str(run), "--with", "slurm", "--sync")
    assert done.returncode == 0, done.stdout + done.stderr
    sent = work.inbox() / "records" / "P" / "c" / RUN
    assert (sent / "points" / "a" / ".complete").is_file() and not (sent / "logs").exists()
    assert not (sent / "points" / "pooled").is_symlink() and (sent / "points" / "pooled" / "x.txt").read_text() == "pooled\n"
    assert (work.inbox() / "results" / "P" / "c" / RUN / "points" / "a" / "x.txt").is_file()
    note = tomllib.loads((sent / "sync.toml").read_text(encoding="utf-8"))
    assert (note["site"], note["work"], note["run"], note["stamp"]) == ("hpc", "t", f"P/c/{RUN}", folder.name)
    rsyncs = [c for c in work.calls() if c.startswith("rsync")]
    assert len(rsyncs) == 2 and f"--exclude=/hpc/t/records/P/c/{RUN}/logs/" in rsyncs[0]      # sync.toml last, alone
    assert tomllib.loads((folder / cluster.RECORD).read_text(encoding="utf-8"))["synced"] == {"lab": "done"}
    status = work.heimdall("run", "--with", "slurm", "P/c", "--status")
    assert "synced to lab: done" in status.stdout


def test_a_failing_sync_is_tried_three_more_times_recorded_and_leaves_the_verdict(inside):
    folder = submitted_and_run(inside)
    Path(f"{inside.log}.rsyncfail").write_text("", encoding="utf-8")
    from runner import runs
    (entry,) = [e for e in runs.entries() if e.cluster and e.submission == str(folder)]
    runs.update(entry.id, verdict="done", code=0)
    slept: list[int] = []
    assert site.sync(folder, out=lambda *_: None, sleep=slept.append) == 1
    assert slept == list(site.WAITS) and len([c for c in inside.calls() if c.startswith("rsync")]) == 4
    synced = tomllib.loads((folder / cluster.RECORD).read_text(encoding="utf-8"))["synced"]
    assert synced["lab"].startswith("failed: ssh: connect to host lab port 22")
    assert runs.entry(entry.id).verdict == "done" and not (inside.inbox() / "records").exists()


def test_a_submission_with_no_client_says_so(scratch, monkeypatch):
    work = Site(scratch)
    assert work.heimdall("run", "--with", "slurm", "P/c").returncode == 0
    done = work.heimdall("run", str(work.root / "records" / "P" / "c" / RUN), "--with", "slurm", "--sync")
    assert done.returncode == 2 and "syncs to no client" in done.stderr


def test_a_client_table_is_checked(inside):
    (inside.machine / "machine.toml").write_text('[clients.lab]\nssh = "lab"\n', encoding="utf-8")
    with pytest.raises(HeimdallError, match=r"\[clients.lab\] needs inbox"):
        site.clients()
    (inside.machine / "machine.toml").write_text('[clients.lab]\nssh = "lab"\ninbox = "i"\nport = 2\n', encoding="utf-8")
    with pytest.raises(HeimdallError, match="has no key 'port'"):
        site.clients()
    assert os.environ["HIMINBJORG"] == str(inside.machine)
