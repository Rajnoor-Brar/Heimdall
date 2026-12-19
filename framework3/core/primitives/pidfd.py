"""Process file descriptors (Linux ≥ 5.3): a pidfd is readable once its process has exited, so a process is waited on
by an event loop's reader, with no polling and no race with a reused pid.

The base's Python 3.12 is built without `os.pidfd_open` and `signal.pidfd_send_signal` (round 62's finding against
F6), so both are made from `syscall(2)` through ctypes when the os module has none. Their numbers are the same on
every architecture Linux gave them at once (424, 434)."""

from __future__ import annotations

import ctypes
import os
import signal

SYS_PIDFD_SEND_SIGNAL = 424
SYS_PIDFD_OPEN = 434
_libc = ctypes.CDLL(None, use_errno=True)
_libc.syscall.restype = ctypes.c_long


def _check(result: int, what: str) -> int:
    if result < 0:
        errno = ctypes.get_errno()
        raise OSError(errno, f"{what}: {os.strerror(errno)}") if errno != 3 else ProcessLookupError(errno, what)
    return result


def open(pid: int) -> int:                                     # noqa: A001  (pidfd.open, as os.pidfd_open)
    """A pidfd for `pid`, close-on-exec; ProcessLookupError when it is gone."""
    if hasattr(os, "pidfd_open"):
        return os.pidfd_open(pid)
    return _check(_libc.syscall(SYS_PIDFD_OPEN, ctypes.c_int(pid), ctypes.c_uint(0)), f"pidfd_open({pid})")


def send(fd: int, sig: int) -> None:
    """`sig` to the process `fd` holds; ProcessLookupError when it has exited."""
    if hasattr(signal, "pidfd_send_signal"):
        signal.pidfd_send_signal(fd, sig)
        return
    _check(_libc.syscall(SYS_PIDFD_SEND_SIGNAL, ctypes.c_int(fd), ctypes.c_int(int(sig)), None, ctypes.c_uint(0)),
           f"pidfd_send_signal({fd}, {sig})")
