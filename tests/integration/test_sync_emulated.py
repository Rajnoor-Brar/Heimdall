"""Round 66 P1c: a separate emulated sync job sends a completed tiny Run through a local rsync target."""
import json
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

import fake_slurm
from conftest import REPO, WORK
from core.execution import workdb
from core.primitives import paths
from helpers import trees  # noqa: F401
from test_slurm_emulated import RUNS, slurm  # noqa: F401

pytestmark = [pytest.mark.slow, pytest.mark.usefixtures("trees"),
              pytest.mark.skipif(shutil.which("rsync") is None, reason="rsync")]


def test_sync_runs_in_its_own_job_after_the_point(slurm, scratch, monkeypatch):
    env, state = slurm
    machine = scratch / "machine"
    shutil.copytree(Path(os.environ["HIMINBJORG"]), machine, symlinks=True)
    marker = machine / "machine.toml"
    with marker.open("a", encoding="utf-8") as out:
        out.write('\n[clients.lab]\nssh = "heimdall-sync-test.invalid"\ninbox = "inbox"\nsite = "hpc"\n')
    inbox = scratch / "client"
    inbox.mkdir()
    stub = Path(env["PATH"].split(os.pathsep)[0]) / "rsync"
    actual = shutil.which("rsync")
    stub.write_text(f'''#!{sys.executable}
import subprocess,sys
args=sys.argv[1:]
i=args.index('-e');del args[i:i+2]
args[-1]={str(inbox) + '/'!r}
raise SystemExit(subprocess.run([{actual!r},*args]).returncode)
''', encoding="utf-8")
    stub.chmod(0o755)
    config = scratch / "sync.toml"
    config.write_text('''[file]
[errand]
assignment = "Demo"
name = "sync"
configuration = "single"
events = 10
threads = 1
chain = ["check"]
library = false
[cfgs.single]
[tools.check]
uses = "exec"
executable = "/bin/true"
''', encoding="utf-8")
    full = {**os.environ, **env, "PY3": sys.executable, "HIMINBJORG": str(machine), "HEIMDALL_MACHINE": str(machine)}
    done = subprocess.run([str(REPO / "framework/bin/heimdall"), "run", str(config), "--with", "slurm", "--wait",
                           "--stages", "points", "-D", 'slurm.time="00:05:00"', "-D", "slurm.sizes=[1]",
                           "-D", 'slurm.sync=["lab"]', "-D", 'slurm.advertise="127.0.0.1"',
                           "-D", 'slurm.sync_job.time="00:03:00"', "-D", 'slurm.sync_job.cpus=1',
                           "-D", "slurm.setup=" + json.dumps([f"export PATH={shlex.quote(str(stub.parent))}:$PATH"]),
                           "--runs", json.dumps(RUNS)], cwd=WORK, env=full,
                          capture_output=True, text=True, encoding="utf-8", timeout=180)
    assert done.returncode == 0, done.stdout + done.stderr
    record = next(paths.records_root().glob("Demo/sync/*"))
    db = workdb.read_only(record / "live/work.db")
    try:
        assert db.execute("SELECT state, place FROM tasks WHERE stage='sync'").fetchall() == [("done", "stage")]
    finally:
        db.close()
    jobs = [j for j in fake_slurm.jobs(state) if Path(j["script"]).name == "stage.sync.sbatch"]
    assert len(jobs) == 1 and jobs[0]["directives"]["time"] == "00:03:00"
    sent = list(inbox.glob(f"*/*/records/{record.relative_to(paths.records_root())}/sync.toml"))
    assert len(sent) == 1
    assert not (sent[0].parent / "logs").exists()
    assert list((sent[0].parent / "points").rglob(".complete"))
