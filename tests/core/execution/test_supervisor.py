"""The toolchain supervisor (round 62 P5a; design 31 01 § The worker, step 3), with small real scripts: tools of a group
start at once; their output reaches their capture, the status pipe too; their threads are pinned; a grandchild that
left its group is killed and reaped with the task; stall and timeout give their causes; a SIGPIPE death is not blamed;
a cancel kills the group; the OOM killer gives cause `oom` (under a memory-capped systemd scope, where there is one)."""

from __future__ import annotations

import asyncio
import json
import os
import select
import shutil
import signal
import subprocess
import sys
import textwrap
import time
from pathlib import Path

import pytest

from conftest import REPO
from core.execution import supervisor
from core.execution.supervisor import Group, Tool
from core.logging.capture import Capture
from core.logging.stream import Stream
from core.primitives import pidfd

PY = sys.executable


OLD = """
import ctypes, os, signal
from core.primitives import pidfd
class Old:
    def syscall(self, number, *args):
        ctypes.set_errno(38)
        return -1
pidfd._libc = Old()
for module, name in ((os, "pidfd_open"), (signal, "pidfd_send_signal")):
    if hasattr(module, name):
        delattr(module, name)
"""


@pytest.fixture(autouse=True, params=["pidfd", "an older kernel"])
def kernel(request, monkeypatch):
    """Every case twice: as this kernel is, and as one before Linux 5.3 is (Enterprise Linux 7 and 8, so most
    clusters), whose `pidfd_open` answers ENOSYS. The code a harness's own process runs first is returned."""
    if request.param == "pidfd":
        return ""
    for module, name in ((os, "pidfd_open"), (signal, "pidfd_send_signal")):
        monkeypatch.delattr(module, name, raising=False)
    monkeypatch.setattr(pidfd, "_libc", pidfd._libc)            # put back after the case
    exec(OLD, {})
    return OLD


def _run(group: Group) -> supervisor.Ended:
    return asyncio.run(asyncio.wait_for(group.run(), timeout=30))


def _sh(tag: str, script: str, cwd: Path, **kw) -> Tool:
    return Tool(tag, ["/bin/sh", "-c", script], cwd, **kw)


def _capture(scratch: Path, tag: str) -> Capture:
    return Capture(tag, 1, stream=Stream(scratch / f"{tag}.1.avro", staff="w_00_001"), folder=scratch)


def _gone(pid: int) -> bool:
    return not Path(f"/proc/{pid}").exists()


def test_the_tools_of_a_group_start_at_once(scratch):
    """Each waits for the other's flag: only tools started together both end."""
    wait = "i=0; while [ ! -e {other} ] && [ $i -lt 200 ]; do sleep 0.05; i=$((i+1)); done; [ -e {other} ]"
    tools = [_sh("a", f"touch a.flag; {wait.format(other='b.flag')}", scratch),
             _sh("b", f"touch b.flag; {wait.format(other='a.flag')}", scratch)]
    ended = _run(Group(tools))
    assert ended.ok, ended
    assert {t: e.exit for t, e in ended.tools.items()} == {"a": 0, "b": 0}


def test_output_status_and_threads_reach_the_capture(scratch):
    status = ('printf \'{"t": 1, "v": 1, "k": "progress", "done": 40, "total": 100}\\n\' > /dev/fd/$HEIMDALL_STATUS_FD; '
              'echo "threads $OMP_NUM_THREADS"; echo oops >&2')
    captures = {"gen": _capture(scratch, "gen")}
    ended = _run(Group([_sh("gen", status, scratch, status="standard")], captures=captures, cores=3))
    assert ended.ok, ended
    progress = captures["gen"].progress
    assert (progress.count, progress.total) == (40, 100)
    assert progress.last_line == "oops"
    assert captures["gen"].ring.text().splitlines() == ["threads 3", "oops"]


def test_a_tools_own_env_wins_over_the_pinned_threads(scratch):
    captures = {"t": _capture(scratch, "t")}
    _run(Group([_sh("t", "echo $OMP_NUM_THREADS", scratch, env={"OMP_NUM_THREADS": "7"})], captures=captures,
               cores=2))
    assert captures["t"].progress.last_line == "7"


