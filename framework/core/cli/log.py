"""`heimdall log AER[/POINT[/TOOL]]` (rank 9, round 64 P10a): a Run's own account, a point's attempts and its tools'
lines, or a tool's lines, from its records (today's `log`, over logstreams).

    log AER                each launch's account: its `attempts.jsonl` lines, then its staff's logstreams, info and above
    log AER --run N        the Nth launch before the last alone (1: the one before)
    log AER/POINT          the point's attempts (its tries in work.db), then its tools' lines in the last launch
    log AER/POINT/TOOL     that tool's lines
    log --old AER[/POINT[/TOOL]]  what a rewritten Heimdall 2 Run kept of its account, as text
    --attempt N            a launch's lines, not the last's; --full: every line of a point's logs (the default here,
                           as a logstream keeps no digest)"""

from __future__ import annotations

import argparse
from pathlib import Path

from core.cli.strict import Parser
from core.logging import catalogue
from core.primitives import fileio
from core.primitives.errors import HeimdallError, did_you_mean
from core.tools import old_runs
from core.watcher import find
from core.watcher import logs as logsmod
from core.watcher import record as recorded

INFO = catalogue.CRITICALITY.index("info")


def parser() -> argparse.ArgumentParser:
    out = Parser(prog="heimdall log", description="a record's own account, a point's attempts and "
                                                                   "logs, or a tool's log")
    out.add_argument("target", metavar="AER[/POINT[/TOOL]]",
                     help="a record, <A>/<E>/<R>, then a point and a tool, or a path under records/")
    out.add_argument("--run", type=int, metavar="N", help="the Nth launch before the last (1: the one before)")
    out.add_argument("--full", action="store_true", help="every line (a logstream's are all kept)")
    out.add_argument("--attempt", type=int, metavar="N", help="a launch's lines, not the last's")
    out.add_argument("--old", action="store_true",
                     help="a Heimdall 2 Run's account as its rewrite kept it, as text: its files, a point's logs, or a tool's")
    return out


def main(argv: list[str]) -> int:
    given = parser().parse_args(argv)
    from core.offices import jobs
    if (job := jobs.named(given.target)) is not None:         # a job's name: all it said
        print("\n".join(job.said()))
        return 0
    if given.old:
        if given.full or given.run is not None or given.attempt is not None:
            raise HeimdallError("--old goes alone: it reads files, not launches", hint=f"heimdall log --old {given.target}")
        return run_old(given.target)
    return run(given.target, full=given.full, attempt=given.attempt, back=given.run)


def run(target: str, *, full: bool = False, attempt: int | None = None, back: int | None = None) -> int:
    from core.ui.printers import house
    record, point, tag = house.log_target(target)
    if point is None:
        if full or attempt is not None:
            raise HeimdallError("--full and --attempt are a point's: name one", hint=f"heimdall log {target}/<point>")
        for line in account(record, back):
            print(line)
        return 0
    if back is not None:
        raise HeimdallError("--run is a record's: a point's launches are --attempt N", hint=f"heimdall log {target} --attempt N")
    for line in point_log(record, point, tag, attempt=attempt):
        print(line)
    return 0


def run_old(target: str) -> int:
    """`logs/000-imported/` read as text: its files' names and its Run's own log; a point's logs, each under its name;
    or one tool's log alone."""
    from core.ui.printers import house
    record, point, tag = house.log_target(target)
    kept = record / "logs" / old_runs.IMPORTED
    if not kept.is_dir():
        raise HeimdallError(f"this Run has no logs/{old_runs.IMPORTED}/: it was not rewritten from Heimdall 2", where=str(record))
    if point is None:
        for path in sorted(p for p in kept.rglob("*") if p.is_file()):
            print(f"{path.stat().st_size:>10}  {path.relative_to(kept)}")
        for path in [kept / "run.jsonl", *sorted((kept / "log").glob("*.jsonl"))]:
            if path.is_file():
                print(f"\n── {path.relative_to(kept)}")
                print(path.read_text(encoding="utf-8", errors="replace"), end="")
        return 0
    folders = [record / "points" / point, kept / "work" / point]         # its own folder's, and a pooled point's apart
    logs = {p.stem: p for folder in folders if folder.is_dir() for p in sorted(folder.glob("*.log"))}
    if tag is not None and tag not in logs or not logs:
        raise HeimdallError(f"no log of {tag or 'any tool'} kept for {point}", where=str(kept / "work" / point),
                            hint=f"kept: {', '.join(sorted(logs))}" if logs else f"heimdall log --old {'/'.join(record.parts[-3:])}")
    for name, path in ({tag: logs[tag]} if tag else logs).items():
        if tag is None:
            print(f"── {name}")
        print(path.read_text(encoding="utf-8", errors="replace"), end="")
    return 0


