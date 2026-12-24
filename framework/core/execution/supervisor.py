"""The toolchain supervisor (rank 5, design 31 01 § The worker, step 3; round 62 P5a): one group of tools, the ones
that start together, run to its end.

Each tool runs in its own process group (`process_group=0`), held by a `pidfd`, its stdout and stderr on one pipe fed
to its `core.logging.capture.Capture`, and, for a `standard` tool, the status pipe an inheritable fd named by
`HEIMDALL_STATUS_FD`, as today's `execute.run_group` does. Its threads are pinned in its environment (`THREADS` set to
the task's cores, unless its own env sets one). Every tool carries a token in its environment, so what it leaves
behind, a grandchild that left its group included, is found and killed with the task (`sweep`); the worker is a
subreaper (`become_subreaper`, from its start), so such a grandchild comes back to it and is reaped. Each tool is
started with `PR_SET_PDEATHSIG = SIGKILL` (`die_with_parent`, round 64 P0a): the kernel kills it when the thread that
started it, the worker's loop thread, ends, so a worker killed by SIGKILL (an OOM kill, a `kill -9`) leaves no tool.

A group ends as today's loop ends it: the first real failure blamed (a SIGPIPE death is a consequence, never the
cause, unless nothing else failed), a tool silent past its `stall_after` (`first_line` until it first says anything)
or running past its `timeout` failed with cause `stalled` or `timeout`, a tool the kernel's OOM killer took failed with
cause `oom` (its cgroup's `oom_kill` count rose while it ran, else a SIGKILL that was not ours); then, `GRACE` after the
failure, the rest are given SIGTERM, and SIGKILL `kill_grace` after that. It is asyncio and never polls: it waits on the pidfds and the pipes, with
the next deadline (a stall, a timeout, a grace) as its only timer."""

from __future__ import annotations

import asyncio
import ctypes
import os
import signal
import subprocess
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path

from core.primitives import pidfd

#: The variables that pin a tool's threads to its task's cores.
THREADS = ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS",
           "VECLIB_MAXIMUM_THREADS")
TOKEN = "HEIMDALL_TASK_TOKEN"
STATUS_FD = "HEIMDALL_STATUS_FD"
GRACE = 2.0                       # after the first failure, before the rest of the group is asked to stop (today's)
DRAIN = 0.5                       # after a tool's exit, how long its pipes may still give its last lines
PR_SET_PDEATHSIG = 1
PR_SET_CHILD_SUBREAPER = 36
READ = 1 << 16


def become_subreaper() -> None:
    """`prctl(PR_SET_CHILD_SUBREAPER, 1)`: an orphan of any of this process's descendants comes back to it."""
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.prctl(PR_SET_CHILD_SUBREAPER, 1, 0, 0, 0) != 0:
        raise OSError(ctypes.get_errno(), "prctl(PR_SET_CHILD_SUBREAPER)")


def die_with_parent():
    """A `preexec_fn`: `prctl(PR_SET_PDEATHSIG, SIGKILL)` in the child before its `exec`, then, if its parent died
    between the fork and the `prctl` (it was reparented already), SIGKILL to itself. `prctl` is resolved here, in the
    parent, so the child only calls it."""
    prctl = ctypes.CDLL(None, use_errno=True).prctl
    parent = os.getpid()

    def preexec() -> None:
        prctl(PR_SET_PDEATHSIG, int(signal.SIGKILL), 0, 0, 0)
        if os.getppid() != parent:
            os.kill(os.getpid(), signal.SIGKILL)
    return preexec


@dataclass
class Tool:
    """One tool of a group, as the worker starts it."""
    tag: str
    argv: list[str]
    cwd: Path
    env: dict[str, str] = field(default_factory=dict)
    status: str = "none"                       # standard | filters | none
    stall_after: float = 300.0
    timeout: float = 0.0                       # 0: none


@dataclass
class ToolEnd:
    """How a tool ended: its exit code (negative: the signal), its seconds, whether the OOM killer took it."""
    tag: str
    exit: int | None = None
    seconds: float = 0.0
    oom: bool = False

    @property
    def signal(self) -> int | None:
        return -self.exit if self.exit is not None and self.exit < 0 else None


@dataclass
class Ended:
    """A group's end: `ok`, else the tool blamed, the cause (failed, stalled, timeout, oom, cancelled) and a message."""
    ok: bool
    blamed: str = ""
    cause: str = ""
    message: str = ""
    tools: dict[str, ToolEnd] = field(default_factory=dict)


