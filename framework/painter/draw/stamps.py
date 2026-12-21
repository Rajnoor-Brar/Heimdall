"""A drawing's stamps (round 41 P5.2, V545, doc:plot-backends): stamps.json beside what a set draws, {job id: {"stamp",
"look", "formats", "writes"}}. A job's stamp is the sha256 of what it is drawn from: the numbers' stamp, the slice of the
look it is given and reads alone (`sliced`), its formats, the drawing code and what it draws. A job whose stamp is stored
and whose files are all there is kept (draw.pool); one done whole is recorded at once, so a stop leaves the stamps of
what it finished and the next pass draws the rest.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from core.primitives import fileio

FILE = "stamps.json"


def stamp_of(**parts) -> str:
    """The sha256 of the canonical JSON of `parts`."""
    return hashlib.sha256(json.dumps(parts, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")).hexdigest()


def sliced(look: dict, uses: tuple[str, ...]) -> dict:
    """The sections `uses` of a resolved look: all a job is given, and all its stamp holds."""
    return {name: look[name] for name in uses if name in look}


def leaves(table: dict, at: str = "") -> dict:
    """A look's leaves by their dotted keys."""
    out = {}
    for key, value in table.items():
        if isinstance(value, dict):
            out.update(leaves(value, f"{at}{key}."))
        else:
            out[f"{at}{key}"] = value
    return out


def changed(entry: dict | None, look: dict | None, formats) -> str:
    """Why a stamped job is drawn again, from its stored entry: the first dotted key, sorted, where its look and the
    stored one differ; `formats` when its formats moved; `drawing code` when neither did (the code, or what it draws).
    "" when it was never drawn."""
    if entry is None:
        return ""
    old, new = leaves(entry.get("look") or {}), leaves(look or {})
    keys = sorted(k for k in old.keys() | new.keys() if old.get(k) != new.get(k))
    if keys:
        return keys[0]
    return "formats" if list(entry.get("formats") or []) != list(formats or []) else "drawing code"


class Stamps:
    """A folder's stamps.json: what each job drawn there was drawn from, in `formats` (its set's). `redraw`: no job
    kept (--redraw), each recorded again; `fresh`: what is stored is not read (a set measured again, its folder
    cleared). `path`: the stamps.json, when it is not in `folder` (a stat set's, in its numbers/: round 53)."""

    def __init__(self, folder: Path, formats=(), redraw: bool = False, fresh: bool = False, path: Path | None = None):
        self.folder, self.redraw, self.path = Path(folder), redraw, Path(path) if path else Path(folder) / FILE
        self.formats = list(formats)
        self.stored: dict = {}
        if not fresh and self.path.is_file():
            try:
                self.stored = json.loads(self.path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                self.stored = {}

    def kept(self, job) -> bool:
        """Whether `job` need not be drawn: its stamp stored, and every file it writes there."""
        entry = self.stored.get(job.id)
        return (not self.redraw and bool(job.stamp) and entry is not None and entry.get("stamp") == job.stamp
                and all(Path(path).is_file() for path in job.writes))

    def done(self, job) -> None:
        """`job` done whole: its entry written at once; the files an older drawing of it wrote and it did not (a format
        no longer drawn) removed."""
        if not job.stamp:
            return
        writes = self._own(job.writes)
        for rel in set(self.stored.get(job.id, {}).get("writes", [])) - set(writes):
            (self.folder / rel).unlink(missing_ok=True)
        self.stored[job.id] = {"stamp": job.stamp, "look": job.look, "formats": self.formats, "writes": writes}
        self.save()

    def why(self, job) -> str:
        """Why `job` is drawn again (`changed`), "" when it never was."""
        return changed(self.stored.get(job.id), job.look, self.formats)

    def prune(self, listed: set[str]) -> None:
        """Every job stored and not listed now (bars turned off, a landscape's pair gone): its files and its entry
        removed."""
        gone = [job_id for job_id in self.stored if job_id not in listed]
        for job_id in gone:
            for rel in self.stored.pop(job_id).get("writes", []):
                (self.folder / rel).unlink(missing_ok=True)
        if gone:
            self.save()

    def save(self) -> None:
        self.folder.mkdir(parents=True, exist_ok=True)
        fileio.write_atomic(self.path, json.dumps(self.stored, sort_keys=True, indent=1) + "\n")

    def _own(self, writes) -> list[str]:
        """The files of `writes` in this folder, relative to it: what an entry keeps (a typeset summary's working PDF,
        under .cache/, is not)."""
        here = self.folder.resolve()
        return sorted(Path(p).resolve().relative_to(here).as_posix() for p in writes
                      if Path(p).resolve().is_relative_to(here))
