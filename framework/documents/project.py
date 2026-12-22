"""framework/documents/project.py — a document's TeX project in its folder (round 43 P4.2, R43 § TeX and latexmk, D18,
D19): Heimdall writes the files of its manifest alone, removes one it wrote that a new build has not, and never
touches another file there.

* `write(folder, files, notes, views)`: `files` {path in the project: text} (documents/tex.py's `project`), each
  written when it changed; the work dir's notes for this document (`notes`: `<work dir>/notes/<document>/`, a
  `<section>.tex` each) copied in as `notes/<section>.tex`, which main.tex inputs after its section; `figures` a
  relative link to `views`, the folder the figures are under. The manifest (MANIFEST) lists what it wrote. A path the
  last manifest listed and this one does not is removed: a section dropped from the tree takes its file with it.
* A note is never written where it lives: Heimdall copies it in at each build, and your edit stays in the work dir.

A path outside the folder, or a file Heimdall did not write standing where it would write one, is refused
(ValueError), the file left as it is.
"""

from __future__ import annotations

import os
from pathlib import Path

from core.primitives.fileio import write_atomic

from .tex import slug

#: The project's manifest: a line a path Heimdall wrote there.
MANIFEST = ".heimdall-manifest"
#: The link to the figures' folder.
FIGURES = "figures"


def manifest(folder: Path) -> list[str]:
    """The paths the last build wrote in `folder` (none when it has no manifest)."""
    path = Path(folder) / MANIFEST
    return path.read_text(encoding="utf-8").split() if path.is_file() else []


def _inside(folder: Path, name: str) -> Path:
    """`name` in `folder`, refused when it would leave it (absolute, or `..`)."""
    norm = os.path.normpath(name)
    if os.path.isabs(norm) or norm in (".", "..") or norm.startswith(".." + os.sep):
        raise ValueError(f"{name!r} is outside the project {folder}")
    return folder / norm


def write(folder: Path, files: dict[str, str], notes: Path | None = None, views: Path | None = None) -> list[str]:
    """The project in `folder` (see the module's doc): its files, the notes copied in, the figures linked; returns the
    manifest's paths."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    old = set(manifest(folder))
    wanted = dict(files)
    if notes is not None and Path(notes).is_dir():
        for note in sorted(Path(notes).glob("*.tex")):
            wanted[f"notes/{slug(note.stem)}.tex"] = note.read_text(encoding="utf-8")
    for name in [*wanted, *([FIGURES] if views is not None else [])]:
        path = _inside(folder, name)
        if name not in old and (path.exists() or path.is_symlink()) and not (name == FIGURES and path.is_symlink()):
            raise ValueError(f"{path} is not Heimdall's (its manifest does not list it): left as it is")
    for name, text in wanted.items():
        path = _inside(folder, name)
        if not path.is_file() or path.read_text(encoding="utf-8") != text:
            path.parent.mkdir(parents=True, exist_ok=True)
            write_atomic(path, text)
    if views is not None:
        link, target = folder / FIGURES, os.path.relpath(Path(views).resolve(), folder.resolve())
        if not (link.is_symlink() and os.readlink(link) == target):
            if link.is_symlink():
                link.unlink()
            link.symlink_to(target, target_is_directory=True)
        wanted[FIGURES] = ""
    for name in sorted(old - set(wanted)):
        path = _inside(folder, name)
        if path.is_symlink() or path.is_file():
            path.unlink()
        parent = path.parent
        while parent != folder and parent.is_dir() and not any(parent.iterdir()):
            parent.rmdir()
            parent = parent.parent
    listed = sorted(wanted)
    write_atomic(folder / MANIFEST, "\n".join(listed) + "\n")
    return listed
