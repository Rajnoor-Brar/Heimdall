#!/usr/bin/env python3
"""recipes/madgraph7.py — what MadGraph 7's prompt installs that needs more than recipes/madgraph.py gives
(doc:build-fixes). build_stack.py's madgraph7 step runs it; standard library only.

  madgraph7.py extras MG STASH      RunningCoupling into MG/Template/Running and MadSTR into MG/PLUGIN/MadSTR, as
                                    `install RunningCoupling` and `install MadSTR` would, but each archive checked
                                    against its sha256 and kept in STASH
  madgraph7.py prompt MG LINE …     each LINE given to MG's own prompt, one session; its failure is this step's (the
                                    prompt itself exits 0 whatever a command did)
"""

from __future__ import annotations

import hashlib
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
from pathlib import Path

UCL, INFN = "http://madgraph.phys.ucl.ac.be/Downloads", "http://madgraph.mi.infn.it/Downloads"

#: Each extra: (the archive's name, [(url, sha256)], the folder in it, where that goes in MG). MadSTR's two mirrors
#: pack the same files differently.
EXTRAS = (
    ("RunningCoupling.tgz",
     [(f"{UCL}/RunningCoupling.tgz", "473ca6de11f879f72d2e76f3ce64c65640c3012e19dd746e8e913c00d1b21083"),
      (f"{INFN}/RunningCoupling.tgz", "473ca6de11f879f72d2e76f3ce64c65640c3012e19dd746e8e913c00d1b21083")],
     "Template/Running", "Template/Running"),
    ("MadSTR_V33.tar.gz",
     [(f"{UCL}/MadSTR/MadSTR_V33.tar.gz", "a78a9a7a24d50e39944ea4df7e01b03b7d05cdb9372e7f3a219230a59a1d98ef"),
      (f"{INFN}/MadSTR/MadSTR_V33.tar.gz", "c7f23376bbd5d3ba304de5c9682fef23d15c1ac648f1a07e2bf9c8431111b911")],
     "MadSTR", "PLUGIN/MadSTR"),
)


def fetched(name: str, mirrors: list[tuple[str, str]], stash: Path) -> Path:
    archive = stash / name
    known = {sha for _, sha in mirrors}
    if archive.is_file() and hashlib.sha256(archive.read_bytes()).hexdigest() in known:
        return archive
    for url, sha in mirrors:
        try:
            with urllib.request.urlopen(url, timeout=60) as answer:
                data = answer.read()
        except OSError as failure:
            print(f"madgraph7.py: {url}: {failure}")
            continue
        if (got := hashlib.sha256(data).hexdigest()) != sha:
            print(f"madgraph7.py: {url}: sha256 {got}, not {sha}: not used")
            continue
        archive.write_bytes(data)
        return archive
    sys.exit(f"madgraph7.py: {name}: no mirror gave it")


def extras(mg: Path, stash: Path) -> None:
    for name, mirrors, inside, goes in EXTRAS:
        archive = fetched(name, mirrors, stash)
        with tempfile.TemporaryDirectory(dir=mg) as scratch:
            with tarfile.open(archive) as tar:
                tar.extractall(scratch, filter="data")
            target = mg / goes
            shutil.rmtree(target, ignore_errors=True)
            shutil.move(Path(scratch) / inside, target)
        print(f"madgraph7.py: {target}")


def prompt(mg: Path, lines: list[str]) -> None:
    with tempfile.NamedTemporaryFile("w", suffix=".mg", encoding="utf-8") as card:
        card.write("\n".join(lines) + "\n")
        card.flush()
        run = subprocess.run([sys.executable, str(mg / "bin" / "madgraph"), card.name], cwd=mg, text=True,
                             encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT)
    print(run.stdout)
    bad = [line for line in run.stdout.splitlines() if "Error detected in" in line or "command not executed" in line]
    if run.returncode or bad:
        sys.exit("madgraph7.py: MadGraph 7's prompt failed: " + (bad[0] if bad else f"exit {run.returncode}"))


def main(argv: list[str]) -> None:
    if len(argv) < 3 or argv[0] not in ("extras", "prompt"):
        sys.exit(__doc__)
    mg = Path(argv[1]).resolve()
    if argv[0] == "extras":
        extras(mg, Path(argv[2]))
    else:
        prompt(mg, argv[2:])


if __name__ == "__main__":
    main(sys.argv[1:])
