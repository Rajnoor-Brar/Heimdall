#!/usr/bin/env python3
"""recipes/texlive.py — Heimdall's own TeX Live (round 43 P6), from recipes/config/texlive.toml; standard library only.

  texlive.py install [STACK]   install-tl, unpacked from <forge>/downloads/texlive/<installer>, with a profile:
                               TEXDIR <STACK>/texlive/<year> (STACK: $HEIMDALL_INSTALL, else ~/Himinbjorg/stack),
                               the scheme, no docs, no sources, nothing written outside TEXDIR; then tlmgr
                               installs the packages. Its log: <forge>/logs/texlive.log. Start it detached and
                               light (docs/rules/invariants.md § Machine).
  texlive.py check [STACK]     each file documents/typeset.py needs (both engines) found by the new tree's
                               kpsewhich; the missing named, exit 1.

The installer is never fetched here: a download is asked first, and lands in <forge>/downloads/texlive/.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tarfile
import tempfile
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
HIMINBJORG = Path(os.environ.get("HIMINBJORG") or Path.home() / "Himinbjorg")
FORGE = Path(os.environ.get("HEIMDALL_FORGE") or HIMINBJORG / "forge")


def recipe() -> dict:
    return tomllib.loads((HERE / "config" / "texlive.toml").read_text(encoding="utf-8"))["texlive"]


def texdir(stack: Path, year: int) -> Path:
    return stack / "texlive" / str(year)


def bindir(root: Path) -> Path:
    found = sorted((root / "bin").glob("*/kpsewhich"))
    if not found:
        raise SystemExit(f"texlive.py: no bin/<arch>/kpsewhich under {root}")
    return found[0].parent


def profile(root: Path, scheme: str) -> str:
    keys = {"selected_scheme": scheme, "TEXDIR": root, "TEXMFLOCAL": root / "texmf-local",
            "TEXMFSYSVAR": root / "texmf-var", "TEXMFSYSCONFIG": root / "texmf-config",
            "TEXMFVAR": root / "texmf-var", "TEXMFCONFIG": root / "texmf-config", "TEXMFHOME": root / "texmf-home",
            "instopt_adjustpath": 0, "instopt_adjustrepo": 0, "instopt_letter": 0, "instopt_portable": 1,
            "instopt_write18_restricted": 1, "tlpdbopt_autobackup": 0, "tlpdbopt_install_docfiles": 0,
            "tlpdbopt_install_srcfiles": 0, "tlpdbopt_create_formats": 1}
    return "".join(f"{k} {v}\n" for k, v in keys.items())


def install(stack: Path) -> int:
    r = recipe()
    tarball = FORGE / "downloads" / "texlive" / r["installer"]
    if not tarball.is_file():
        raise SystemExit(f"texlive.py: no {tarball}: fetch {r['repository']}/{r['installer']} there first")
    root = texdir(stack, r["year"])
    if root.exists():
        raise SystemExit(f"texlive.py: {root} is there already: remove it to install again")
    log = FORGE / "logs" / "texlive.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=FORGE) as work, log.open("w", encoding="utf-8") as out:
        with tarfile.open(tarball) as tar:
            tar.extractall(work, filter="data")
        installer = next(Path(work).glob("install-tl-*/install-tl"))
        release = (installer.parent / "release-texlive.txt").read_text(encoding="utf-8").splitlines()[0]
        if not release.rstrip().endswith(str(r["year"])):
            raise SystemExit(f"texlive.py: the installer is {release!r}, the recipe's year {r['year']}")
        (Path(work) / "heimdall.profile").write_text(profile(root, r["scheme"]), encoding="utf-8")
        env = {k: v for k, v in os.environ.items() if not k.startswith(("TEXMF", "TEXINPUTS"))}
        step = ["perl", str(installer), "-no-interaction", "-profile", str(Path(work) / "heimdall.profile"),
                "-repository", r["repository"]]
        out.write(f"$ {' '.join(step)}\n")
        out.flush()
        if subprocess.run(step, stdout=out, stderr=subprocess.STDOUT, env=env).returncode:
            print(f"texlive.py: install-tl failed: {log}")
            return 1
        tlmgr = bindir(root) / "tlmgr"
        step = [str(tlmgr), "install", *r["packages"]]
        out.write(f"$ {' '.join(step)}\n")
        out.flush()
        if subprocess.run(step, stdout=out, stderr=subprocess.STDOUT, env=env).returncode:
            print(f"texlive.py: tlmgr install failed: {log}")
            return 1
    print(f"texlive.py: TeX Live {r['year']} in {root} (log: {log})")
    return check(stack)


def check(stack: Path) -> int:
    sys.path.insert(0, str(HERE.parent / "framework"))
    from documents.typeset import NEEDS, PACKAGES
    root = texdir(stack, recipe()["year"])
    kpsewhich = bindir(root) / "kpsewhich"
    files = list(dict.fromkeys([*(f"{p}.sty" for p in PACKAGES), *(f for e in NEEDS.values() for f in e["files"])]))
    found = subprocess.run([str(kpsewhich), *files], capture_output=True, text=True).stdout.split()
    names = {Path(f).name for f in found}
    missing = [f for f in files if f not in names]
    programs = [p for e in NEEDS.values() for p in e["programs"] if not (bindir(root) / p).exists()]
    if missing or programs:
        print(f"texlive.py: {root} lacks {', '.join(programs + missing)}")
        return 1
    print(f"texlive.py: {root} holds all {len(files)} files and the programs documents/typeset.py needs")
    return 0


def main(argv: list[str]) -> int:
    if not argv or argv[0] not in ("install", "check"):
        print(__doc__)
        return 2
    stack = Path(argv[1]) if len(argv) > 1 else Path(os.environ.get("HEIMDALL_INSTALL") or HIMINBJORG / "stack")
    return install(stack) if argv[0] == "install" else check(stack)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
