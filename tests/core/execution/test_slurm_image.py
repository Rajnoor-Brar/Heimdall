"""`heimdall run --with slurm` from inside an Apptainer image: every Slurm command the staff run goes to the host by the
shim's relay (recipes/platforms/container/shim.sh), and each job starts by the shim, so it runs in the image its plan was
made in. Nothing runs Apptainer here: test_image_run's fake runtime is the image, its PATH without Slurm; the stub sbatch,
squeue and scancel are on the host's."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "primitives"))
from test_image_run import REPO, shim, shimmed  # noqa: E402,F401


def in_image(shimmed, code: str) -> list:  # noqa: F811
    """What `code` leaves in `out`, run by the image's Python inside the image."""
    work, path, _, _ = shimmed
    done = shim(work, path, "--raw", "env", f"PYTHONPATH={REPO / 'framework'}", "python3", "-c",
                f"import json, shutil\nfrom pathlib import Path\nassert shutil.which('sbatch') is None\n{code}\n"
                "print(json.dumps(out))")
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout.strip().splitlines()[-1])


def test_the_staffs_slurm_commands_run_on_the_host(shimmed):  # noqa: F811
    out = in_image(shimmed, "from core.execution import slurm\n"
                            "job = slurm.sbatch(Path('x.sbatch'), 'f01', options=('--dependency=afterany:7',))\n"
                            "slurm.scancel(job, pending=True)\n"
                            "slurm.squeue([job])\nslurm.sacct(job)\nout = [job]")
    assert out == ["101"]
    calls = shimmed[0].calls()
    assert calls[0] == "sbatch --parsable --dependency=afterany:7 x.sbatch f01"
    assert "scancel --state=PENDING 101" in calls and any(c.startswith("squeue -h -j 101") for c in calls), calls


def test_a_live_run_is_looked_for_on_the_hosts_slurm(shimmed):  # noqa: F811
    """`runs --stop --force`'s scancel, and a launch's own look for its Run's name (failing closed on a Slurm site)."""
    in_image(shimmed, "from core.cli import runs\nfrom core.execution import initiator\n"
                      "out = runs.scancel(['55'])\nlive = Path('nothing-live'); live.mkdir()\n"
                      "initiator.check_live(live, 'A/E/01', '0123456789ab', lost_after=0, sleep=lambda s: None)")
    calls = shimmed[0].calls()
    assert "scancel 55" in calls and any(c.startswith("squeue -h --name heimdall-01234567") for c in calls), calls


def test_every_job_of_a_launch_starts_by_the_shim(shimmed):  # noqa: F811
    work, path, _, sif = shimmed
    done = shim(work, path, "run", "--with", "slurm", "P/c")
    assert [c.split()[0] for c in work.calls()].count("sbatch") == 1, done.stdout + done.stderr      # the overseer's
    scripts = sorted((work.root / "records").rglob("run/*.sbatch"))
    assert {s.name.partition(".")[0] for s in scripts} >= {"overseer", "foreman"}
    for script in scripts:
        text = script.read_text(encoding="utf-8")
        assert "source " not in text and f"export HEIMDALL_IMAGE={sif}" in text, script.name
        assert text.rstrip().splitlines()[-1].startswith(f"exec {path} staff "), script.name


def test_an_image_a_native_plan_names_is_refused_with_why(shimmed):  # noqa: F811
    """Its jobs would run the image's binaries under identities hashed from this machine's. From inside that image the
    key says what is so; another image's name is refused there too."""
    work, path, _, sif = shimmed
    work.config(cluster_lines=f'time = "00:10:00"\nimage = "{sif}"')
    native = work.heimdall("run", "--with", "slurm", "P/c", "--plan")
    assert native.returncode == 2 and "[slurm] image" in native.stderr and "plan in the image" in native.stderr, native.stderr
    done = shim(work, path, "run", "--with", "slurm", "P/c", "--plan")
    assert done.returncode == 0, done.stderr
    other = sif.with_name("other.sif")
    other.write_text("x", encoding="utf-8")
    work.config(cluster_lines=f'time = "00:10:00"\nimage = "{other}"')
    done = shim(work, path, "run", "--with", "slurm", "P/c", "--plan")
    assert done.returncode == 2 and "[slurm] image" in done.stderr and str(sif) in done.stderr, done.stderr


def test_an_image_without_heimdalls_packages_runs_on_its_venv(shimmed, tmp_path):  # noqa: F811
    """`env/overhaul.sh` inside an image makes `<Himinbjorg>/venv-image/` over the image's Python; `heimdall` takes it
    while the image's own base lacks the packages, and the image's own once it has them."""
    import subprocess
    image, machine = tmp_path / "image", tmp_path / "machine"
    base = image / "base" / ".pixi" / "envs" / "default"
    for python, says in ((base / "bin" / "python", "the image's"), (machine / "venv-image" / "bin" / "python", "the venv's")):
        python.parent.mkdir(parents=True)
        python.write_text(f'#!/bin/sh\necho "{says}"\n', encoding="utf-8")
        python.chmod(0o755)
    env = {k: v for k, v in os.environ.items() if k != "PY3"} | {"HIMINBJORG": str(machine), "HIMINBJORG_IMAGE": str(image)}

    def taken() -> str:
        return subprocess.run([str(REPO / "framework" / "bin" / "heimdall"), "help"], env=env, capture_output=True, text=True,
                              encoding="utf-8", timeout=30).stdout.strip()
    assert taken() == "the venv's"
    (base / "lib" / "python3.12" / "site-packages" / "msgspec").mkdir(parents=True)
    assert taken() == "the image's"
    env.pop("HIMINBJORG_IMAGE")
    (machine / "base" / ".pixi" / "envs").mkdir(parents=True)
    (machine / "base" / ".pixi" / "envs" / "default").symlink_to(base, target_is_directory=True)
    assert taken() == "the image's"                                          # natively the venv of an image is not looked at
