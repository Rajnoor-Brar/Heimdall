"""The Runs a machine knows (rank 6, round 63 P9c; A17): until the registry (round 65) the registered work dirs
(`workdirs.toml`, read only) are scanned for `records/**/logs/attempts.jsonl`, with the work dir this is run in and
`$HEIMDALL_RECORDS` when set. Each Run: its AER, its last attempt, its verdict or that it is live, when."""

from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass
from pathlib import Path

from core.primitives import paths
from core.primitives.errors import HeimdallError
from core.tools import old_runs
from core.watcher import find

REGISTRY_VAR = "HEIMDALL_WORKDIRS"


@dataclass(frozen=True)
class RunEntry:
    aer: str
    record: Path
    records: Path                                     # the records/ it is under
    attempt: int
    state: str                                        # its end's verdict, or 'live', 'waiting' (for its next overseer:
                                                      # `find.awaited`), 'pending' or 'starting' (submitted, no
                                                      # state written: `find.not_begun`), 'queued' or 'stopped' (a chain's Run before its
                                                      # turn: `find.queued`), or 'lost?' (begun, no staff)
    at: str                                           # its last line's time
    cause: str = ""                                   # why it stopped, when its end or its chain says

    @property
    def live(self) -> bool:
        return self.state in ("live", "waiting", "pending", "starting")


def registry() -> Path:
    given = os.environ.get(REGISTRY_VAR)
    return Path(given).expanduser() if given else paths.himinbjorg() / "workdirs.toml"


def records_folders() -> list[Path]:
    """Each records/ to scan, once: `$HEIMDALL_RECORDS`, this work dir's, each registered work dir's."""
    out: list[Path] = []
    if os.environ.get(paths.RECORDS_VAR):
        out.append(Path(os.environ[paths.RECORDS_VAR]).resolve())
    here = paths.find_work()
    if here is not None:
        out.append((here / "records").resolve())
    try:
        listed = tomllib.loads(registry().read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError):
        listed = {}
    for entry in listed.values():
        if isinstance(entry, dict) and isinstance(entry.get("path"), str):
            out.append((Path(entry["path"]).expanduser() / "records").resolve())
    return [p for p in dict.fromkeys(out) if p.is_dir()]


def entry(record: Path, records: Path) -> RunEntry | None:
    lines = find.attempts(record)
    begun = [l for l in lines if l.get("kind") == "begin"]
    if not begun:
        return None
    attempt = max(l["attempt"] for l in begun)
    end = find.end_line(record, attempt)
    live = (record / "live" / "endpoint").exists() or (record / "live" / "overseer.state").exists()
    state, cause = (end.get("verdict", "ended"), str(end.get("cause", ""))) if end else ("live" if live else "lost?", "")
    if state == "live" and (job := find.awaited(record)):
        gone = find.awaited_ended(job, wait=True)
        state, cause = ("lost?", f"its next overseer, job {job}, ended {gone}") if gone else (
            "waiting", f"for its overseer: job {job}")
    if end is None and not cause and (word := find.not_begun(record, wait=True)):
        state, cause = word
    if state == "lost?" and not cause and (waiting := find.queued(record)) is not None:
        state, cause = ("queued", "") if waiting else ("stopped", find.CHAIN_GONE)
    return RunEntry(aer=record.relative_to(records).as_posix(), record=record, records=records, attempt=attempt,
                    state=state, at=str(lines[-1].get("at", "")), cause=cause)


def scan() -> list[RunEntry]:
    """Every Run found, the newest first."""
    out = []
    for records in records_folders():
        for path in records.rglob("logs/attempts.jsonl"):
            found = entry(path.parent.parent, records)
            if found is not None:
                out.append(found)
    return sorted(out, key=lambda e: e.at, reverse=True)


def resolve(aer: str | None) -> RunEntry:
    """A Run by its AER (or a unique tail of it); None: the newest live one."""
    found = scan()
    if aer is None:
        live = [e for e in found if e.live]
        if not live:
            raise HeimdallError("no live Run to watch", hint="heimdall runs -w <AER>, or heimdall runs to list them")
        return live[0]
    exact = [e for e in found if e.aer == aer.strip("/")]
    if exact:
        return exact[0]
    tails = [e for e in found if e.aer.endswith("/" + aer.strip("/"))]
    if len(tails) == 1:
        return tails[0]
    if tails:
        raise HeimdallError(f"{aer} names {len(tails)} Runs: " + ", ".join(e.aer for e in tails[:5]),
                            hint="name it whole")
    for records in records_folders():
        for record in old_runs.found(records):
            if f"/{record.relative_to(records).as_posix()}".endswith("/" + aer.strip("/")):
                old_runs.refuse(record)
    raise HeimdallError(f"no Run {aer}", hint="heimdall runs lists them")
