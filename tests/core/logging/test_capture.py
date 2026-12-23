"""A tool's capture (round 61 P4b; design 31 03 § Capture): lines across reads, frames, escapes, bad UTF-8, long lines;
the recorded Sherpa logs read the same in chunks of every size; warnings said once then counted; the tail on a
failure; the whole stream at VERBOSE, plain or `.log.zst` read by `zstdcat` to its last frame after a kill."""

from __future__ import annotations

import os
import shutil
import signal
import subprocess
import sys
import textwrap
import time
import tomllib

import pytest

from conftest import REPO
from core.logging import capture, read, stream
from core.logging.capture import Capture, Lines

LOGS = REPO / "tests" / "fixtures" / "logs"
SHERPA = sorted(LOGS.glob("sherpa_*.log"))
RULES = tomllib.loads((REPO / "framework" / "standard" / "tools" / "sherpa" / "filters.toml").read_text(encoding="utf-8"))["rule"]


def _all(chunks, final=True) -> list[tuple[str, bool]]:
    lines = Lines()
    out = []
    for chunk in chunks:
        out += lines.feed(chunk)
    return out + lines.feed(b"", final=final)


def _cut(data: bytes, size: int) -> list[bytes]:
    return [data[i:i + size] for i in range(0, len(data), size)]


def test_a_line_waits_for_its_end():
    assert _all([b"one\ntw", b"o\nthr", b"ee"]) == [("one", False), ("two", False), ("three", False)]


def test_an_escape_cut_across_reads_is_taken_out():
    assert _all([b"\x1b[1", b";31mred\x1b", b"[0m text\n"]) == [("red text", False)]
    assert _all([b"\x1b]0;a ti", b"tle\x07shown\n"]) == [("shown", False)]
    assert _all([b"c1 \xc2", b"\x9b2Jgone\n"]) == [("c1 gone", False)]                  # a C1 CSI, cut mid-character


def test_a_carriage_return_makes_a_frame_and_crlf_a_line():
    assert _all([b"10%\r20%\r30%\ndone\r\n"]) == [("10%", True), ("20%", True), ("30%", False), ("done", False)]
    assert _all([b"10%\r", b"\nnext\n"]) == [("10%", False), ("next", False)]          # a CRLF cut between reads
    assert _all([b"10%\r", b"20%\r"]) == [("10%", True), ("20%", True)]                  # a counter left on its line


def test_invalid_utf8_is_replaced_not_raised():
    assert _all([b"bad \xff\xfe byte\n"]) == [("bad �� byte", False)]


def test_a_line_longer_than_a_read():
    long = b"x" * 200_000
    assert _all(_cut(long + b"\nend\n", 4096)) == [("x" * 200_000, False), ("end", False)]


@pytest.mark.parametrize("log", SHERPA, ids=[p.stem for p in SHERPA])
def test_sherpas_logs_read_the_same_in_every_chunk_size(log):
    data = log.read_bytes()
    whole = _all([data])
    assert len(whole) > 10 and not any("\x1b" in text for text, _ in whole)
    for size in range(1, 65):
        assert _all(_cut(data, size)) == whole, size


class Recorded:
    """A Stream's stand-in that keeps what it is given, as a Stream at TRACES would write it."""

    def __init__(self):
        self.records = []

    def log(self, crit, code, **fields):
        self.records.append((crit, code, fields))
        return True


def _capture(scratch, **kw) -> tuple[Capture, Recorded]:
    got = Recorded()
    return Capture("sherpa", 1, stream=got, rules=RULES, folder=scratch / "logs", task="p1", **kw), got


def test_sherpas_log_classified(scratch):
    cap, got = _capture(scratch)
    data = (LOGS / "sherpa_dropped_process.log").read_bytes()
    for chunk in _cut(data, 37):
        cap.feed(chunk)
    cap.end(failed=False)
    codes = [code for _, code, _ in got.records]
    assert "tool.line" in codes
    assert any(code in ("tool.warning", "tool.error") for code in codes)
    lines = [f["line"] for _, code, f in got.records if code == "tool.line"]
    assert not any("\x1b" in line for line in lines)


def test_a_warning_said_once_then_counted(scratch):
    cap, got = _capture(scratch, level=5)
    cap.rules = [(capture.re.compile("^WARN"), {"match": "^WARN", "emit": "warn"})]
    cap.feed(b"WARN step 1 slow\nWARN step 2 slow\nWARN step 3 slow\nfine\n")
    said = [(c, f["count"]) for _, c, f in got.records if c == "tool.warning"]
    assert said == [("tool.warning", 1)]
    cap.end(failed=False)
    said = [(c, f["count"], f["line"]) for _, c, f in got.records if c == "tool.warning"]
    assert said == [("tool.warning", 1, "WARN step 1 slow"), ("tool.warning", 3, "WARN step 1 slow")]


def test_progress_goes_to_the_state_not_the_records(scratch):
    cap, got = _capture(scratch)
    cap.feed(b"  Event 100 ( 1s elapsed / 9s left ) -> ETA: x\r  Event 200 ( 2s elapsed / 8s left ) -> ETA: x\r")
    cap.feed_status(b'{"t": 1, "k": "progress", "done": 250, "total": 1000}\n{"t": 2, "k": "ph')
    cap.feed_status(b'ase", "phase": "generating"}\n')
    assert (cap.progress.count, cap.progress.total, cap.progress.phase) == (250, 1000, "generating")
    assert not [c for _, c, _ in got.records if c == "tool.line"]


