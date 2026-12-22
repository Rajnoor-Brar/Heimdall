"""The Demo launched on Slurm from inside an image, end to end, as a user of the shim types it: `<shims>/heimdall run
Demo/jets single --with slurm --wait`. The image is `test_image_run`'s stand-in (a clean environment, a PATH without
Slurm, this machine's stack as the image's own); Slurm is `tests/fake_slurm.py`, on the host's side alone. The Run ends
`done`, each job having started by the shim, and its products are those of the same errand run direct."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import REPO, WORK
from core.execution import initiator
from helpers import trees  # noqa: F401  (a fixture)
from staff import differing, products, read_root, read_yoda

for folder in (REPO / "tests" / "integration", REPO / "tests" / "core" / "primitives"):
    sys.path.insert(0, str(folder))
from test_direct_demo import identities, the_record  # noqa: E402
from test_image_run import RUNTIME  # noqa: E402
from test_slurm_emulated import CONFIG, EVENTS, KEY, RUNS, SLURM, all_ended, kinds, slurm  # noqa: E402,F401

pytestmark = [pytest.mark.slow, pytest.mark.usefixtures("trees", "work_built")]


@pytest.fixture
def shim(scratch):
    """(the shim, the host's environment it runs in): a fake `apptainer` and an image of that name."""
    runtime = scratch / "runtime"
    runtime.mkdir()
    (runtime / "apptainer").write_text(RUNTIME, encoding="utf-8")
    (runtime / "apptainer").chmod(0o755)
    sif = scratch / "stand-in.sif"
    sif.write_text("x", encoding="utf-8")
    made = subprocess.run([str(REPO / "launch.sh"), "--install-shim", str(scratch / "shims")], timeout=60,
                          env={**os.environ, "APPTAINER_CONTAINER": str(sif)}, capture_output=True, text=True, encoding="utf-8")
    assert made.returncode == 0, made.stderr
    env = {"INSIDE_PATH": os.environ["PATH"], "INSIDE_PROGRAM": str(Path(os.environ["HEIMDALL_INSTALL"]).parent),
           "INSIDE_LAUNCH": str(REPO / "launch.sh")}
    return scratch / "shims" / "heimdall", env, runtime


def test_the_demo_launched_from_inside_an_image_equals_a_direct_run(shim, slurm, scratch, tmp_path_factory):  # noqa: F811
    path, inside, runtime = shim
    fake, state = slurm
    run = ["run", CONFIG, KEY, *EVENTS, "--wait", "--runs", json.dumps(RUNS)]
    env = {**os.environ, **fake, **inside, "PATH": f"{runtime}{os.pathsep}{fake['PATH']}"}
    done = subprocess.run([str(path), *run, "--with", "slurm", *SLURM], cwd=WORK, env=env, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=900)
    assert done.returncode == 0, done.stdout[-3000:] + done.stderr[-3000:]
    jobs = kinds(state)
    assert len(jobs["overseer"]) == 1 and jobs["foreman"]
    for job in jobs["overseer"] + jobs["foreman"]:
        assert Path(job["script"]).read_text(encoding="utf-8").rstrip().splitlines()[-1].startswith(f"exec {path} staff ")
    ends = [l for l in initiator.attempts(the_record(scratch, CONFIG) / "logs" / initiator.ATTEMPTS) if l["kind"] == "end"]
    assert [l["verdict"] for l in ends] == ["done"]
    all_ended(state)

    where = tmp_path_factory.mktemp("direct")
    roots = {f"HEIMDALL_{r.upper()}": str(where / r) for r in ("records", "cache", "results")}
    direct = subprocess.run([str(REPO / "framework" / "bin" / "heimdall"), *run], cwd=WORK, capture_output=True, text=True,
                            env={**os.environ, **roots, "PY3": sys.executable}, encoding="utf-8", errors="replace", timeout=900)
    assert direct.returncode == 0, direct.stdout[-3000:] + direct.stderr[-3000:]
    assert identities(scratch) == identities(where) and identities(scratch)
    ours, theirs = products(scratch / "results"), products(where / "results")
    assert ours.keys() == theirs.keys() and ours
    for product in ours:
        read = read_yoda if product.endswith(".yoda") else read_root
        assert not differing(read(ours[product]), read(theirs[product])), product
