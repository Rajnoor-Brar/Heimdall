"""Apptainer images of Heimdall and a Himinbjorg (rank 0; doc:environment, V150).

The runtime is the system's: `apptainer`, else SingularityCE's `singularity` (setuid or user namespaces: an
admin's, never Himinbjorg's). An image holds /opt/heimdall (a clean copy of this checkout) and
/opt/himinbjorg (a Himinbjorg built inside it, by recipes/platforms/container/heimdall.def), and lives in
Himinbjorg's images/. Work dirs stay outside, bound at their own paths. The installer builds one (recipes/engine/images.py:
./install.sh's mode i, or `heimdall u-env image build`); `heimdall u-env image` lists them; `gjallarhorn --image`
(launch.sh) runs in one, as does each job of a launch made inside one.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

from .errors import HeimdallError, did_you_mean
from .paths import himinbjorg

RUNTIMES = ("apptainer", "singularity")
#: Where a running image says its labels (Apptainer and SingularityCE both).
LABELS = Path("/.singularity.d/labels.json")


def runtime() -> str:
    """The system's Apptainer (or SingularityCE)."""
    for name in RUNTIMES:
        if found := shutil.which(name):
            return found
    raise HeimdallError("no apptainer (or singularity) on PATH",
                   hint="the system's: `sudo apt install apptainer`, or a cluster's `module load apptainer`")


def images_dir() -> Path:
    return himinbjorg() / "images"


def image_path(name: str) -> Path:
    """An image by name (a file of <Himinbjorg>/images/, without .sif) or by path."""
    if "/" in name or name.endswith(".sif"):
        path = Path(name).expanduser()
    else:
        path = images_dir() / f"{name}.sif"
    if not path.is_file():
        known = sorted(p.stem for p in images_dir().glob("*.sif"))
        raise HeimdallError(f"no image {path}", hint=did_you_mean(name, known) or
                       (f"the images: {', '.join(known)}" if known else "heimdall u-env image build makes one"))
    return path.resolve()


def labels(sif: Path) -> dict[str, str]:
    """An image's labels (`inspect --labels`: "key: value" lines)."""
    done = subprocess.run([runtime(), "inspect", "--labels", str(sif)], capture_output=True, text=True,
                          encoding="utf-8")
    return dict(line.split(": ", 1) for line in done.stdout.splitlines() if ": " in line)


def listing() -> list[str]:
    """`heimdall u-env image`: the images of this Himinbjorg, with what they hold."""
    found = sorted(images_dir().glob("*.sif"))
    if not found:
        return [f"no image in {images_dir()}: heimdall u-env image build [packages=@kit] makes one"]
    rows = []
    for sif in found:
        held = labels(sif) if any(shutil.which(r) for r in RUNTIMES) else {}
        rows.append(f"{sif.stem:20} {sif.stat().st_size / 2**30:5.1f} GB  "
                    + "  ".join(f"{k.removeprefix('heimdall.')}={v}" for k, v in held.items() if k.startswith("heimdall.")))
    return rows


def inside() -> dict | None:
    """The image this process runs in (for provenance): its path and labels; None outside one."""
    path = os.environ.get("APPTAINER_CONTAINER") or os.environ.get("SINGULARITY_CONTAINER")
    if not path:
        return None
    try:
        held = json.loads(LABELS.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        held = {}
    return {"path": path, "labels": {k: v for k, v in held.items() if k.startswith("heimdall.")}}
