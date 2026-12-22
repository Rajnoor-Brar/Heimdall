"""The command screen (round 63 P9c; carried from the prototype's `command_view.py`): a command of the new tree typed
and run as `framework/bin/heimdall <command>` (never through a shell), its output shown as it comes."""

from __future__ import annotations

import asyncio
import shlex
import sys
from pathlib import Path

from textual.app import ComposeResult
from textual.containers import Vertical
from textual.widgets import Input, Log, Static

FRAMEWORK3 = Path(__file__).resolve().parents[3]


def argv_of(text: str) -> list[str]:
    """`text` as the new tree's argv: `python -m core.cli …` on this interpreter."""
    words = shlex.split(text)
    if words and words[0] in ("heimdall", "heimdall3", "framework/bin/heimdall"):
        words = words[1:]
    return [sys.executable, "-P", "-m", "core.cli", *words]


class CommandView(Vertical):
    def __init__(self):
        super().__init__(id="view-cmd")
        self.process: asyncio.subprocess.Process | None = None

    def compose(self) -> ComposeResult:
        yield Static("a command of the new tree, as `heimdall …` (enter runs it)", id="cmd-title", markup=False)
        yield Input(placeholder="runs", id="cmd-input")
        yield Log(id="cmd-output", highlight=False)

    async def on_input_submitted(self, event: Input.Submitted) -> None:
        event.stop()
        await self.run_command(event.value)

    async def run_command(self, text: str) -> int | None:
        out = self.query_one("#cmd-output", Log)
        if not text.strip():
            return None
        argv = argv_of(text)
        out.write_line(f"$ heimdall {' '.join(argv[3:])}")
        env = {**__import__("os").environ, "PYTHONPATH": str(FRAMEWORK3)}
        self.process = await asyncio.create_subprocess_exec(*argv, stdin=asyncio.subprocess.DEVNULL,
                                                            stdout=asyncio.subprocess.PIPE,
                                                            stderr=asyncio.subprocess.STDOUT, env=env)
        assert self.process.stdout is not None
        async for line in self.process.stdout:
            out.write_line(line.decode("utf-8", "replace").rstrip("\n"))
        code = await self.process.wait()
        out.write_line(f"(exit {code})")
        return code
