"""The staff's messages (rank 5, design 31 · 01 § The wire): msgspec Structs, msgpack on ZeroMQ, a tagged union.

Each frame is one `Envelope`: the Run's uuid, its sender's address, the sender's `seq` (from 1), its epoch ms (shown,
never compared across hosts), and its body. Requests go up a DEALER to a ROUTER and are answered there; `Cancel`,
`Drain`, `Pause`, `Resume` and `Quit` come down unasked on the same socket; beats go up a PUSH to a PULL.

Started in round 62 P5b with what a worker says and hears; P6a added `Requeue` and `Envelope.to` (a foreman routes a
reply or a `Cancel` by it), P6b `ForemanBeat`. A foreman relays its workers' requests up unchanged (their envelope
names the worker) and each reply down by its `to`. Every socket has `LINGER` 1000 ms; beats go on a PUSH with
`SNDHWM` 100 (`socket`)."""

from __future__ import annotations

import itertools
import time

import msgspec
import zmq

from core.primitives.spec import Outcome, TaskSpec

FORMAT = 1


class Message(msgspec.Struct, frozen=True, kw_only=True, tag=True):
    pass


# ── up: requests ───────────────────────────────────────────────────────────────────────────────────────────

class Hello(Message):
    who: str                                        # f<NN> or w_<NN>_<MMM>
    job: str = ""
    host: str = ""
    pid: int = 0
    cores: int = 0
    slots: int = 0
    running: list[tuple[str, int]] = []             # (task, fence)


class Want(Message):
    """A worker is free (P0d, V663: a foreman's workers are fixed, each one task at a time): it carries no cores."""


class Started(Message):
    task: str
    fence: int


class Busy(Message):
    task: str
    fence: int
    key: str                                        # what holds it: a library entry's key


class Commit(Message):
    task: str
    fence: int
    outcome: Outcome


class Committed(Message):
    task: str
    fence: int


class Failed(Message):
    task: str
    fence: int
    outcome: Outcome


class Cancelled(Message):
    task: str
    fence: int


class Bye(Message):
    reason: str


class Leaving(Message):
    """A foreman's word that it leaves, before it hands anything back: the overseer gives it nothing from here on."""
    why: str = ""


class Requeue(Message):
    """A foreman's word that a task's try ended by the staff (its worker died: cause `worker`), costing no try (R4)."""
    task: str
    fence: int
    cause: str = "worker"


# ── down: replies ──────────────────────────────────────────────────────────────────────────────────────────

class Welcome(Message):
    who: str
    settings: dict = {}
    keep: list[str] = []
    abandon: list[str] = []


class Assign(Message):
    task: str
    fence: int
    spec: TaskSpec
    attempt: int = 1


class NoWork(Message):
    retry_after_s: float


class Ack(Message):
    pass


class CommitOk(Message):
    task: str
    fence: int


class CommitDenied(Message):
    task: str
    fence: int
    why: str


# ── down: unasked ──────────────────────────────────────────────────────────────────────────────────────────

class Cancel(Message):
    task: str
    fence: int
    why: str = ""


class Drain(Message):
    why: str = ""


class Pause(Message):
    pass


class Resume(Message):
    pass


class Quit(Message):
    pass


# ── up: beats ──────────────────────────────────────────────────────────────────────────────────────────────

class ToolBeat(msgspec.Struct, frozen=True, kw_only=True):
    """A tool's row (04 § ToolRow): what it does, its count of its total, its last line and when."""
    tag: str
    phase: str = ""
    count: int | None = None
    total: int | None = None
    line: str = ""
    line_ms: int = 0


class WorkerBeat(Message):
    """A worker's state (02 § `.state`): its task and phase, its tools. P8 adds its fractions and rate."""
    who: str
    task: str = ""
    fence: int = 0
    phase: str = "idle"                             # idle | prep | compute | wrap | commit
    group: int = 0
    groups: int = 0
    tools: list[ToolBeat] = []


class ForemanBeat(Message):
    """A foreman's state (02 § `.state`, 04 § Beats): its slots, how many are busy, each worker's latest beat (the
    overseer renews the lease of each task named)."""
    who: str
    state: str = "working"                          # joining | working | draining | ended
    slots: int = 0
    busy: int = 0
    workers: list[WorkerBeat] = []


Body = (Hello | Want | Started | Busy | Commit | Committed | Failed | Cancelled | Bye | Leaving | Requeue | Welcome | Assign
        | NoWork | Ack | CommitOk | CommitDenied | Cancel | Drain | Pause | Resume | Quit | WorkerBeat | ForemanBeat)

UNASKED = (Cancel, Drain, Pause, Resume, Quit)


class Envelope(msgspec.Struct, frozen=True, kw_only=True):
    run: str
    sender: str
    seq: int
    sent_ms: int
    body: Body
    to: str = ""                                    # a reply's or a down message's addressee: a foreman routes by it
    format: int = FORMAT


LINGER_MS, BEATS_HWM = 1000, 100


def socket(context, kind: int, *, identity: str | None = None):
    """A staff socket with 01's options: `LINGER` 1000 ms; a PUSH's `SNDHWM` 100 (a beat dropped when full)."""
    sock = context.socket(kind)
    sock.setsockopt(zmq.LINGER, LINGER_MS)
    if kind == zmq.PUSH:
        sock.setsockopt(zmq.SNDHWM, BEATS_HWM)
    if identity is not None:
        sock.setsockopt(zmq.IDENTITY, identity.encode())
    return sock


_decoder = msgspec.msgpack.Decoder(Envelope)
_encoder = msgspec.msgpack.Encoder()


class Sender:
    """Envelopes from one sender: its Run, its address, its `seq` counting from 1."""

    def __init__(self, run: str, sender: str):
        self.run, self.sender, self._seq = run, sender, itertools.count(1)

    def wrap(self, body: Message, to: str = "") -> bytes:
        return _encoder.encode(Envelope(run=self.run, sender=self.sender, seq=next(self._seq),
                                        sent_ms=int(time.time() * 1000), body=body, to=to))


def decode(data: bytes) -> Envelope:
    return _decoder.decode(data)