def test_a_failure_is_blamed_and_the_rest_stopped(scratch):
    tools = [_sh("bad", "exit 4", scratch), _sh("slow", "exec sleep 60", scratch)]
    ended = _run(Group(tools, kill_grace=1))
    assert (ended.ok, ended.blamed, ended.cause) == (False, "bad", "failed")
    assert ended.message == "bad exited with exit code 4"
    assert ended.tools["slow"].exit == -signal.SIGTERM


def test_a_tool_that_ignores_sigterm_is_killed_after_the_grace(scratch):
    tools = [_sh("bad", "exit 1", scratch), _sh("stubborn", "trap '' TERM; while :; do sleep 0.1; done", scratch)]
    ended = _run(Group(tools, kill_grace=0.5))
    assert ended.tools["stubborn"].exit == -signal.SIGKILL and not ended.tools["stubborn"].oom


def test_a_stalled_tool(scratch):
    ended = _run(Group([_sh("quiet", "exec sleep 60", scratch, stall_after=0.3)], kill_grace=1))
    assert (ended.blamed, ended.cause) == ("quiet", "stalled")
    assert "stall_after 0.3 s" in ended.message


def test_a_tool_has_longer_until_its_first_line_and_stall_after_from_then_on(scratch):
    slow = "sleep 0.8; echo up; exec sleep 60"             # libraries loaded over a busy disk, then a hang
    began = time.monotonic()
    ended = _run(Group([_sh("slow", slow, scratch, stall_after=0.3)], kill_grace=1, first_line=10.0))
    assert (ended.blamed, ended.cause) == ("slow", "stalled") and time.monotonic() - began >= 1.1
    assert "stall_after 0.3 s" in ended.message
    ended = _run(Group([_sh("mute", "exec sleep 60", scratch, stall_after=0.2)], kill_grace=1, first_line=0.6))
    assert ended.cause == "stalled" and "first_line 0.6 s" in ended.message
    ended = _run(Group([_sh("patient", "sleep 0.6; echo up", scratch, stall_after=5)], kill_grace=1, first_line=0.2))
    assert ended.ok                                        # never less than its own stall_after


def test_a_tool_past_its_timeout(scratch):
    talker = "while :; do echo tick; sleep 0.05; done"
    ended = _run(Group([_sh("talker", talker, scratch, timeout=0.4, stall_after=10)], kill_grace=1))
    assert (ended.blamed, ended.cause) == ("talker", "timeout")


def test_a_sigpipe_death_is_not_blamed(scratch):
    """The consumer leaves the FIFO, the producer dies of SIGPIPE first, the consumer then fails: it is blamed."""
    os.mkfifo(scratch / "fifo")
    tools = [_sh("producer", "exec yes > fifo", scratch),
             _sh("consumer", "head -c 10 fifo > /dev/null; sleep 0.5; exit 3", scratch)]
    ended = _run(Group(tools, kill_grace=1))
    assert ended.tools["producer"].exit == -signal.SIGPIPE
    assert (ended.blamed, ended.cause) == ("consumer", "failed")
    assert ended.message == "consumer exited with exit code 3; producer then lost its pipe"


def test_a_cancel_kills_the_group(scratch):
    async def go():
        group = Group([_sh("a", "exec sleep 60", scratch), _sh("b", "exec sleep 60", scratch)], kill_grace=1)
        task = asyncio.ensure_future(group.run())
        while len(group.running) < 2:
            await asyncio.sleep(0)
        group.cancel("a spare")
        return await asyncio.wait_for(task, timeout=10)

    ended = asyncio.run(go())
    assert (ended.ok, ended.cause, ended.message) == (False, "cancelled", "a spare")
    assert {e.exit for e in ended.tools.values()} == {-signal.SIGTERM}


HARNESS = """
import asyncio, json, sys
from pathlib import Path
from core.execution import supervisor
supervisor.become_subreaper()
tool = supervisor.Tool("t", ["/bin/sh", "-c", sys.argv[1]], Path(sys.argv[2]))
ended = asyncio.run(supervisor.Group([tool], kill_grace=1).run())
print(json.dumps({"ok": ended.ok, "cause": ended.cause, "message": ended.message, "exit": ended.tools["t"].exit,
                  "oom": ended.tools["t"].oom}))
"""


def _harness(script: str, cwd: Path, kernel: str, prefix: list[str] = ()) -> dict:
    env = {**os.environ, "PYTHONPATH": str(REPO / "framework")}
    done = subprocess.run([*prefix, PY, "-c", kernel + HARNESS, script, str(cwd)], capture_output=True, text=True, env=env,
                          timeout=60)
    assert done.returncode == 0, done.stderr[-2000:]
    return json.loads(done.stdout.splitlines()[-1])


