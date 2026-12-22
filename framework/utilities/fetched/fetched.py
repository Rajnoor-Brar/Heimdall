"""A Run fetched from a site into `sites/<site>/` (rank 6, round 64 P10b): read in place (`<site>:A/E/R` in a reader's
arguments) or unified into this work dir. Today's `runner/site.py` `read_in_place` and `unify`, copied (split); fetching
itself (`retrieve`, `site init|send|do`) moves with the offices in round 65, its `rsync` unchanged by the new records.

Changed from today's `unify`: the new records hold a Run's account in `live/work.db` and `logs/attempts.jsonl`. A
Run whose last launch has no `end` line is refused (fetched while it ran, it would list as live here forever); the
copy's `work.db` names its new <A>/<E>/<R> (`meta.aer`)."""

from __future__ import annotations

import json
import os
import re
import shutil
import tomllib
from datetime import datetime, timezone
from pathlib import Path

from core.primitives import home, paths
from core.primitives.errors import HeimdallError
from core.primitives.paths import records_root, reports_root, results_root, work_root

#: What `retrieve` writes beside a fetch: the site, its twin, when and which revision (today's `site.SYNC_FILE`).
SYNC_FILE = "sync.toml"


def read_in_place(args) -> None:
    """`<site>:A/E/R` in a command's arguments: the fetched snapshot sites/<site>/ read in place of records/,
    results/ and reports/ for this command (one site a command)."""
    root = paths.find_work()
    if root is None:
        return
    chosen = None
    for key, value in vars(args).items():
        values = value if isinstance(value, list) else [value]
        for i, item in enumerate(values):
            head, colon, rest = item.partition(":") if isinstance(item, str) else ("", "", "")
            if colon and rest and head.isidentifier() and (root / "sites" / head).is_dir():
                if chosen not in (None, head):
                    raise HeimdallError(f"{chosen}: and {head}: in one command", hint="one site's snapshot a command")
                chosen = head
                values[i] = rest
        if isinstance(value, str) and values[0] != value:
            setattr(args, key, values[0])
    if chosen:
        snapshot = root / "sites" / chosen
        for var, kind in ((paths.RECORDS_VAR, "records"), (paths.RESULTS_VAR, "results"), (paths.REPORTS_VAR, "reports")):
            os.environ[var] = str(snapshot / kind)
        paths.reset()


def _ended(record: Path) -> bool:
    """Whether the Run's last launch has its `end` line (a Run of today's records, with no attempts.jsonl, has ended)."""
    try:
        text = (record / "logs" / "attempts.jsonl").read_text(encoding="utf-8")
    except OSError:
        return True
    lines = []
    for line in text.splitlines():
        try:
            lines.append(json.loads(line))
        except ValueError:
            continue
    begun = [line.get("attempt") for line in lines if line.get("kind") == "begin"]
    if not begun:
        return True
    last = max(begun)
    return any(line.get("kind") == "end" and line.get("attempt") == last for line in lines)


def _kept_home(run: Path):
    """What a fetch from before `home.stays_home` may hold is not copied on; the logs it has are."""
    def ignore(folder: str, names: list[str]) -> list[str]:
        at = Path(folder).relative_to(run)
        return [n for n in names if home.stays_home((at / n).as_posix(), logs=True)]
    return ignore


def unify(name: str, run: str, as_: str | None = None, out=print) -> Path:
    """`heimdall unify <site> A/E/R [--as A/E/R]`: a fetched Run copied into this work dir's records/, results/ and
    reports/ under the next free number (or the one named), links copied as files; `unified.toml` beside its record
    says where from; its documents and marks naming the site's Run renamed. Refused: a newer record format, a target
    that holds a Run, a Run still going when it was fetched."""
    import tomli_w

    from core.execution import workdb
    from core.primitives.fileio import write_atomic
    from core.tools.record import FORMAT
    source = work_root() / "sites" / name
    parts = run.strip("/").split("/")
    if len(parts) != 3 or not (source / "records" / run).is_dir():
        raise HeimdallError(f"{name}:{run} is no fetched Run", where=str(source / "records"),
                            hint=f"heimdall retrieve {name} {run} first; a Run is A/E/R")
    manifest = source / "records" / run / "points.json"
    made = json.loads(manifest.read_text(encoding="utf-8")).get("format", 0) if manifest.is_file() else 0
    if made > FORMAT:
        raise HeimdallError(f"{name}:{run} was recorded in format {made}, this Heimdall reads {FORMAT}", hint="update this Heimdall first")
    if not _ended(source / "records" / run):
        raise HeimdallError(f"{name}:{run} was going when it was fetched: its last launch has no end",
                            where=str(source / "records" / run / "logs" / "attempts.jsonl"),
                            hint=f"heimdall retrieve {name} {run} again once it has ended")
    if as_:
        new = as_.strip("/")
        if len(new.split("/")) != 3:
            raise HeimdallError(f"--as {as_}: a Run is A/E/R")
    else:
        taken = [int(m.group(1)) for kind in ("records", "results") for f in (work_root() / kind / "/".join(parts[:2])).glob("*")
                 if (m := re.match(r"(\d+)_", f.name))]
        number = max(taken, default=0) + 1
        new = "/".join([*parts[:2], re.sub(r"^\d+", f"{number:02d}", parts[2])])
    for kind, root in (("records", records_root()), ("results", results_root()), ("reports", reports_root())):
        if (root / new).exists() and any((root / new).iterdir()):
            raise HeimdallError(f"{new} already holds a Run", where=str(root / new), hint="--as names a free one")
    for kind, root in (("records", records_root()), ("results", results_root()), ("reports", reports_root())):
        if (source / kind / run).is_dir():
            shutil.copytree(source / kind / run, root / new, symlinks=False, dirs_exist_ok=True,
                            ignore=_kept_home(source / kind / run) if kind == "records" else None)
            if new != run:
                for path in (root / new).rglob("*"):
                    if path.suffix in (".toml", ".json", ".yaml") and path.is_file():
                        text = path.read_text(encoding="utf-8", errors="replace")
                        if run in text:
                            path.write_text(text.replace(run, new), encoding="utf-8")
    db = records_root() / new / "live" / "work.db"
    if db.is_file():
        conn = workdb.open_db(db)
        try:
            workdb.set_meta(conn, aer=new)
        finally:
            conn.close()
    try:
        fetched = tomllib.loads((source / SYNC_FILE).read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError):
        fetched = {}
    write_atomic(records_root() / new / "unified.toml", tomli_w.dumps({
        "unified_from": f"{name}:{run}", "heimdall": fetched.get("heimdall", ""),
        "time": datetime.now(timezone.utc).isoformat(timespec="seconds")}))
    out(f"unified {name}:{run} as {new}: its points keep the site's identities, so this machine's plan never skips them, "
        "and the library is not merged")
    return records_root() / new
