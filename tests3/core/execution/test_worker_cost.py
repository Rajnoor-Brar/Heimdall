"""What a worker costs (round 62 P5c): its resident memory as a process and inline (a coroutine beside its foreman),
each with P5b's point, held within a factor of two of `core.logging.costs.WORKER`; the inline worker's products equal
today's; and no worker module brings in matplotlib, yoda, pyarrow or textual, after its import or after its task."""

from __future__ import annotations

import asyncio
import json
import os
import subprocess
import sys
import textwrap

import pytest

from conftest import REPO
from core.execution import wire
from core.logging import costs
from fake_foreman import Foreman, launch, spec_of
from helpers import trees  # noqa: F401  (a fixture)
from staff import differing, products, read_root, read_yoda, today, worker_process  # noqa: F401  (today: a fixture)

pytestmark = pytest.mark.usefixtures("trees", "work_built")

#: The inline worker, in a process of its own: its imports' heavy packages after the worker's import and after its
#: task, its resident set before the task and its peak to the commit (the peak reset before the task).
HARNESS = textwrap.dedent("""
    import asyncio, json, sys
    from pathlib import Path
    from core.execution import wire
    from core.execution import worker as workermod
    from fake_foreman import FAST, Foreman, kinds, launch, spec_of
    HEAVY = {"matplotlib", "yoda", "pyarrow", "textual"}

    def heavy():
        return sorted({name.split(".")[0] for name in sys.modules} & HEAVY)

    def kib(key):
        return next(int(line.split()[1]) for line in open("/proc/self/status") if line.startswith(key))

    imported = heavy()
    run = launch()
    name, spec = spec_of(run)
    seen = {"base_kib": kib("VmRSS")}
    Path("/proc/self/clear_refs").write_text("5")          # the peak from here on

    async def go():
        foreman = Foreman(Path(sys.argv[1]), run.uuid)
        worker = workermod.Worker("w_01_001", desk=foreman.desk_at, beats=foreman.beats_at, run=run.uuid,
                                  record=run.record, context=foreman.context, settings=FAST, cores=2)
        try:
            heard, _ = await asyncio.gather(
                foreman.drive(wire.Assign(task=name, fence=1, spec=spec),
                              at_commit=lambda body: seen.update(peak_kib=kib("VmHWM"))), worker.serve())
        finally:
            foreman.close()
        return heard

    heard = asyncio.run(go())
    print(json.dumps({"imported": imported, "after_task": heavy(), "kinds": kinds(heard), **seen}))
""")


def _inline(scratch) -> dict:
    env = dict(os.environ, PYTHONPATH=os.pathsep.join(filter(None, [str(REPO / "framework3"), str(REPO / "tests3"),
                                                                     os.environ.get("PYTHONPATH")])))
    done = subprocess.run([sys.executable, "-c", HARNESS, str(scratch)], env=env, capture_output=True, text=True,
                          timeout=900)
    assert done.returncode == 0, done.stderr[-3000:]
    return json.loads(done.stdout.splitlines()[-1])


def _process(scratch) -> float:
    """A worker process's peak resident set (MB) at its commit."""
    run = launch()
    name, spec = spec_of(run)
    peak = {}

    async def go():
        foreman = Foreman(scratch, run.uuid)
        process = worker_process(foreman, run, level=2)

        def read(body):
            with open(f"/proc/{process.pid}/status") as status:
                peak["kib"] = next(int(line.split()[1]) for line in status if line.startswith("VmHWM"))
        try:
            await asyncio.wait_for(foreman.drive(wire.Assign(task=name, fence=1, spec=spec), at_commit=read),
                                   timeout=900)
        finally:
            foreman.close()
        assert await asyncio.to_thread(process.wait, 60) == 0

    asyncio.run(go())
    return peak["kib"] / 1024


def test_an_inline_worker_imports_nothing_heavy_and_makes_todays_products(scratch, today):
    seen = _inline(scratch)
    assert seen["kinds"] == ["Want", "Started", "Commit", "Committed", "Want", "Bye"]
    assert seen["imported"] == [] and seen["after_task"] == []
    ours, theirs = products(scratch / "results"), products(today / "results")
    assert ours.keys() == theirs.keys() and ours
    for product in ours:
        read = read_yoda if product.endswith(".yoda") else read_root
        assert not differing(read(ours[product]), read(theirs[product])), product
    inline_mb = (seen["peak_kib"] - seen["base_kib"]) / 1024
    assert costs.WORKER["inline_mb"] / 2 <= max(inline_mb, 0.0) <= costs.WORKER["inline_mb"] * 2, inline_mb


def test_a_worker_process_costs_what_costs_says(scratch):
    process_mb = _process(scratch)
    assert costs.WORKER["process_mb"] / 2 <= process_mb <= costs.WORKER["process_mb"] * 2, process_mb
