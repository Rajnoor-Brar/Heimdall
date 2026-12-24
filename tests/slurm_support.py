"""A Slurm launch's overseer for a test (round 63 P7a, P7c): a synthetic `work.db` whose launch is a Slurm one, its
`run/slurm.json` and scripts; stub Slurm commands first on `PATH`, each recording its argv; the overseer's clocks a
test's. A turn asks Slurm in a thread and never waits: `Staffed.until` runs turns until the answer is in, with a
deadline."""

from __future__ import annotations

import asyncio
import json
import os
import time
from pathlib import Path

import zmq.asyncio

from core.execution import workdb
from core.execution.overseer import Overseer
from graphs import made

T0 = 1_800_000_000_000


def stub(scratch: Path, monkeypatch, name: str, body: str) -> None:
    """A stub `name` first on PATH: its argv a line of `<scratch>/<name>.log`, then `body` (shell)."""
    bin_ = scratch / "bin"
    bin_.mkdir(exist_ok=True)
    (bin_ / name).write_text(f'#!/bin/bash\necho "$*" >> {scratch / (name + ".log")}\n{body}\n', encoding="utf-8")
    (bin_ / name).chmod(0o755)
    if str(bin_) not in os.environ["PATH"].split(os.pathsep):
        monkeypatch.setenv("PATH", f"{bin_}{os.pathsep}{os.environ['PATH']}")


def logged(scratch: Path, name: str) -> list[str]:
    path = scratch / f"{name}.log"
    return path.read_text(encoding="utf-8").splitlines() if path.exists() else []


def stub_sbatch(scratch: Path, monkeypatch) -> Path:
    """`sbatch` first on PATH: its argv a line of `<scratch>/sbatch.log`, its job id 1000 + the lines before; it fails
    while `<scratch>/sbatch.fail` holds a count above 0, counting it down, and refuses for good, in Slurm's words, each
    script `<scratch>/sbatch.refuse` names on a line `<script>|<words>`. While `<scratch>/sbatch.lose` holds a count
    above 0 it queues the job and answers with an error, as a controller too busy to answer does."""
    bin_ = scratch / "bin"
    bin_.mkdir(exist_ok=True)
    log, fail = scratch / "sbatch.log", scratch / "sbatch.fail"
    (bin_ / "sbatch").write_text(f"""#!/bin/bash
exec 9>>{scratch / 'sbatch.lock'}
flock 9                                   # the overseer's threads submit at once: one at a time, as Slurm numbers them
if [ -s {fail} ] && [ "$(cat {fail})" -gt 0 ]; then
  echo $(( $(cat {fail}) - 1 )) > {fail}
  echo "sbatch: error: QOSMaxSubmitJobPerUserLimit" >&2
  exit 1
fi
while IFS='|' read -r script words; do
  case "$*" in *"$script"*) echo "sbatch: error: Batch job submission failed: $words" >&2; exit 1 ;; esac
done < <(cat {scratch / 'sbatch.refuse'} 2>/dev/null)
n=$(cat {log} 2>/dev/null | wc -l)
echo "$*" >> {log}
if [ -s {scratch / 'sbatch.lose'} ] && [ "$(cat {scratch / 'sbatch.lose'})" -gt 0 ]; then
  echo $(( $(cat {scratch / 'sbatch.lose'}) - 1 )) > {scratch / 'sbatch.lose'}
  echo "sbatch: error: Batch job submission failed: Unexpected message received" >&2
  exit 1
fi
echo $(( 1000 + n ))
""", encoding="utf-8")
    (bin_ / "sbatch").chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_}{os.pathsep}{os.environ['PATH']}")
    return log


def stub_squeue(scratch: Path, monkeypatch) -> None:
    """`squeue` first on PATH, over `stub_sbatch`'s log: asked by `--name`, every job submitted as `<id>|<comment>`;
    asked by `-j`, none. It fails while `<scratch>/squeue.fail` is there."""
    stub(scratch, monkeypatch, "squeue", f"""[ -e {scratch / 'squeue.fail'} ] && {{ echo 'slurm_load_jobs error' >&2; exit 1; }}
case "$*" in *--name*) awk '{{ c = "(null)"; for (i = 1; i <= NF; i++) if ($i ~ /^--comment=/) c = substr($i, 11); print 999 + NR "|" c }}' {scratch / 'sbatch.log'} 2>/dev/null ;; esac
exit 0""")


def plain(call: str) -> str:
    """An sbatch call without its `--comment`, which names the job for Slurm to be asked by."""
    return " ".join(word for word in call.split(" ") if not word.startswith("--comment="))


def calls(scratch: Path) -> list[str]:
    path = scratch / "sbatch.log"
    return path.read_text(encoding="utf-8").splitlines() if path.exists() else []


class Clock:
    def __init__(self):
        self.t = T0

    def __call__(self) -> int:
        return self.t


class Mono:
    """The submitter's monotonic clock, a test's."""
    def __init__(self):
        self.t = 0.0

    def __call__(self) -> float:
        return self.t


def slurm_run(scratch: Path, tasks, points, *, merged: dict, workers: dict[int, int], stages=()):
    conn = made(scratch, tasks, points)
    conn.execute("UPDATE launches SET scheduler = 'slurm'")
    workdb.set_meta(conn, workers=json.dumps({str(k): v for k, v in workers.items()}))
    conn.close()
    run = scratch / "run"
    run.mkdir(exist_ok=True)
    (run / "slurm.json").write_text(json.dumps(merged), encoding="utf-8")
    for size in workers:
        (run / f"foreman.{size}.sbatch").write_text("#!/bin/bash\n", encoding="utf-8")
    for stage in stages:
        (run / f"stage.{stage}.sbatch").write_text("#!/bin/bash\n", encoding="utf-8")


class Staffed:
    def __init__(self, record, **settings):
        self.clock, self.mono = Clock(), Mono()
        self.ctx = zmq.asyncio.Context()
        self.ov = Overseer(record, 1, desk="inproc://desk", beats="inproc://beats", context=self.ctx, settings=settings,
                           workdir=record / "work", complete=lambda spec: None, clock=self.clock)
        self.ov.start()
        self.ov.submitter.clock = self.mono

    async def until(self, done, seconds: float = 10.0):
        """Turns and tends until `done()`: a tend handles what Slurm's threads answered."""
        end = time.monotonic() + seconds
        while True:
            self.ov.turn()
            self.ov.flush()
            self.ov.tend()                             # Slurm is tended each state_every, as serve does
            if done():
                return
            assert time.monotonic() < end, "the answer never came"
            await asyncio.sleep(0.02)

    def rows(self):
        return self.ov.conn.execute("SELECT staff, kind, size, state, job, slots FROM staff WHERE kind != 'overseer' "
                                    "ORDER BY staff").fetchall()

    def close(self):
        self.ov.close()
        self.ctx.term()


def ran(coroutine_of, staff):
    async def go():
        try:
            return await coroutine_of(staff)
        finally:
            staff.close()
    return asyncio.run(go())
