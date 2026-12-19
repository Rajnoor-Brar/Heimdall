"""`heimdall stage <stage> <AER> --attempt N --fence F` (rank 9, round 62 P5b; design 31 · 01 § The worker, 3): an
internal task's one subprocess, its progress said through the status pipe (`HEIMDALL_STATUS_FD`) as a standard tool
says it. Until round 64 it runs `pack` alone (Q3 a): stats, plot and report still read today's records."""

from __future__ import annotations

import argparse
import json
import os
import time

from core.logging import pack
from core.primitives.errors import HeimdallError
from core.primitives.paths import records_root

STAGES = ("pack",)
LATER = ("stats", "plot", "report")


def status(**message) -> None:
    """One status line to the worker, when it gave a pipe (src/Status.hh's shape)."""
    fd = os.environ.get("HEIMDALL_STATUS_FD")
    if fd is None:
        return
    line = json.dumps({"t": round(time.time(), 3), "v": 1, **message}) + "\n"
    try:
        os.write(int(fd), line.encode("utf-8"))
    except OSError:
        pass


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="heimdall stage", description="run one internal stage of a Run")
    parser.add_argument("stage")
    parser.add_argument("aer", help="the Run, <A>/<E>/<R>")
    parser.add_argument("--attempt", type=int, required=True)
    parser.add_argument("--fence", type=int, default=0)
    parser.add_argument("--point", help="pack: the point whose logs are packed")
    parser.add_argument("--packaging", default="archive")
    given = parser.parse_args(argv)
    if given.stage in LATER:
        raise HeimdallError(f"heimdall stage {given.stage}: the {given.stage} stage moves into the new tree in round 64",
                            hint="run it with today's heimdall")
    if given.stage not in STAGES:
        raise HeimdallError(f"heimdall stage: no stage {given.stage!r}", hint=f"one of {', '.join(STAGES)}")
    if not given.point:
        raise HeimdallError("heimdall stage pack: name the point (--point P)")
    attempt = records_root() / given.aer / "logs" / f"{given.attempt:03d}"
    status(k="progress", done=0, total=1)
    done = pack.pack_point(attempt, given.point, packaging=given.packaging)
    status(k="progress", done=1, total=1)
    print(f"{given.point}: {done.rows} rows from {done.sources} file(s)"
          + (f", {len(done.mismatched)} mismatched: the .avro kept" if done.mismatched else ""))
    return 1 if done.mismatched else 0
