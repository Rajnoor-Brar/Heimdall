"""A command run from the app (round 68; design 34 § How a command runs): `heimdall …` as a child process of its own
group, in the work dir it is about, with no terminal, so it never asks; its lines as they come, then its exit. A long action is a job instead
(`JobChild`), which the app may be left without ending."""

from __future__ import annotations

import asyncio
import os
import re
import signal
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from core.offices import jobs
from core.primitives import paths

ESCAPES = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]|\x1b\][^\x07]*\x07")
#: Roots that belong to the work dir in front, left out for a command about another.
ROOTS = (paths.RECORDS_VAR, paths.RESULTS_VAR, paths.CACHE_VAR, paths.CONFIGS_VAR, paths.REPORTS_VAR)


def heimdall(argv: list[str]) -> list[str]:
    """`heimdall argv…` as this same Python runs it."""
    return [sys.executable, "-X", "utf8", str(paths.heimdall_root() / "framework" / "bin" / "run"), *argv]


def environment(work: Path | None, columns: int = 100) -> dict[str, str]:
    env = dict(os.environ, COLUMNS=str(columns), NO_COLOR="1")
    if work is not None and Path(work).resolve() != paths.find_work():
        env = {k: v for k, v in env.items() if k not in ROOTS} | {paths.WORK_VAR: str(work)}
    return env


@dataclass
class Child:
    """A command that ends with the app."""
    argv: list[str]                                    # what follows `heimdall`
    work: Path | None
    lines: list[str] = field(default_factory=list)
    code: int | None = None
    took: float = 0.0
    process: asyncio.subprocess.Process | None = None
    since: float | None = None                         # when it was asked for (monotonic): its process comes a moment later
    unwanted: bool = False                             # it was asked to end before there was one

    @property
    def going(self) -> bool:
        return self.since is not None and self.code is None

    def begin(self) -> None:
        self.since = time.monotonic()

    #: Whether it goes on once the app is left.
    stays = False

    def said(self) -> str:
        return "\n".join(self.lines)

    async def run(self, on_line: Callable[[str], None], columns: int = 100, env: dict | None = None) -> int:
        begun = time.monotonic()
        self.process = await asyncio.create_subprocess_exec(
            *heimdall(self.argv), cwd=self.work or Path.cwd(), env=environment(self.work, columns) | (env or {}),
            stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT,
            start_new_session=True)
        if self.unwanted:
            self.end()
        left = b""
        while chunk := await self.process.stdout.read(65536):
            *whole, left = (left + chunk).replace(b"\r\n", b"\n").replace(b"\r", b"\n").split(b"\n")
            for line in whole:
                self._line(line, on_line)
        if left:
            self._line(left, on_line)
        code = await self.process.wait()
        self.code, self.took = code, time.monotonic() - begun
        return code

    def _line(self, raw: bytes, on_line: Callable[[str], None]) -> None:
        line = ESCAPES.sub("", raw.decode("utf-8", "replace")).expandtabs(8)
        self.lines.append(line)
        on_line(line)

    def end(self) -> None:
        """Ask it to end, as ctrl-c would."""
        self.unwanted = True
        if self.process is not None and self.code is None:
            try:
                os.killpg(self.process.pid, signal.SIGINT)
            except ProcessLookupError:
                pass


@dataclass
class JobChild(Child):
    """A long action (`core.offices.jobs`): a job of its own, followed by its files. Leaving the app leaves it at work."""
    job: jobs.Job | None = None
    stays = True

    async def run(self, on_line: Callable[[str], None], columns: int = 100, env: dict | None = None) -> int:
        self.job = jobs.start(self.argv, work=self.work, env=environment(self.work, columns) | (env or {}), cwd=self.work or Path.cwd())
        if self.unwanted:
            self.end()
        tail = jobs.Tail(self.job.output)
        while True:
            going = self.job.live
            for line in tail.look(last=not going):
                line = ESCAPES.sub("", line).expandtabs(8)
                self.lines.append(line)
                on_line(line)
            if not going:
                break
            await asyncio.sleep(0.2)
        self.code, self.took = self.job.code if self.job.code is not None else 1, self.job.took
        return self.code

    def end(self) -> None:
        self.unwanted = True
        if self.job is not None and self.code is None and self.job.live:
            self.job.stop()


def child(argv: list[str], work: Path | None) -> Child:
    """What runs `heimdall argv`: a long action as a job, anything else as the app's own child."""
    return JobChild(argv, work) if jobs.is_long(argv) else Child(argv, work)