def describe(code: int) -> str:
    if code < 0:
        try:
            return f"signal {signal.Signals(-code).name}"
        except ValueError:
            return f"signal {-code}"
    return f"exit code {code}"


def oom_kills() -> int | None:
    """This process's cgroup's `oom_kill` count (cgroup v2's `memory.events`); None where it cannot be read."""
    try:
        line = Path("/proc/self/cgroup").read_text(encoding="utf-8").splitlines()[0]
        events = Path("/sys/fs/cgroup") / line.split("::", 1)[1].lstrip("/") / "memory.events"
        for row in events.read_text(encoding="utf-8").splitlines():
            key, value = row.split()
            if key == "oom_kill":
                return int(value)
    except (OSError, IndexError, ValueError):
        return None
    return None


class _Running:
    def __init__(self, tool: Tool, process: subprocess.Popen, pidfd: int, out: int, status: int | None, capture):
        self.tool, self.process, self.pidfd, self.capture = tool, process, pidfd, capture
        self.pipes = {out: "out", **({status: "status"} if status is not None else {})}
        self.started = self.active = time.monotonic()
        self.spoke = False                         # whether it has said anything, on either pipe
        self.exited: float | None = None
        self.oom_before = oom_kills()
        self.end = ToolEnd(tool.tag)

    def signal(self, sig: int) -> None:
        try:
            os.killpg(self.process.pid, sig)
        except (ProcessLookupError, PermissionError):
            pass


