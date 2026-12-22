"""The watcher's logs (rank 6, round 63 P9a; design 31 · 06 § The watcher, 03 § Readers): the attempt's staff
`.avro` at a chosen criticality and above (default Warning), and a task's tools' logs (`.avro`, a packed `.parquet`,
`.log`, `.log.zst`), all through `core.logging.read` and worded by `schemas/logs.toml`."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from core.logging import catalogue, read

WARNING = catalogue.CRITICALITY.index("warning")


@dataclass(frozen=True)
class Line:
    ts_us: int
    crit: int
    code: str
    staff: str
    task: str | None
    text: str


def lines(records: list[dict]) -> list[Line]:
    return [Line(ts_us=r["ts_us"], crit=r["crit"], code=r["code"], staff=r.get("staff") or "", task=r.get("task"),
                 text=r["args"].get("line", "") if r["code"] == "tool.line" else catalogue.render(r))
            for r in records]


def attempt_folder(record: Path, attempt: int) -> Path:
    return Path(record) / "logs" / f"{attempt:03d}"


def staff_logs(record: Path, attempt: int, *, min_crit: int = WARNING, since: int | None = None
               ) -> tuple[list[Line], list[str]]:
    """The attempt's staff logs (`logs/<attempt>/staff/**/*.avro`) at `min_crit` and above, oldest first, and what
    could not be read."""
    paths = sorted((attempt_folder(record, attempt) / "staff").rglob("*.avro"))
    found, said = read.merge(paths, min_crit=min_crit, since=since)
    return lines(found), said


def task_logs(record: Path, attempt: int, point: str, *, min_crit: int = 0) -> tuple[list[Line], list[str]]:
    """A task's tools' logs: its point's (or its stage's, for a run-level task) in the attempt."""
    found, said = read.merge(read.point_logs(attempt_folder(record, attempt), point), min_crit=min_crit)
    return lines(found), said


def point_of(task: str) -> str:
    """The folder of a task's logs in `logs/<attempt>/points/`: its point's (`p0001/s01` → `p0001`), or a run-level
    task's own (`stats`)."""
    return task.split("/", 1)[0]


def render(line: Line) -> str:
    """A task log's line, as the app's log screen and `runs -l` print it: its criticality, then its words."""
    return f"{catalogue.CRITICALITY[line.crit]:<8} {line.text}"
