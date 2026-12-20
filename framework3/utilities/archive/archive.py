"""An assignment's archive (rank 6, round 64 P10b: today's `runner/archive.py`; V488): `heimdall u-lib archive A` packs its records (with the
library), results and reports, and a copy of its configs and modules, into `<work>/archives/<A>-<YYYYmmdd-HHMM>.tar.gz`,
`MANIFEST.json` its first member; reads the file back against the manifest; then clears what it packed but configs and
modules, and A's `.cache/`. `heimdall u-lib reinstate FILE` unpacks one into a work dir whose A holds nothing, each
member checked first.

The library's links are relative and stay inside `records/<A>/` and `results/<A>/` (library.link_into), so they resolve
wherever the archive is unpacked. Members are paths relative to the work dir (`records/<A>/…`): the folder each lands
in is the work dir's root of that name, or for this work dir its `HEIMDALL_*` variable's when one is set
(paths._rooted)."""

from __future__ import annotations

import hashlib
import io
import json
import os
import shutil
import tarfile
import time
from dataclasses import dataclass, field
from pathlib import Path

from core.primitives import paths
from core.primitives.errors import HeimdallError

#: The folders an archive takes, each with its root's variable: in their order in the file.
ROOTS = (("records", paths.RECORDS_VAR), ("results", paths.RESULTS_VAR), ("reports", paths.REPORTS_VAR),
         ("configs", paths.CONFIGS_VAR), ("modules", None))
#: The ones an archive copies and never clears (V488): the user's own.
KEPT = ("configs", "modules")
#: Where a Run's logstreams are (records/<A>/<E>/<R>/logs/): out unless --with-logs, but its account (round 64 P10b).
LOGS = "logs"
ACCOUNT = "attempts.jsonl"
MANIFEST = "MANIFEST.json"
FOLDER = "archives"
VERSION = 1


def _here(work: Path) -> bool:
    """Whether `work` is this shell's work dir, whose roots its `HEIMDALL_*` variables may move."""
    try:
        return paths.work_root().resolve() == work.resolve()
    except HeimdallError:
        return False


def roots(work: Path) -> dict[str, Path]:
    """Each archived folder's root for the work dir `work`: for this work dir its variable's value when set, else (and
    for any other work dir) `<work>/<name>`."""
    here = _here(work)
    out = {}
    for name, var in ROOTS:
        value = os.environ.get(var) if var and here else None
        out[name] = Path(value).resolve() if value else work / name
    return out


def cache_of(work: Path, assignment: str) -> Path:
    value = os.environ.get(paths.CACHE_VAR) if _here(work) else None
    return (Path(value).resolve() if value else work / ".cache") / assignment