class Group:
    """One group of `tools`, run by `run()`. `captures`: each tool's Capture by tag (a tool without one has its output
    read and dropped); `cores`: the task's, for the threads; `kill_grace`: `[runs] kill_grace`; `first_line`: `[runs]
    first_line`, the silence a tool is allowed before it first speaks, when that is longer than its `stall_after`: it
    loads its libraries then, which takes minutes on a busy shared disk; `env`: what every tool starts from (the worker's
    environment, plus `HEIMDALL_CONTEXT`)."""

    def __init__(self, tools: list[Tool], *, captures: dict | None = None, cores: int = 1, kill_grace: float = 10.0,
                 first_line: float = 0.0, env: dict[str, str] | None = None, token: str | None = None):
        self.tools, self.captures, self.cores, self.kill_grace = tools, captures or {}, cores, kill_grace
        self.first_line = first_line
        self.base = dict(os.environ if env is None else env)
        self.token = token or uuid.uuid4().hex
        self.running: list[_Running] = []
        self._changed: asyncio.Event | None = None
        self._cancelled: str | None = None
        self._signalled = False                    # whether a kill of ours was sent (a SIGKILL then is not the OOM's)

    # ── from outside ─────────────────────────────────────────────────────────────────────────────────────────

    def cancel(self, why: str = "cancelled") -> None:
        """Ends the group: every tool given SIGTERM at once, SIGKILL `kill_grace` after; the group ends `cancelled`."""
        if self._cancelled is None:
            self._cancelled = why
            if self._changed is not None:
                self._changed.set()

    def progress(self) -> dict:
        """Each tool's capture progress, by tag (for a worker's beat)."""
        return {tag: capture.progress for tag, capture in self.captures.items()}

    # ── the run ──────────────────────────────────────────────────────────────────────────────────────────────

    async def run(self) -> Ended:
        loop = asyncio.get_running_loop()
        self._changed = asyncio.Event()
        try:
            for tool in self.tools:
                self.running.append(self._start(tool, loop))
        except OSError as error:
            for entry in self.running:
                entry.signal(signal.SIGKILL)
            await self._finish(loop)
            return Ended(False, self.tools[len(self.running)].tag, "failed",
                         f"cannot start {self.tools[len(self.running)].tag}: {error}", self._ends())
        failure: tuple[str, str, str] | None = None
        failed_at = termed_at = killed_at = None
        exits: list[_Running] = []
        while True:
            self._changed.clear()
            clock = time.monotonic()
            for entry in self.running:
                if entry.exited is not None and entry not in exits:
                    exits.append(entry)
            alive = [e for e in self.running if e.exited is None]
            if failure is None and self._cancelled is not None:
                failure, failed_at = ("", "cancelled", self._cancelled), clock - GRACE      # at once, no grace
            if failure is None:
                failure = self._failed(exits)
                if failure is None:
                    failure = self._overdue(alive, clock)
                if failure is not None:
                    failed_at = clock
            if not alive:
                break
            if failure is not None:
                if termed_at is None and clock - failed_at >= GRACE:
                    self._kill(alive, signal.SIGTERM)
                    termed_at = clock
                elif termed_at is not None and killed_at is None and clock - termed_at >= self.kill_grace:
                    self._kill(alive, signal.SIGKILL)
                    killed_at = clock
            wait = self._next(alive, clock, failure, failed_at, termed_at, killed_at)
            try:
                await asyncio.wait_for(self._changed.wait(), timeout=wait)
            except TimeoutError:
                pass
        await self._finish(loop)
        return self._verdict(exits, failure)

    def _start(self, tool: Tool, loop) -> _Running:
        env = dict(self.base)
        for name in THREADS:
            env[name] = str(self.cores)
        env.update(tool.env)
        env[TOKEN] = self.token
        env.pop(STATUS_FD, None)
        out_read, out_write = os.pipe()
        status_read = status_write = None
        if tool.status == "standard":
            status_read, status_write = os.pipe()
            env[STATUS_FD] = str(status_write)
        try:
            process = subprocess.Popen(tool.argv, cwd=tool.cwd, env=env, stdin=subprocess.DEVNULL, stdout=out_write,
                                       stderr=out_write, process_group=0, preexec_fn=die_with_parent(),
                                       pass_fds=(status_write,) if status_write is not None else ())
        except OSError:
            os.close(out_read)
            if status_read is not None:
                os.close(status_read)
            raise
        finally:
            os.close(out_write)
            if status_write is not None:
                os.close(status_write)
        entry = _Running(tool, process, pidfd.open(process.pid), out_read, status_read, self.captures.get(tool.tag))
        loop.add_reader(entry.pidfd, self._exited, entry, loop)
        for fd in entry.pipes:
            os.set_blocking(fd, False)
            loop.add_reader(fd, self._read, entry, fd, loop)
        return entry

    # ── events ───────────────────────────────────────────────────────────────────────────────────────────────

    def _read(self, entry: _Running, fd: int, loop) -> None:
        try:
            data = os.read(fd, READ)
        except BlockingIOError:
            return
        except OSError:
            data = b""
        if not data:
            self._close(entry, fd, loop)
            return
        entry.active, entry.spoke = time.monotonic(), True
        capture = entry.capture
        if capture is not None:
            if entry.pipes[fd] == "status":
                capture.feed_status(data)
            else:
                capture.feed(data)

    def _close(self, entry: _Running, fd: int, loop) -> None:
        if fd in entry.pipes:
            loop.remove_reader(fd)
            os.close(fd)
            del entry.pipes[fd]
            if self._changed is not None:
                self._changed.set()

    def _exited(self, entry: _Running, loop) -> None:
        loop.remove_reader(entry.pidfd)
        os.close(entry.pidfd)
        code = entry.process.wait()
        entry.exited = time.monotonic()
        entry.end.exit, entry.end.seconds = code, entry.exited - entry.started
        after = oom_kills()
        if entry.oom_before is not None and after is not None:
            entry.end.oom = code == -signal.SIGKILL and after > entry.oom_before
        else:                                      # no cgroup to ask: a SIGKILL that was not ours
            entry.end.oom = code == -signal.SIGKILL and not self._signalled
        self._changed.set()

    # ── decisions ────────────────────────────────────────────────────────────────────────────────────────────

    @staticmethod
    def _failed(exits: list[_Running]) -> tuple[str, str, str] | None:
        """Whether a tool has failed: any exit not 0. Who is blamed is said at the end (`_verdict`)."""
        bad = next((e for e in exits if e.end.exit != 0), None)
        return None if bad is None else (bad.tool.tag, "failed", "")

    def _silence(self, entry: _Running) -> tuple[float, str]:
        """How long a tool may say nothing now (0: for ever), and the key that says so."""
        own = entry.tool.stall_after
        return (self.first_line, "[runs] first_line") if own and not entry.spoke and self.first_line > own \
            else (own, "stall_after")

    def _overdue(self, alive: list[_Running], clock: float) -> tuple[str, str, str] | None:
        for entry in alive:
            tool, (allowed, key) = entry.tool, self._silence(entry)
            if allowed and clock - entry.active > allowed:
                return tool.tag, "stalled", (f"{tool.tag} said nothing for {clock - entry.active:.0f} s "
                                             f"({key} {allowed:g} s)")
            if tool.timeout and clock - entry.started > tool.timeout:
                return tool.tag, "timeout", f"{tool.tag} ran past its timeout of {tool.timeout:g} s"
        return None

    def _next(self, alive, clock, failure, failed_at, termed_at, killed_at) -> float | None:
        """Seconds to the next deadline: a stall, a timeout, a grace; None: only an event wakes the loop."""
        times = []
        if failure is None:
            for entry in alive:
                if allowed := self._silence(entry)[0]:
                    times.append(entry.active + allowed)
                if entry.tool.timeout:
                    times.append(entry.started + entry.tool.timeout)
        elif termed_at is None:
            times.append(failed_at + GRACE)
        elif killed_at is None:
            times.append(termed_at + self.kill_grace)
        return max(min(times) - clock, 0.0) + 0.01 if times else None

    def _kill(self, alive: list[_Running], sig: int) -> None:
        self._signalled = True
        for entry in alive:
            entry.signal(sig)

    def _verdict(self, exits: list[_Running], failure) -> Ended:
        ends = self._ends()
        if failure is None:
            return Ended(True, tools=ends)
        tag, cause, message = failure
        if cause == "cancelled":
            return Ended(False, "", "cancelled", message, ends)
        if cause in ("stalled", "timeout"):
            return Ended(False, tag, cause, message, ends)
        failed = [e for e in exits if e.end.exit != 0]
        real = [e for e in failed if e.end.exit != -signal.SIGPIPE]
        blamed = real[0] if real else failed[0]
        piped = [e.tool.tag for e in failed if e.end.exit == -signal.SIGPIPE and e is not blamed]
        if blamed.end.oom:
            return Ended(False, blamed.tool.tag, "oom",
                         f"{blamed.tool.tag} was killed by the kernel's OOM killer after {blamed.end.seconds:.0f} s",
                         ends)
        message = f"{blamed.tool.tag} exited with {describe(blamed.end.exit)}"
        if piped:
            message += f"; {', '.join(piped)} then lost its pipe"
        return Ended(False, blamed.tool.tag, "failed", message, ends)

    def _ends(self) -> dict[str, ToolEnd]:
        return {e.tool.tag: e.end for e in self.running}

    async def _finish(self, loop) -> None:
        """Each tool's last lines read (at most `DRAIN` after the last exit), its pipes closed, what it left behind
        killed and reaped (`sweep`)."""
        deadline = time.monotonic() + DRAIN
        while any(e.pipes for e in self.running) and (left := deadline - time.monotonic()) > 0:
            self._changed.clear()
            try:
                await asyncio.wait_for(self._changed.wait(), timeout=left)
            except TimeoutError:
                pass
        for entry in self.running:
            for fd in list(entry.pipes):
                self._close(entry, fd, loop)
        await sweep(self.token)


