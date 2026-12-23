"""Synthetic `work.db`s for the overseer's tests (round 62 P6a): tasks and points made by hand, added by
`workdb.add_graph` as the initiator adds a planned Run's."""

from __future__ import annotations

from pathlib import Path

from core.execution import workdb
from core.primitives.spec import TaskSpec, encode
from core.tools.graph import Graph, PointRow, Task

RUN = "00000000-0000-4000-8000-0000000000a1"


def task(name: str, *, stage: str = "points", point: str | None = None, shard: str | None = None, cost: float = 1.0,
         priority: int = 0, cores: int = 1, needs: list[str] | None = None, max_tries: int = 2,
         max_requeues: int = 3, place: str = "foremen", argv: list[str] | None = None, spare: bool = False) -> Task:
    kind = "internal" if stage in ("stats", "plot", "report", "pack", "sync") else "chain"
    point = point if point is not None else (name.split("/")[0] if stage in ("points", "combine") else None)
    return Task(name=name, stage=stage, kind=kind, place=place, point=point, shard=shard, cores=cores, events=10,
                cost=cost, priority=priority, max_tries=max_tries, max_requeues=max_requeues,
                spec=TaskSpec(kind=kind, name=name, stage=stage, point=point, shard=shard, cores=cores,
                              argv=list(argv or [])),
                needs=list(needs or []), rules={n: "ended" for n in needs or []} if stage == "sync" else {}, **({"spare": True} if spare else {}))


def sh(name: str, script: str, **kw) -> Task:
    """An internal task (stage `pack`, its own point-less row) running `script` by `/bin/sh -c`; the worker appends
    `--attempt N --fence F`, which the script sees as `$*`."""
    return task(name, stage="pack", argv=["/bin/sh", "-c", script], **kw)


def point(name: str, *, shards: int = 1, quorum: int = 1) -> PointRow:
    return PointRow(point=name, identity="ab" * 32, events=10 * shards, quorum=quorum, shards=shards, library=None,
                    state="open")


def sharded(name: str, shards: int, quorum: int, *, cost: float = 1.0) -> tuple[list[Task], PointRow]:
    """A point of `shards` shards, `quorum` of them needed and the rest its spares, and its merge."""
    tasks = [task(f"{name}/shards/s{i}", point=name, shard=f"s{i}", cost=cost, spare=i > quorum)
             for i in range(1, shards + 1)]
    tasks.append(task(f"{name}/merge", stage="combine", point=name, priority=1, needs=[t.name for t in tasks]))
    tasks[-1].rules = {n: "quorum" for n in tasks[-1].needs}
    return tasks, point(name, shards=shards, quorum=quorum)


def made(record: Path, tasks: list[Task], points: list[PointRow], *, widths: dict | None = None):
    """`<record>/live/work.db` with one launch and this graph; its connection (the caller closes it)."""
    live = Path(record) / "live"
    live.mkdir(parents=True, exist_ok=True)
    conn = workdb.open_db(live / "work.db", create=True)
    workdb.set_meta(conn, run=RUN, format="1", id_widths=widths or {"foreman": 2, "worker": 3})
    launch = workdb.add_launch(conn, scheduler="direct", argv=[], intensity=2, packaging="normal", began=0)
    workdb.add_graph(conn, Graph(tasks=tasks, points=points), launch, encode)
    return conn


def number(conn, name: str) -> int:
    return conn.execute("SELECT task FROM tasks WHERE name = ?", (name,)).fetchone()[0]


def row(conn, name: str) -> dict:
    keys = ("state", "fence", "tries", "requeues", "holder", "not_before")
    found = conn.execute(f"SELECT {', '.join(keys)} FROM tasks WHERE name = ?", (name,)).fetchone()
    return dict(zip(keys, found))
