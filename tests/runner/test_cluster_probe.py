"""heimdall utils sites --probe (round 38 P5, once heimdall run --with slurm --probe): what a node sees against the login node. Both sides run on this machine,
in the test's scratch; the stub sbatch runs the job's script at once, as a real process in the background, so the
lock and the token cross a process boundary. No network: $HEIMDALL_PROBE_HOSTS names a local file."""

from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from runner import cluster_probe, paths
from runner.errors import HeimdallError
from support import HEIMDALL

FRAMEWORK = Path(cluster_probe.__file__).resolve().parents[1]
LOCAL = "local=file:///etc/hostname"


@pytest.fixture
def site(scratch, monkeypatch):
    """A work dir with [slurm] in its heimdall.toml, a Himinbjorg of the test's, stub Slurm first on PATH."""
    work, bin_ = scratch / "W", scratch / "bin"
    work.mkdir()
    bin_.mkdir()
    (scratch / "machine").mkdir()
    (work / "heimdall.toml").write_text('[work]\nname = "w"\n[slurm]\naccount = "gen"\npartition = "day"\n'
                                        'setup = ["echo on the node"]\n', encoding="utf-8")
    for var, value in (("HIMINBJORG", scratch / "machine"), ("HEIMDALL_WORK", work),
                       ("HEIMDALL_PROBE_HOSTS", LOCAL), ("STUBLOG", scratch / "stub.log")):
        monkeypatch.setenv(var, str(value))
    monkeypatch.delenv("HEIMDALL_APPS", raising=False)
    monkeypatch.setenv("PATH", f"{bin_}{os.pathsep}{os.environ['PATH']}")
    paths.reset()
    yield work, bin_
    paths.reset()


def stub(bin_: Path, name: str, text: str) -> None:
    (bin_ / name).write_text("#!/bin/bash\n" + text, encoding="utf-8")
    (bin_ / name).chmod(0o755)


RUNS_AT_ONCE = ('echo "sbatch $*" >> "$STUBLOG"; script="${@: -1}"; folder=$(dirname "$script")\n'
                'SLURM_CPUS_PER_TASK=2 setsid bash "$script" > "$folder/probe-4242.log" 2>&1 < /dev/null &\necho 4242\n')


# ── the checks ──────────────────────────────────────────────────────────────────────────────────

def test_checks_of_both_sides_on_one_machine(site):
    work, _ = site
    folder = work / "probe"
    folder.mkdir()
    login = cluster_probe.here(folder, work)
    there = cluster_probe.node(folder)
    assert (folder / "login.json").is_file() and (folder / "node.json").is_file()
    assert there["token"] == login["token"] and there["lock"] == cluster_probe.NOT_HELD     # no one holds it
    for name in ("heimdall", "work dir", "glibc", "sha256: heimdall", "reach local", "fifo in the probe's folder"):
        assert cluster_probe.verdict(name, login[name], there[name]) == "same", name
    assert login["heimdall"] == str(paths.heimdall_root()) and login["work dir"] == str(work)
    assert login["reach local"] == "reached" and there["written"] >= there["started"]


def test_checks_see_a_lock_held_by_another_process(scratch):
    lock = scratch / "lock"
    holder = subprocess.Popen([sys.executable, "-c", "import fcntl, sys, time\nf = open(sys.argv[1], 'a')\n"
                               "fcntl.flock(f, fcntl.LOCK_EX)\nprint('held', flush=True)\ntime.sleep(30)", str(lock)],
                              stdout=subprocess.PIPE, text=True)
    try:
        assert holder.stdout.readline().strip() == "held"
        assert cluster_probe.lock_state(lock) == "held"
    finally:
        holder.kill()
        holder.wait()
    assert cluster_probe.lock_state(lock) == cluster_probe.NOT_HELD


