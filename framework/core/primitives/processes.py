"""A process named so that its reused pid is not taken for it (rank 0): the boot it runs in and when it started there."""

from __future__ import annotations

import os
from pathlib import Path


def started(pid: int | None = None) -> str:
    """`<boot id>:<start, in clock ticks since it>` of a process (this one by default); "" when it is not there."""
    try:
        stat = Path(f"/proc/{pid or os.getpid()}/stat").read_text(encoding="utf-8", errors="replace")
        boot = Path("/proc/sys/kernel/random/boot_id").read_text(encoding="utf-8").strip()
    except OSError:
        return ""
    fields = stat.rsplit(")", 1)[1].split()            # its name, in parentheses, may hold anything
    return "" if fields[0] in ("Z", "X") else f"{boot}:{fields[19]}"


def alive(pid: int, since: str) -> bool:
    """Whether the process that `started` named is the one that runs under `pid`."""
    return bool(since) and started(pid) == since
