"""Process file descriptors: a pidfd is readable once its process has exited, so a process is waited on by an event
loop's reader, with no polling and no race with a reused pid.

The base's Python 3.12 is built without `os.pidfd_open` and `signal.pidfd_send_signal` (round 62's finding against
F6), so both are made from `syscall(2)` through ctypes when the os module has none. Their numbers are the same on
every architecture Linux gave them at once (424, 434).

Linux has them from 5.3, and Enterprise Linux 7 and 8, which most clusters run, are older (3.10, 4.18). There the
descriptor is a pipe's reading end, which a thread closes the other end of when the process ends: it waits on a child
with `waitid`, leaving it to be reaped by whoever does, and looks at any other process every 20 ms. A signal then goes
to the pid if the process there still started when this one did."""

from __future__ import annotations

import ctypes
import errno
import os
import signal
import threading
import time
from pathlib import Path

SYS_PIDFD_SEND_SIGNAL = 424
SYS_PIDFD_OPEN = 434
_libc = ctypes.CDLL(None, use_errno=True)
_libc.syscall.restype = ctypes.c_long
LOOK = 0.02                                                    # seconds between two looks at a process not our child
_piped: dict[int, tuple[int, str]] = {}                        # an older kernel's descriptor: its process, its start


def _check(result: int, what: str) -> int:
    if result < 0:
        code = ctypes.get_errno()
        raise OSError(code, f"{what}: {os.strerror(code)}")    # ESRCH is a ProcessLookupError
    return result


def _started(pid: int) -> str | None:
    """When `pid` started (its pid and this name one process); None: it is gone, or a zombie."""
    try:
        fields = Path(f"/proc/{pid}/stat").read_text(encoding="utf-8", errors="replace").rsplit(")", 1)[1].split()
    except (FileNotFoundError, ProcessLookupError):
        return None
    return None if fields[0] in "ZX" else fields[19]


def _wait(pid: int, started: str | None, end: int) -> None:
    """The thread of one process: `end` closed once it has exited."""
    try:
        os.waitid(os.P_PID, pid, os.WEXITED | os.WNOWAIT)
    except ChildProcessError:                                  # not our child, or reaped already
        while started is not None and _started(pid) == started:
            time.sleep(LOOK)
    finally:
        os.close(end)


def _pipe(pid: int) -> int:
    """`open` on a kernel without pidfds."""
    os.kill(pid, 0)                                            # ProcessLookupError when it is gone
    started = _started(pid)
    fd, end = os.pipe()
    _piped[fd] = pid, started
    threading.Thread(target=_wait, args=(pid, started, end), name=f"wait-{pid}", daemon=True).start()
    return fd


def open(pid: int) -> int:                                     # noqa: A001  (pidfd.open, as os.pidfd_open)
    """A pidfd for `pid`, close-on-exec; ProcessLookupError when it is gone."""
    try:
        if hasattr(os, "pidfd_open"):
            fd = os.pidfd_open(pid)
        else:
            fd = _check(_libc.syscall(SYS_PIDFD_OPEN, ctypes.c_int(pid), ctypes.c_uint(0)), f"pidfd_open({pid})")
    except OSError as error:                                   # EPERM: an older container runtime's word for ENOSYS
        if error.errno not in (errno.ENOSYS, errno.EPERM):
            raise
        return _pipe(pid)
    _piped.pop(fd, None)                                       # the number was an older one's
    return fd


def send(fd: int, sig: int) -> None:
    """`sig` to the process `fd` holds; ProcessLookupError when it has exited."""
    if fd in _piped:
        pid, started = _piped[fd]
        if started is None or _started(pid) != started:
            raise ProcessLookupError(errno.ESRCH, f"process {pid} has exited")
        os.kill(pid, sig)
        return
    if hasattr(signal, "pidfd_send_signal"):
        signal.pidfd_send_signal(fd, sig)
        return
    _check(_libc.syscall(SYS_PIDFD_SEND_SIGNAL, ctypes.c_int(fd), ctypes.c_int(int(sig)), None, ctypes.c_uint(0)),
           f"pidfd_send_signal({fd}, {sig})")