def account(record: Path, back: int | None = None) -> list[str]:
    """Each launch's account (the last alone with `back`: the Nth before it): its attempts.jsonl lines, then its
    staff's lines, info and above, as `catalogue.render` words them."""
    lines = find.attempts(record)
    launches = sorted({line["attempt"] for line in lines if "attempt" in line})
    if not launches:
        raise HeimdallError("this record has no logs/attempts.jsonl: no launch of the new staff wrote it",
                            where=str(record), hint="heimdall log <AER>/<point> shows a point's attempts and logs")
    if back is not None:
        if back < 1 or back >= len(launches):
            raise HeimdallError(f"no launch {back} before the last: {len(launches)} kept", where=str(record / "logs"))
        launches = [launches[-1 - back]]
    out = []
    for n in launches:
        out.append(f"── launch {n} ──")
        for line in lines:
            if line.get("attempt") == n:
                rest = {k: v for k, v in line.items() if k not in ("format", "kind", "attempt", "at")}
                out.append(f"{_local(line.get('at', ''))}  {line.get('kind', '?'):9s} "
                           + " ".join(f"{k}={v}" for k, v in rest.items()))
        said, unread = logsmod.staff_logs(record, n, min_crit=INFO)
        out += [f"{_clock(entry.ts_us)}  {entry.staff:9s} {logsmod.render(entry)}" for entry in said]
        out += [f"(not read: {why})" for why in unread]
    return out


def point_log(record: Path, point: str, tag: str | None = None, attempt: int | None = None) -> list[str]:
    """A point's attempts (today's lines), then its tools' lines in a launch (the last by default); with `tag`, that
    tool's lines alone."""
    from core.tools.record import cause_text
    rows = recorded.attempts(record, point)
    if not rows and not (record / "points" / point).is_dir():
        names = sorted(p.name for p in (record / "points").iterdir() if p.is_dir()) if (record / "points").is_dir() else []
        raise HeimdallError(f"no point {point} in {record.name}", hint=did_you_mean(point, names) or
                            (f"its points: {', '.join(names[:8])}{' …' if len(names) > 8 else ''}" if names else "it has none"))
    launch = attempt or recorded.last_attempt(record)
    if attempt is not None and not logsmod.attempt_folder(record, attempt).is_dir():
        kept = sorted(int(p.name) for p in (record / "logs").glob("[0-9][0-9][0-9]"))
        raise HeimdallError(f"no logs of launch {attempt} kept", where=str(logsmod.attempt_folder(record, attempt)),
                            hint=f"kept: {', '.join(map(str, kept))}" if kept else "no launch kept its logs")
    said = recorded.tool_lines(record, point, tag, attempt=launch)
    if tag is not None:
        if not said:
            raise HeimdallError(f"no lines of {tag} in {point}'s logs of launch {launch}",
                                hint="a tool's lines are kept from --log-intensity 4 (verbose) on; at 3 its warnings and errors, "
                                     "at 2 its errors")
        return said
    out = [f"{point}: {len(rows)} attempt(s) recorded"]
    for row in rows:
        out.append(f"  {row['n']:>3}  {_local(row['finished']):16s}  {row['verdict']:8s} {cause_text(row)}".rstrip())
    if said:
        out += ["", f"── logs/{launch:03d}/points/{point}", *said]
    else:
        out.append(f"no lines kept in logs/{launch:03d}/points/{point}" if launch else "no logs kept")
    return out


def _local(stamp: str) -> str:
    import time
    try:
        return time.strftime("%Y-%m-%d %H:%M", time.localtime(fileio.epoch(stamp)))
    except (TypeError, ValueError):
        return str(stamp)


def _clock(ts_us: int) -> str:
    import time
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(ts_us / 1e6))