def test_a_grandchild_that_left_its_group_is_killed_and_reaped(scratch, kernel):
    """The tool starts a grandchild in a session of its own and exits 0; the task's end kills it, and the worker, its
    subreaper, reaps it (no zombie is left)."""
    script = "setsid sh -c 'echo $$ > grandchild; exec sleep 600' < /dev/null > /dev/null 2>&1 & " \
             "while [ ! -s grandchild ]; do sleep 0.01; done"
    ended = _harness(script, scratch, kernel)
    assert ended["ok"], ended
    pid = int((scratch / "grandchild").read_text())
    assert _gone(pid), Path(f"/proc/{pid}/status").read_text()


def _scope() -> list[str] | None:
    """A memory-capped user scope, where systemd can make one (A15)."""
    if not shutil.which("systemd-run"):
        return None
    prefix = ["systemd-run", "--user", "--scope", "--quiet", "-p", "MemoryMax=160M", "-p", "MemorySwapMax=0",
              "-p", "OOMPolicy=continue"]
    if subprocess.run([*prefix, "true"], capture_output=True, timeout=30).returncode != 0:
        return None
    return prefix


def test_the_oom_killer_gives_cause_oom(scratch, kernel):
    prefix = _scope()
    if prefix is None:
        pytest.skip("no delegated cgroup v2: systemd-run --user --scope -p MemoryMax cannot run here (A15)")
    hog = f"exec {PY} -c 'x = b\"x\" * (1 << 30); print(len(x))'"
    ended = _harness(hog, scratch, kernel, prefix)
    assert (ended["ok"], ended["cause"], ended["oom"]) == (False, "oom", True), ended
    assert ended["exit"] == -signal.SIGKILL


def _left(pid: int) -> bool:
    """Alive and not a zombie waiting to be reaped."""
    try:
        state = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[0]
    except (FileNotFoundError, ProcessLookupError):
        return False
    return state != "Z"


def test_a_tool_dies_with_its_worker(scratch, kernel):
    """The worker (here the harness, its subreaper) killed by SIGKILL mid-group: the kernel kills its tool
    (`PR_SET_PDEATHSIG`, round 64 P0a), which once lived on, reparented, for ever."""
    env = {**os.environ, "PYTHONPATH": str(REPO / "framework")}
    worker = subprocess.Popen([PY, "-c", kernel + HARNESS, "echo $$ > tool; exec sleep 600", str(scratch)], env=env,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    pidfile = scratch / "tool"
    try:
        end = time.monotonic() + 30
        while not (pidfile.exists() and pidfile.read_text().strip()):
            assert time.monotonic() < end, "the tool never started (no pid file in 30 s)"
            time.sleep(0.02)
        tool = int(pidfile.read_text())
        worker.kill()
        worker.wait(timeout=10)
        end = time.monotonic() + 5
        while _left(tool) and time.monotonic() < end:
            time.sleep(0.02)
        assert not _left(tool), Path(f"/proc/{tool}/status").read_text()
    finally:
        worker.kill()
        if pidfile.exists() and pidfile.read_text().strip():
            try:
                os.kill(int(pidfile.read_text()), signal.SIGKILL)
            except ProcessLookupError:
                pass


def test_a_process_that_is_no_child_of_ours_is_waited_on_too(scratch):
    """The sweep's: a grandchild whose parent still lives. Its file descriptor is readable at its end, not before."""
    parent = subprocess.Popen(["/bin/sh", "-c", "sleep 600 & echo $! > left; wait; sleep 600"], cwd=scratch)
    try:
        end = time.monotonic() + 10
        while not ((scratch / "left").exists() and (scratch / "left").read_text().strip()):
            assert time.monotonic() < end
            time.sleep(0.01)
        fd = pidfd.open(int((scratch / "left").read_text()))
        assert select.select([fd], [], [], 0.3)[0] == []
        pidfd.send(fd, signal.SIGKILL)
        assert select.select([fd], [], [], 5)[0] == [fd]
        os.close(fd)
    finally:
        parent.kill()
        parent.wait()


def test_a_process_that_is_gone_has_no_descriptor():
    gone = subprocess.Popen(["/bin/true"])
    gone.wait()
    with pytest.raises(ProcessLookupError):
        pidfd.open(gone.pid)