def _holders(token: str) -> list[int]:
    """The processes whose environment carries `token`: a task's tools and all they started."""
    mark = f"{TOKEN}={token}".encode()
    found = []
    for proc in Path("/proc").iterdir():
        if not proc.name.isdigit() or int(proc.name) == os.getpid():
            continue
        try:
            if mark in (proc / "environ").read_bytes().split(b"\0"):
                found.append(int(proc.name))
        except OSError:
            continue
    return found


async def sweep(token: str, *, timeout: float = 5.0) -> list[int]:
    """Every process still carrying `token` killed (SIGKILL), waited for by its pidfd, and reaped when it is this
    process's child (a subreaper's orphan); the pids it killed."""
    loop = asyncio.get_running_loop()
    pids = _holders(token)
    waits = []
    for pid in pids:
        try:
            fd = pidfd.open(pid)
        except ProcessLookupError:
            continue
        try:
            pidfd.send(fd, signal.SIGKILL)
        except ProcessLookupError:
            pass
        done = loop.create_future()
        loop.add_reader(fd, lambda f=done: f.done() or f.set_result(None))
        waits.append((fd, done))
    if waits:
        await asyncio.wait([d for _, d in waits], timeout=timeout)
    for fd, _ in waits:
        loop.remove_reader(fd)
        os.close(fd)
    for pid in pids:
        try:
            os.waitpid(pid, os.WNOHANG)
        except ChildProcessError:
            pass
    return pids
