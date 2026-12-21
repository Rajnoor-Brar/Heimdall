"""A fake foreman for the staff's tests (round 62): a fixture point launched by the initiator, a ROUTER and a PULL on
`ipc://`, a worker run inline beside them. It imports no conftest, so a measuring subprocess can use it with the
roots its test set."""

from __future__ import annotations

import asyncio
from pathlib import Path

import zmq
import zmq.asyncio

from core.execution import initiator, wire, workdb
from core.execution import worker as workermod
from core.primitives import paths
from core.primitives.spec import TaskSpec, decode_spec
from core.tools.request import RunRequest

CONFIG, KEY = "Demo/jets", "single"
SETS = ("errand.events=2000",)
FAST = {"beat_min": 0.05, "beat_max": 0.2, "kill_grace": 2.0}


# ── the launch, and today's run of the same point ──────────────────────────────────────────────────────────

def launch() -> initiator.Run:
    paths.forget_work()
    return initiator.initiate(RunRequest(config=CONFIG, configuration=KEY, overrides=SETS), KEY,
                              argv=["run", CONFIG, KEY], sleep=lambda seconds: None)


def spec_of(run: initiator.Run, stage: str = "points") -> tuple[str, TaskSpec]:
    conn = workdb.read_only(run.record / "live" / "work.db")
    name, blob = conn.execute("SELECT name, spec FROM tasks WHERE stage = ? ORDER BY task", (stage,)).fetchone()
    return name, decode_spec(blob)



class Foreman:
    """A ROUTER for the worker's desk, a PULL for its beats, on `ipc://` in `folder`."""

    def __init__(self, folder: Path, run: str):
        self.context = zmq.asyncio.Context()
        self.desk_at, self.beats_at = f"ipc://{folder}/desk", f"ipc://{folder}/beats"
        assert len(self.desk_at) < 100, self.desk_at                # ipc paths are short (sun_path)
        self.desk = self.context.socket(zmq.ROUTER)
        self.desk.bind(self.desk_at)
        self.beats = self.context.socket(zmq.PULL)
        self.beats.bind(self.beats_at)
        self.sender = wire.Sender(run, "f01")
        self.heard: list = []
        self.beat_log: list[wire.WorkerBeat] = []

    async def send(self, who: bytes, body) -> None:
        await self.desk.send_multipart([who, self.sender.wrap(body)])

    async def watch_beats(self, until=None) -> None:
        """Beats collected; `until(beat)`: a coroutine run once at the first beat it accepts."""
        while True:
            beat = wire.decode(await self.beats.recv()).body
            self.beat_log.append(beat)
            if until is not None and await until(beat):
                until = None

    async def drive(self, assign: wire.Assign, *, deny: bool = False, at_commit=None) -> list:
        """One task given, the rest answered as an overseer would; at the next `Want`, `Quit`. Its requests.
        `at_commit(body)`: called at the `Commit`, while the worker waits for its answer."""
        given = False
        while True:
            who, data = await self.desk.recv_multipart()
            body = wire.decode(data).body
            self.heard.append(body)
            if isinstance(body, wire.Want):
                if given:
                    await self.send(who, wire.NoWork(retry_after_s=60))
                    await self.send(who, wire.Quit())
                else:
                    await self.send(who, assign)
                    given = True
            elif isinstance(body, wire.Commit):
                if at_commit is not None:
                    at_commit(body)
                await self.send(who, wire.CommitDenied(task=body.task, fence=body.fence, why="stale") if deny
                                else wire.CommitOk(task=body.task, fence=body.fence))
            elif isinstance(body, wire.Bye):
                return self.heard
            else:
                await self.send(who, wire.Ack())

    def close(self) -> None:
        self.desk.close(0)
        self.beats.close(0)
        self.context.term()


def inline(scratch: Path, run: initiator.Run, assign: wire.Assign, *, deny: bool = False, until=None) -> list:
    """The worker as a coroutine beside the fake foreman (`[runs] workers = "inline"`)."""
    async def go():
        foreman = Foreman(scratch, run.uuid)
        worker = workermod.Worker("w_01_001", desk=foreman.desk_at, beats=foreman.beats_at, run=run.uuid,
                                  record=run.record, context=foreman.context, settings=FAST, cores=2)
        beats = asyncio.ensure_future(foreman.watch_beats(lambda beat: until(foreman, beat) if until else _nothing()))
        try:
            heard, code = await asyncio.wait_for(asyncio.gather(foreman.drive(assign, deny=deny), worker.serve()),
                                                 timeout=600)
        finally:
            beats.cancel()
            foreman.close()
        assert code == 0
        return heard
    return asyncio.run(go())


async def _nothing():
    return False


def kinds(heard: list) -> list[str]:
    return [type(b).__name__ for b in heard]


# ── the point, as a process, against today's ───────────────────────────────────────────────────────────────
