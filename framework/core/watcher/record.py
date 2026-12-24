"""A Run's records as the readers read them (rank 6, round 64 P10a; design 31 · 02 § The tree): its published
`live/work.db` (its points, tasks and tries), its points' records and its logstreams. Today's readers read a point's
`attempts.jsonl`; the new staff keep a point's tries in `work.db`, so `attempts` gives them in today's shape."""

from __future__ import annotations

from pathlib import Path

from core.execution import workdb
from core.logging import read
from core.primitives import fileio
from core.primitives.spec import decode_outcome
from core.watcher import logs as logsmod


def db(record: Path):
    """The Run's published work.db, read only; None for a record with none."""
    path = Path(record) / "live" / "work.db"
    return workdb.read_only(path) if path.is_file() else None


def _verdict(verdict: str | None) -> str:
    """A try's verdict as an attempt's: `done` is today's `ok`."""
    return "ok" if verdict == "done" else (verdict or "?")


def attempts(record: Path, point: str) -> list[dict]:
    """A point's tries as today's attempts, oldest first: its own task's, a sharded point's merge's (its shards' tries
    are not its attempts, as today's: `tries_of` counts them), and a prepare of its that failed. Each as today's attempt line: `n`, `finished`
    (ISO), `verdict` (ok, failed, stopped, …), `cause`, `blamed`, `tools` (each tool's exit and seconds), `message` when it
    has one; and what the
    new records hold more: its `task`, `launch` and `fence`."""
    conn = db(record)
    if conn is None:
        return []
    try:
        rows = conn.execute(
            """SELECT tasks.name, tries.launch, tries.fence, tries.ended, tries.verdict, tries.cause, tries.blamed,
                      tries.outcome
               FROM tries JOIN tasks ON tasks.task = tries.task
               WHERE tasks.point = ? AND tasks.shard IS NULL AND (tasks.stage IN ('points','combine')
                 OR tasks.stage = 'prepare' AND tries.verdict = 'failed') ORDER BY tries.began""", (point,)).fetchall()
    finally:
        conn.close()
    out = []
    for n, (task, launch, fence, ended_ms, verdict, cause, blamed, outcome) in enumerate(rows, 1):
        tools, message = {}, ""
        if outcome:
            decoded = decode_outcome(outcome)
            message = decoded.message
            for tag, tool in decoded.tools.items():
                tools[tag] = {"exit": tool.exit if tool.signal is None else -tool.signal, "seconds": tool.seconds}
        out.append({"n": n, "finished": fileio.iso(ended_ms / 1000) if ended_ms else "", "verdict": _verdict(verdict),
                    "cause": cause or "", "blamed": blamed or "", "tools": tools, **({"message": message} if message else {}),
                    "task": task, "launch": launch,
                    "fence": fence})
    return out


def tries_of(record: Path) -> dict[str, tuple[int, int]]:
    """Each point's tries and requeues, summed over its tasks: what the new records hold more than today's."""
    conn = db(record)
    if conn is None:
        return {}
    try:
        return {point: (tries or 0, requeues or 0) for point, tries, requeues in conn.execute(
            """SELECT point, (SELECT count(*) FROM tries JOIN tasks AS t ON t.task = tries.task WHERE t.point = tasks.point),
                      sum(requeues) FROM tasks WHERE point IS NOT NULL GROUP BY point""").fetchall()}
    finally:
        conn.close()


def last_attempt(record: Path) -> int | None:
    """The newest launch with a logs folder."""
    found = sorted(int(p.name) for p in (Path(record) / "logs").glob("[0-9][0-9][0-9]") if p.is_dir())
    return found[-1] if found else None


def tool_lines(record: Path, point: str, tag: str | None = None, attempt: int | None = None) -> list[str]:
    """A point's tools' lines in an attempt (the last by default), as `runs -l` prints them; `tag`: that tool's alone,
    its prepare's with them."""
    attempt = attempt or last_attempt(record)
    if attempt is None:
        return []
    found, _ = read.merge(read.point_logs(logsmod.attempt_folder(record, attempt), point))
    if tag is not None:
        found = [r for r in found if (r.get("args") or {}).get("tool") in (tag, f"{tag}:prepare")]
    return [logsmod.render(line) for line in logsmod.lines(found)]