def test_the_tail_on_a_failure_frames_folded(scratch):
    cap, _ = _capture(scratch, tail=3)
    cap.feed(b"a\nb\nc\nd\n10%\r50%\r90%")
    tail = cap.end(failed=True)
    assert tail == scratch / "logs" / "sherpa.1.log"
    assert tail.read_text(encoding="utf-8") == "c\nd\n90%\n"
    ok, _ = _capture(scratch / "ok")
    ok.feed(b"a\n")
    assert ok.end(failed=False) is None and not (scratch / "ok" / "logs").exists()


@pytest.mark.parametrize("packaging, name", [("throughput", "sherpa.1.log"), ("normal", "sherpa.1.log.zst")])
def test_the_whole_stream_at_verbose(scratch, packaging, name):
    cap, _ = _capture(scratch, level="verbose", packaging=packaging, flush_every=0)
    data = (LOGS / "sherpa_routine.log").read_bytes()
    for chunk in _cut(data, 50):
        cap.feed(chunk)
    cap.end(failed=False)
    path = scratch / "logs" / name
    text = read.plain_text(path)
    assert text == "".join(f"{line}\n" for line, frame in _all([data]) if not frame)
    standard, _ = _capture(scratch / "standard", level="standard")
    standard.feed(data)
    standard.end(failed=False)
    assert not (scratch / "standard" / "logs").exists()


WRITER = textwrap.dedent("""
    import sys, time
    sys.path.insert(0, sys.argv[2])
    from pathlib import Path
    from core.logging.capture import Capture

    class Nothing:
        def log(self, *a, **k):
            return False

    cap = Capture("tool", 1, stream=Nothing(), folder=Path(sys.argv[1]), level="verbose", packaging="normal",
                  flush_every=0.002)
    n = 0
    while True:
        cap.feed(f"line {n:08d} {'y' * 100}\\n".encode())
        n += 1
        if n % 20 == 0:
            time.sleep(0.001)
""")


@pytest.mark.skipif(shutil.which("zstdcat") is None, reason="no zstdcat")
def test_a_killed_writer_leaves_a_zst_read_to_its_last_frame(scratch):
    writer = subprocess.Popen([sys.executable, "-c", WRITER, str(scratch), str(REPO / "framework")])
    path = scratch / "tool.1.log.zst"
    deadline = time.monotonic() + 30
    while (not path.exists() or path.stat().st_size < 50_000) and time.monotonic() < deadline:
        time.sleep(0.02)
    os.kill(writer.pid, signal.SIGKILL)
    writer.wait()
    done = subprocess.run(["zstdcat", str(path)], capture_output=True)
    lines = done.stdout.decode().splitlines()
    whole = [line for line in lines if len(line) == 114]
    assert len(whole) > 100
    assert [line[:13] for line in whole] == [f"line {n:08d}" for n in range(len(whole))]
    assert len(lines) - len(whole) <= 1                                   # at most the last frame's cut line


def test_a_tool_line_reaches_a_stream_at_traces_only(scratch):
    for level, expected in (("standard", False), ("traces", True)):
        path = scratch / f"{level}.avro"
        with stream.Stream(path, staff="w_00_001", level=level) as s:
            cap = Capture("sherpa", 1, stream=s, folder=scratch / level, level=level)
            cap.feed(b"hello\n")
            cap.end(failed=False)
        assert path.exists() == expected


def test_the_record_a_provenance_keeps_is_todays(scratch):
    """Round 62 P5b: what today's `status.Reader` hands a provenance, from the same lines and messages: each warning by
    its text with its count and first line's number (a status message's at the count so far), the `fact` lines, the
    `stat` table, the `summary` fields merged, the last cross section, the cut status lines counted."""
    cap, _ = _capture(scratch)
    cap.rules = [(capture.re.compile(r["match"]), r) for r in (
        {"match": "^WARN", "emit": "warn"},
        {"match": "^seed", "emit": "fact"},
        {"match": r"^(?P<what>\w+) errors: (?P<count>[\d,]+)", "emit": "stat"},
        {"match": r"^sigma = (?P<xsec>[\d.]+) \+- (?P<xsec_err>[\d.]+)", "emit": "xsec"})]
    cap.feed(b"start\nWARN step 1 slow\nWARN step 1 slow\nseed 42\nBeam errors: 1,204\nsigma = 3.5 +- 0.25\n")
    cap.feed_status(b'{"t": 1, "v": 1, "k": "summary", "written": 10}\n{"t": 1, "v": 1, "k": "log", "level": "warn", '
                    b'"msg": "late"}\n{"t": 1, "v": 1, "k": "summary", "accepted": 9}\n{"t": 1, "v"\n')
    cap.end(failed=False)
    assert cap.record.signals("warn") == {"WARN step 1 slow": [2, 2], "late": [1, 6]}
    assert cap.record.reported() == {"status_lines_lost": 1, "facts": ["seed 42"], "stats": {"Beam": 1204},
                                     "summary": {"written": 10, "accepted": 9}, "xsec_pb": [3.5, 0.25]}


def test_a_tools_notice_is_a_record_and_kept(scratch):
    """A tool's `log` at level notice (a choice it made in its own code) is a `tool.notice` (1), said once with its
    repeats counted, and kept for the provenance as its warnings are."""
    cap, got = _capture(scratch)
    cap.feed_status(b'{"t": 1, "k": "log", "level": "notice", "msg": "repaired 3 of 40 events"}\n' * 2)
    cap.end(failed=False)
    said = [(crit, f["count"], f["line"]) for crit, code, f in got.records if code == "tool.notice"]
    assert said == [(1, 1, "repaired 3 of 40 events"), (1, 2, "repaired 3 of 40 events")]
    assert cap.record.signals("notice") == {"repaired 3 of 40 events": [2, None]}
    assert cap.record.signals("warn") == {} == cap.record.signals("error")
