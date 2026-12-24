"""`.state` snapshots (rank 3, round 62 P6c; design 31 · 02 § `.state` snapshots): `OverseerState` and `ForemanState`
with their rows, msgspec structs written as keyed msgpack (an older reader reads a newer file as far as it knows).

`StateFile` writes one: to `<name>.<pid>.tmp`, `fsync`ed, renamed in, and only when the state moved: its `seq` rises
by one at each write, so a reader skips an unchanged file by its `seq`. Every number in it carries its method (04):
`Fraction` from `core.logging.progress`, `Rate` and `Eta` from `core.logging.rate`."""

from __future__ import annotations

import os
import time
from pathlib import Path

import msgspec

from core.logging.progress import Fraction
from core.logging.rate import Eta, Rate

FORMAT = 1


class Count(msgspec.Struct, kw_only=True):
    done: int = 0
    failed: int = 0
    running: int = 0
    queued: int = 0
    spared: int = 0
    held: int = 0
    total: int = 0


class Events(msgspec.Struct, kw_only=True):
    done: int = 0
    total: int = 0


class Totals(msgspec.Struct, kw_only=True):
    points: Count = msgspec.field(default_factory=Count)
    shards: Count = msgspec.field(default_factory=Count)
    tasks: Count = msgspec.field(default_factory=Count)
    events: Events = msgspec.field(default_factory=Events)


class StageRow(msgspec.Struct, kw_only=True):
    stage: str
    weight: float
    progress: Fraction
    state: str                                      # waiting | running | done | failed | skipped
    count: Count


class Shards(msgspec.Struct, kw_only=True):
    done: int = 0
    quorum: int = 1
    total: int = 1
    running: int = 0
    spared: int = 0
    waiting: int = 0                                # its spares that have not stepped in, not started


class PointRow(msgspec.Struct, kw_only=True):
    point: str
    state: str
    progress: Fraction
    events: Events
    shards: Shards
    rate: Rate | None = None
    eta_s: float | None = None
    cause: str | None = None
    holder: str | None = None
    in_launch: bool = True                          # False: no task of it in this launch (`--points` left it out)
    preparing: bool = False                         # what it waits for is a prepare, and that runs


class ForemanRow(msgspec.Struct, kw_only=True):
    foreman: str
    job: str | None = None
    host: str | None = None
    size: int | None = None
    slots: int = 0
    busy: int = 0
    state: str = "up"
    heard_age_s: float | None = None
    health: str = "ok"                              # ok | slow | unheard | lost; '' for a foreman gone (it said Bye)
    done: int = 0
    failed: int = 0
    rate: Rate | None = None
    progress: Fraction | None = None
    worker_rss_mb: float | None = None
    pending: str | None = None                      # a job not started yet: Slurm's reason ('' unknown); else None
    waited_s: float | None = None                   # since its submission


class LogRow(msgspec.Struct, kw_only=True):
    ts_ms: int
    crit: int
    code: str
    staff: str
    task: str | None = None
    args: dict = {}


class AskRow(msgspec.Struct, kw_only=True):
    verb: str
    at_ms: int
    applied_ms: int | None = None
    result: str = ""


class SlurmRow(msgspec.Struct, kw_only=True):
    pending: int = 0
    running: int = 0
    ended: int = 0
    asked_ms: int | None = None


class OverseerState(msgspec.Struct, kw_only=True):
    format: int = FORMAT
    seq: int = 0
    written_ms: int = 0
    run: str
    aer: str = ""
    attempt: int
    scheduler: str = "direct"
    host: str = ""
    pid: int = 0
    job: str | None = None
    phase: str = "starting"                         # starting | running | draining | ended | handing over | handed over
                                                    # | no successor (its time out, and Slurm took no other)
    successor: str | None = None                    # handed over: the job of the overseer the Run waits for
    verdict: str | None = None
    began_ms: int = 0
    elapsed_s: float = 0.0
    publish_ms: float | None = None
    id_widths: dict = {}
    stages: list[StageRow] = []
    totals: Totals = msgspec.field(default_factory=Totals)
    progress: Fraction = msgspec.field(default_factory=lambda: Fraction(value=0.0, method="nothing yet"))
    rate: Rate = msgspec.field(default_factory=lambda: Rate(value=None, method="nothing yet"))
    eta: Eta = msgspec.field(default_factory=lambda: Eta(seconds=None, method="nothing yet"))
    foremen: list[ForemanRow] = []
    slurm: SlurmRow | None = None
    points: list[PointRow] = []
    alerts: list[LogRow] = []
    asks: list[AskRow] = []


class ToolRow(msgspec.Struct, kw_only=True):
    tag: str
    group: int = 0
    phase: str = ""
    state: str = "queued"                           # queued | running | done | failed
    count: int | None = None
    total: int | None = None
    rate: Rate | None = None
    eta_s: float | None = None
    last_line_age_s: float | None = None
    line: str = ""                                  # the last it printed


class WorkerRow(msgspec.Struct, kw_only=True):
    worker: str
    pid: int | None = None
    rss_mb: float | None = None
    state: str = "idle"                             # idle | prep | compute | wrap | committing | dead
    task: str | None = None
    point: str | None = None
    shard: str | None = None
    fence: int | None = None
    began_ms: int | None = None
    elapsed_s: float | None = None
    progress: Fraction | None = None
    rate: Rate | None = None
    eta: Eta | None = None
    tools: list[ToolRow] = []


class ForemanState(msgspec.Struct, kw_only=True):
    format: int = FORMAT
    seq: int = 0
    written_ms: int = 0
    foreman: str
    job: str | None = None
    host: str = ""
    pid: int = 0
    cores: int = 0
    slots: int = 0
    state: str = "joining"                          # joining | working | draining | ended
    walltime_left_s: float | None = None
    overseer_heard_age_s: float | None = None
    totals: Count = msgspec.field(default_factory=Count)
    rate: Rate = msgspec.field(default_factory=lambda: Rate(value=None, method="nothing yet"))
    progress: Fraction = msgspec.field(default_factory=lambda: Fraction(value=0.0, method="nothing yet"))
    workers: list[WorkerRow] = []


State = OverseerState | ForemanState
_encoder = msgspec.msgpack.Encoder()


def read(path: Path, kind: type[State]) -> State:
    """A `.state` file as its struct."""
    return msgspec.msgpack.decode(Path(path).read_bytes(), type=kind)


class StateFile:
    """One `.state` file's writer: `write(state)` writes it only when it differs from the last written but for its
    `seq` and `written_ms`, with `seq` one more; whether it wrote."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.seq = 0
        self._last: bytes | None = None

    def write(self, state: State) -> bool:
        body = _encoder.encode(msgspec.structs.replace(state, seq=0, written_ms=0))
        if body == self._last:
            return False
        self.seq += 1
        data = _encoder.encode(msgspec.structs.replace(state, seq=self.seq, written_ms=int(time.time() * 1000)))
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_name(f"{self.path.name}.{os.getpid()}.tmp")
        with open(tmp, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, self.path)
        self._last = body
        return True