def _sha(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


@dataclass
class Plan:
    """What an archive of `assignment` takes (`taken`: name → folder), what it clears, its file, its members' sizes."""
    work: Path
    assignment: str
    path: Path
    taken: dict[str, Path]
    cleared: list[Path]
    with_logs: bool
    size: int = 0
    files: int = 0
    skipped: list[Path] = field(default_factory=list)


def _skip(rel: Path, name: str, with_logs: bool) -> bool:
    """A Run's logstreams (logs/<attempt>/, logs/plot/) are left out unless --with-logs, but its account,
    logs/attempts.jsonl, which `runs` lists it by (round 64 P10b); never a `.partial` leftover."""
    account = rel.name == ACCOUNT and rel.parent.name == LOGS
    return (name == "records" and not with_logs and LOGS in rel.parts[:-1] and not account) or rel.name.endswith(".partial")


def _walk(folder: Path):
    """Every file and link under `folder`, sorted; a link is never followed (a library link is kept as a link)."""
    for root, dirs, files in os.walk(folder, followlinks=False):
        here = Path(root)
        for d in sorted(dirs):
            if (here / d).is_symlink():
                yield here / d
        dirs[:] = sorted(d for d in dirs if not (here / d).is_symlink())
        for f in sorted(files):
            yield here / f


def plan(work: Path, assignment: str, with_logs: bool = False, now: float | None = None) -> Plan:
    """The archive of `assignment` in `work`: refused when it has no records."""
    where = roots(work)
    if not (where["records"] / assignment).is_dir():
        raise HeimdallError(f"assignment {assignment} has no records here ({where['records'] / assignment})",
                            hint="heimdall utils ls lists the assignments")
    stamp = time.strftime("%Y%m%d-%H%M", time.localtime(now))
    path = work / FOLDER / f"{assignment}-{stamp}.tar.gz"
    for n in range(2, 100):                             # a second archive in the same minute never replaces the first
        if not path.exists():
            break
        path = work / FOLDER / f"{assignment}-{stamp}-{n}.tar.gz"
    taken = {name: where[name] / assignment for name, _ in ROOTS if (where[name] / assignment).exists()}
    cleared = [folder for name, folder in taken.items() if name not in KEPT]
    if cache_of(work, assignment).exists():
        cleared.append(cache_of(work, assignment))
    out = Plan(work, assignment, path, taken, cleared, with_logs)
    for name, folder in taken.items():
        for item in _walk(folder):
            rel = item.relative_to(folder)
            if _skip(rel, name, with_logs):
                out.skipped.append(item)
                continue
            out.files += 1
            out.size += item.lstat().st_size if not item.is_symlink() else 0
    return out


def pack(p: Plan, heimdall: str = "") -> dict:
    """The archive written: `<file>.partial`, its manifest first, then renamed. Returns the manifest."""
    entries = []
    for name, folder in p.taken.items():
        for item in _walk(folder):
            rel = item.relative_to(folder)
            if _skip(rel, name, p.with_logs):
                continue
            member = f"{name}/{p.assignment}/{rel.as_posix()}"
            if item.is_symlink():
                entries.append({"path": member, "link": os.readlink(item)})
            else:
                entries.append({"path": member, "size": item.stat().st_size, "sha256": _sha(item)})
    manifest = {"v": VERSION, "assignment": p.assignment, "work": p.work.name, "heimdall": heimdall,
                "written": time.strftime("%Y-%m-%dT%H:%M:%S"), "taken": list(p.taken), "with_logs": p.with_logs,
                "files": entries}
    p.path.parent.mkdir(parents=True, exist_ok=True)
    partial = p.path.with_name(p.path.name + ".partial")
    with tarfile.open(partial, "w:gz") as tar:
        data = json.dumps(manifest, indent=1).encode()
        info = tarfile.TarInfo(MANIFEST)
        info.size, info.mtime = len(data), int(time.time())
        tar.addfile(info, io.BytesIO(data))
        for name, folder in p.taken.items():
            for item in _walk(folder):
                rel = item.relative_to(folder)
                if not _skip(rel, name, p.with_logs):
                    tar.add(item, arcname=f"{name}/{p.assignment}/{rel.as_posix()}", recursive=False)
    partial.replace(p.path)
    return manifest


def read_manifest(path: Path) -> dict:
    """An archive's manifest, its first member; refused when it is not one of these archives."""
    try:
        with tarfile.open(path, "r:gz") as tar:
            first = tar.next()
            if first is None or first.name != MANIFEST:
                raise HeimdallError(f"{path} is no Heimdall archive: its first member is not {MANIFEST}")
            manifest = json.loads(tar.extractfile(first).read())
    except (tarfile.TarError, OSError, EOFError, ValueError) as error:
        raise HeimdallError(f"{path} cannot be read as an archive: {error}") from None
    if not isinstance(manifest, dict) or not isinstance(manifest.get("assignment"), str) or "files" not in manifest:
        raise HeimdallError(f"{path}'s {MANIFEST} is not an archive's")
    return manifest


def check(path: Path, manifest: dict) -> list[str]:
    """The written archive read back, member by member, against the manifest: what differs (none: it is whole)."""
    want = {e["path"]: e for e in manifest["files"]}
    seen: set[str] = set()
    wrong = []
    try:
        with tarfile.open(path, "r:gz") as tar:
            for member in tar:
                if member.name == MANIFEST:
                    continue
                entry = want.get(member.name)
                if entry is None:
                    if member.isdir():
                        continue
                    wrong.append(f"{member.name}: not in the manifest")
                    continue
                seen.add(member.name)
                if "link" in entry:
                    if not member.issym() or member.linkname != entry["link"]:
                        wrong.append(f"{member.name}: not the link it was")
                    continue
                handle = tar.extractfile(member)
                digest = hashlib.sha256()
                for block in iter(lambda: handle.read(1 << 20), b""):
                    digest.update(block)
                if member.size != entry["size"] or digest.hexdigest() != entry["sha256"]:
                    wrong.append(f"{member.name}: its bytes differ")
    except (tarfile.TarError, OSError, EOFError) as error:
        return [f"it cannot be read whole: {error}"]
    wrong += [f"{name}: missing" for name in want if name not in seen]
    return wrong


def clear(p: Plan) -> int:
    """The cleared folders removed (never configs/ or modules/): the bytes freed."""
    freed = 0
    for folder in p.cleared:
        freed += paths.disk_size(folder) if folder.exists() else 0
        if folder.is_dir() and not folder.is_symlink():
            shutil.rmtree(folder)
        else:
            folder.unlink(missing_ok=True)
    return freed


def _inside(base: str, link_dir: str, target: str, links: set[str]) -> bool:
    """Whether a link at `link_dir` to `target` (relative) stays under `base`, read as paths, not on a filesystem: it
    must not pass through another of the archive's links, whose own target would move it where this reading cannot see
    (a chain of links each inside on paper once led out of the work dir)."""
    if os.path.isabs(target):
        return False
    at = link_dir.split("/")
    steps = [s for s in target.split("/") if s not in ("", ".")]
    for i, step in enumerate(steps):
        if step == "..":
            if not at:
                return False
            at.pop()
            continue
        at.append(step)
        if i < len(steps) - 1 and "/".join(at) in links:
            return False
    joined = "/".join(at)
    return joined == base or joined.startswith(base + "/")


def members(path: Path, manifest: dict) -> list[tarfile.TarInfo]:
    """The archive's members, each checked before anything is written: refused for an absolute path, a `..` part, a
    member outside `<name>/<A>/` of the archived names, a device or other special file, a member under one of the
    archive's links (pack writes none: a library link is a leaf), or a link whose target leaves `records/<A>/` or
    `results/<A>/` (or the folder it is in, for the other names) or passes through another link."""
    assignment = manifest["assignment"]
    names = {name for name, _ in ROOTS}
    with tarfile.open(path, "r:gz") as tar:
        every = [m for m in tar if m.name != MANIFEST]
    links = {"/".join(Path(m.name).parts) for m in every if m.issym()}
    for member in every:
        parts = Path(member.name).parts
        if member.name.startswith("/") or ".." in parts or len(parts) < 2 or parts[0] not in names \
                or parts[1] != assignment:
            raise HeimdallError(f"{path}: member {member.name} would land outside the assignment's folders: refused")
        if not (member.isfile() or member.isdir() or member.issym()):
            raise HeimdallError(f"{path}: member {member.name} is a special file: refused")
        if any("/".join(parts[:k]) in links for k in range(2, len(parts))):
            raise HeimdallError(f"{path}: member {member.name} lies under one of the archive's links: refused")
        if member.issym():
            base = "/".join(parts[:2])
            if not _inside(base, "/".join(parts[:-1]), member.linkname, links):
                raise HeimdallError(f"{path}: link {member.name} → {member.linkname} leaves {base}: refused")
    return every


def unpack(path: Path, work: Path, manifest: dict, checked: list[tarfile.TarInfo]) -> tuple[list[str], list[str]]:
    """The checked members written into `work`'s roots: configs/<A> and modules/<A> only where absent (else into
    `archives/<name>.configs/`). Returns (the folders written, the ones put aside)."""
    assignment = manifest["assignment"]
    where = roots(work)
    aside = work / FOLDER / (Path(path.name).name.removesuffix(".tar.gz") + ".configs")
    present = {name for name in KEPT if (where[name] / assignment).exists()}      # decided before a byte is written
    written: set[str] = set()
    wanted = {m.name for m in checked}
    with tarfile.open(path, "r:gz") as tar:
        for member in tar:
            if member.name not in wanted:
                continue
            parts = Path(member.name).parts
            name = parts[0]
            base = (aside / name if name in present else where[name]) / assignment
            written.add(name)
            target = base / Path(*parts[2:]) if len(parts) > 2 else base
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            if not target.parent.resolve().is_relative_to(base.resolve()):     # a link the target work dir already held
                raise HeimdallError(f"{member.name} would be written through a link out of {base}: stopped there",
                                    hint=f"remove that link in {base}, then reinstate again")
            if member.issym():
                if target.is_symlink() or target.exists():
                    target.unlink()
                target.symlink_to(member.linkname)
                continue
            with tar.extractfile(member) as source, open(target, "wb") as out:
                shutil.copyfileobj(source, out)
            os.chmod(target, member.mode & 0o777)
    put_aside = []
    for name in sorted(present & written):                 # the same as what is there: nothing to put aside
        if _same(aside / name / assignment, where[name] / assignment):
            shutil.rmtree(aside / name)
        else:
            put_aside.append(name)
    if aside.is_dir() and not any(aside.iterdir()):
        aside.rmdir()
    return sorted(written - present), put_aside


def _same(one: Path, two: Path) -> bool:
    """Whether two folders hold the same files, byte for byte (links by their targets)."""
    def listing(folder: Path) -> dict[str, str]:
        return {item.relative_to(folder).as_posix(): ("link:" + os.readlink(item) if item.is_symlink() else _sha(item))
                for item in _walk(folder)}
    return listing(one) == listing(two)