def test_checks_say_what_fails_and_what_differs_by_design():
    assert cluster_probe.verdict("token", "abc", "fails: No such file") == "fails"
    assert cluster_probe.verdict("lock", "held", cluster_probe.NOT_HELD) == "differs"
    assert cluster_probe.verdict("cpus (os.cpu_count)", "24", "2") == "differs, by design"
    assert cluster_probe.verdict("free: work dir", "100 GB", "99 GB") == "differs, by design"
    assert cluster_probe.verdict("reach pypi", "reached", None) == "fails"


def test_checks_leave_the_lock_unproven_where_the_login_node_serves_the_file_system():
    """On hpc the login node is the NFS server: its own flock never meets a client's, though two nodes' do."""
    login = {"file system: work dir": "ext2/ext3", "lock": "held"}
    there = {"file system: work dir": "nfs", "lock": cluster_probe.NOT_HELD}
    [row] = [r for r in cluster_probe.table(login, there) if r.split()[0] == "lock"]
    assert row.endswith(cluster_probe.SERVED)
    there["file system: work dir"] = "ext2/ext3"                # both local: the node's lock is its own
    [row] = [r for r in cluster_probe.table(login, there) if r.split()[0] == "lock"]
    assert row.endswith("differs")


def test_checks_import_nothing_but_paths_and_errors():
    """The module runs on a site before any stack: a fresh interpreter, only framework/ on its path."""
    done = subprocess.run([sys.executable, "-I", "-c", f"import sys; sys.path.insert(0, {str(FRAMEWORK)!r})\n"
                           "import runner.cluster_probe\nprint(sorted(m for m in sys.modules if m.startswith('runner')))"],
                          capture_output=True, text=True, encoding="utf-8")
    assert done.returncode == 0, done.stderr
    assert done.stdout.strip() == str(["runner", "runner.cluster_probe", "runner.errors", "runner.paths"])


# ── the command ─────────────────────────────────────────────────────────────────────────────────

def test_command_probes_a_node_and_prints_a_row_a_check(site):
    work, bin_ = site
    stub(bin_, "sbatch", RUNS_AT_ONCE)
    stub(bin_, "squeue", 'echo "RUNNING|None"\n')
    stub(bin_, "scancel", 'echo "scancel $*" >> "$STUBLOG"\n')
    said: list[str] = []
    code = cluster_probe.probe(work, poll=0.2, out=said.append)
    [folder] = (work / ".cache" / "probe").iterdir()
    assert code == 0, "\n".join(said) + (folder / "probe-4242.log").read_text(encoding="utf-8")
    assert said[0] == f"probe: job 4242 (2 CPUs, 00:05:00) → {folder}"
    rows = {line.split("  ")[1].strip(): line for line in said if line.startswith("  ") and "  " in line[2:]}
    for name in ("token", "lock", "heimdall", "work dir", "sha256: heimdall", "reach local", "file system: work dir"):
        assert rows[name].rstrip().endswith("same"), rows[name]
    assert rows["slurm cpus"].split()[2:] == ["—", "2", "differs,", "by", "design"]
    assert any(line.startswith("  clock: node − login = ") for line in said)
    text = (folder / "probe.sbatch").read_text(encoding="utf-8")
    for line in ("#SBATCH --cpus-per-task=2", "#SBATCH --time=00:05:00", "#SBATCH --account=gen",
                 "#SBATCH --partition=day", "echo on the node", f"export PYTHONPATH={FRAMEWORK}",
                 f"exec {sys.executable} -m runner.cluster_probe node {folder}"):
        assert line in text.splitlines(), line
    assert "gjallarhorn" not in text and "--mem" not in text
    assert "on the node" in (folder / "probe-4242.log").read_text(encoding="utf-8")     # the setup lines ran first


