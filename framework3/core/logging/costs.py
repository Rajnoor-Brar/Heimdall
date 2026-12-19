"""What logging costs at each packaging level (design 31 03 § Cost; round 61 P4c), measured, never guessed: bytes and
µs a record of a synthetic TRACES stream (`SYNTHETIC` records drawn from the catalogue's codes), and of a tool's lines
(the recorded Sherpa logs replayed through a capture at TRACES: its `.avro`; at VERBOSE: its whole plain stream).
`COSTS` holds what `measure()` gave on the lab PC (2026-12-19, under `taskset -c 0-5 nice -n 10`); a test holds a
fresh measure within a factor of two of it, as tests/runner/test_record_volume.py holds today's."""

from __future__ import annotations

import random
import tempfile
import time
from pathlib import Path

from core.logging import catalogue

SYNTHETIC = 100_000
LINES = 20_000                                         # a tool's lines replayed

#: level → what → {"bytes": a record's (a tool's line's), "us": writing it}: `traces`, the synthetic stream at TRACES;
#: `tool`, a tool's lines as `tool.line` records; `stream`, its whole plain stream (VERBOSE), a line; `packed`
#: (ARCHIVE), the synthetic stream packed into its Parquet, and the pack's time a record.
COSTS = {
    "throughput": {"traces": {"bytes": 82.3, "us": 9.4}, "tool": {"bytes": 134.8, "us": 11.3},
                   "stream": {"bytes": 77.2}},
    "normal": {"traces": {"bytes": 67.6, "us": 11.7}, "tool": {"bytes": 11.8, "us": 11.5},
               "stream": {"bytes": 2.5}},
    "archive": {"traces": {"bytes": 67.6, "us": 11.9}, "tool": {"bytes": 11.9, "us": 11.6},
                "stream": {"bytes": 2.5}, "packed": {"bytes": 8.2, "us": 22.0}},
}


def synthetic(n: int = SYNTHETIC, seed: int = 61):
    """`n` records (crit, code, fields) drawn from the catalogue, each arg a plausible value."""
    draw = random.Random(seed)
    codes = sorted(catalogue.codes().items())
    for i in range(n):
        code, known = codes[draw.randrange(len(codes))]
        args = {a: (draw.randrange(10_000) if draw.random() < 0.5 else f"{a}-{draw.randrange(1000):03d}")
                for a in known["args"]}
        yield known["crit"], code, {"task": f"p{i % 40:02d}/shards/s{i % 8:02d}", "fence": i % 3 + 1, **args}


def tool_lines(n: int = LINES) -> list[bytes]:
    """The recorded Sherpa logs' lines, again and again, to `n` lines."""
    logs = Path(__file__).resolve().parents[3] / "tests" / "fixtures" / "logs"
    lines = [line for path in sorted(logs.glob("sherpa_*.log")) for line in path.read_bytes().splitlines(keepends=True)]
    return [lines[i % len(lines)] for i in range(n)]


def measure(levels=catalogue.PACKAGING, n: int = SYNTHETIC, lines: int = LINES) -> dict:
    """Each level's costs, measured now in a scratch folder: the best of three runs a measure."""
    from core.logging.capture import Capture
    from core.logging.stream import Stream
    out: dict = {}
    records = list(synthetic(n))
    replay = tool_lines(lines)
    with tempfile.TemporaryDirectory(prefix="heimdall-costs-") as scratch:
        folder = Path(scratch)
        for level in levels:
            got = out.setdefault(level, {})
            best = {}
            for run in range(3):
                path = folder / f"{level}.{run}.avro"
                began = time.perf_counter()
                with Stream(path, staff="w_00_001", level=5, packaging=level, flush_every=1.0) as stream:
                    for crit, code, fields in records:
                        stream.log(crit, code, **fields)
                spent = time.perf_counter() - began
                best["traces"] = min(best.get("traces", (float("inf"), 0)), (spent, path.stat().st_size))
                tool, whole = folder / f"{level}.tool.{run}.avro", folder / f"{level}.{run}"
                began = time.perf_counter()
                with Stream(tool, staff="w_00_001", level=5, packaging=level, flush_every=1.0) as stream:
                    cap = Capture("sherpa", 1, stream=stream, folder=whole, level=5, packaging=level)
                    for line in replay:
                        cap.feed(line)
                    cap.end(failed=False)
                spent = time.perf_counter() - began
                plain = next(whole.glob("sherpa.1.log*"))
                best["tool"] = min(best.get("tool", (float("inf"), 0)), (spent, tool.stat().st_size))
                best["stream"] = (0.0, plain.stat().st_size)
            got["traces"] = {"bytes": best["traces"][1] / n, "us": best["traces"][0] / n * 1e6}
            got["tool"] = {"bytes": best["tool"][1] / lines, "us": best["tool"][0] / lines * 1e6}
            got["stream"] = {"bytes": best["stream"][1] / lines}
            if catalogue.packaging(level).get("pack"):            # ARCHIVE: the traces packed into a Parquet
                from core.logging import pack
                point = folder / f"{level}.attempt" / "points" / "p"
                point.mkdir(parents=True)
                (folder / f"{level}.0.avro").rename(point / "pythia.1.avro")
                began = time.perf_counter()
                done = pack.pack_point(point.parent.parent, "p", packaging=level)
                spent = time.perf_counter() - began
                got["packed"] = {"bytes": done.parquet.stat().st_size / n, "us": spent / n * 1e6}
    return out


if __name__ == "__main__":
    import json
    print(json.dumps(measure(), indent=1))

#: What a worker costs in resident memory (round 62 P5c), measured on the lab PC (2026-12-19, under
#: `taskset -c 0-5 nice -n 10`, two runs each, 12.3 and 12.4; 66.5 and 66.3) with P5b's point (Demo/jets single, 2000
#: events): `process_mb`, a worker process's peak resident set (`VmHWM`) at its commit, its tools not counted (each a
#: process of its own); `inline_mb`, what an inline worker adds to its host: the host's peak from the task's start (its
#: peak reset by `/proc/self/clear_refs`) to the commit, less its resident set at the start, after the worker module's
#: import and the launch. tests3/core/execution/test_worker_cost.py holds a fresh measure within a factor of two.
WORKER = {"process_mb": 66.4, "inline_mb": 12.4}