def test_the_probe_asks_for_its_own_time_whatever_slurm_time_says(site):
    work, _ = site
    (work / "heimdall.toml").write_text('[work]\nname = "w"\n[slurm]\ntime = "04:00:00"\ncpus = "8"\naccount = "gen"\n',
                                        encoding="utf-8")
    (Path(os.environ["HIMINBJORG"]) / "machine.toml").write_text('[slurm]\ntime = "12:00:00"\n', encoding="utf-8")
    paths.reset()
    keys = cluster_probe.settings(work)
    assert keys["time"] == "00:05:00" and keys["cpus"] == "8" and keys["account"] == "gen"


def test_command_cancels_a_job_pending_past_its_wait(site):
    work, bin_ = site
    stub(bin_, "sbatch", 'echo 77\n')
    stub(bin_, "squeue", 'echo "PENDING|Priority"\n')
    stub(bin_, "scancel", 'echo "scancel $*" >> "$STUBLOG"\n')
    with pytest.raises(HeimdallError, match=r"still pending after 0 min \(Priority\): cancelled"):
        cluster_probe.probe(work, wait=0, poll=0.1, out=lambda _: None)
    assert Path(os.environ["STUBLOG"]).read_text(encoding="utf-8").splitlines() == ["scancel 77"]


def test_command_says_a_job_that_ended_without_its_report(site):
    work, bin_ = site
    stub(bin_, "sbatch", 'echo 78\n')
    stub(bin_, "squeue", "exit 0\n")                          # gone, and no node.json
    stub(bin_, "scancel", "exit 0\n")
    with pytest.raises(HeimdallError, match="ended without its report") as raised:
        cluster_probe.probe(work, poll=0.05, out=lambda _: None)
    assert raised.value.where.endswith("probe-78.log")


def test_command_through_heimdall_utils_sites_probe(site):
    work, bin_ = site
    stub(bin_, "sbatch", 'echo 79\n')
    stub(bin_, "squeue", 'echo "PENDING|QOSMaxJobsPerUserLimit"\n')
    stub(bin_, "scancel", 'echo "scancel $*" >> "$STUBLOG"\n')
    run = lambda *a: subprocess.run([str(HEIMDALL), *a], cwd=work, env=os.environ.copy(), capture_output=True,
                                    text=True, encoding="utf-8", timeout=120)
    done = run("utils", "sites", "--probe", "--probe-wait", "0")
    assert done.returncode == 2 and "still pending after 0 min (QOSMaxJobsPerUserLimit)" in done.stderr, done.stderr
    assert "probe: job 79" in done.stdout
    done = run("utils", "sites", "--probe-wait", "3")
    assert done.returncode == 2 and "--probe-wait goes with --probe" in done.stderr
    done = run("run", "--with", "slurm", "--probe")
    assert done.returncode == 2 and "run --probe is gone (round 47): heimdall utils sites --probe" in done.stderr


def test_a_client_of_machine_toml_gets_a_reach_row_from_both_sides(site, scratch):
    """Design 19 P5: "reach client lab", the client's ssh port as `ssh -G` resolves its Host (a stub here, pointing at
    a port this test listens on, then at one nothing listens on)."""
    import socket
    _, bin_ = site
    listening = socket.socket()
    listening.bind(("127.0.0.1", 0))
    listening.listen(1)
    port = listening.getsockname()[1]
    (bin_ / "ssh").write_text(f'#!/bin/bash\n[ "$1" = "-G" ] && printf "hostname 127.0.0.1\\nport %s\\n" "$(cat {scratch}/port)"\n',
                              encoding="utf-8")
    (bin_ / "ssh").chmod(0o755)
    (scratch / "port").write_text(str(port), encoding="utf-8")
    (scratch / "machine" / "machine.toml").write_text('[clients.lab]\nssh = "lab"\ninbox = "i"\n', encoding="utf-8")
    paths.reset()
    folder = scratch / "probe"
    folder.mkdir()
    rows = cluster_probe._common(folder, site[0], "login")
    assert rows["reach client lab"] == f"reached (127.0.0.1:{port})"
    listening.close()
    assert cluster_probe._common(folder, site[0], "node")["reach client lab"].startswith(f"fails: 127.0.0.1:{port}")
