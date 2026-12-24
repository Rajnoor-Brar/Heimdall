"""Round 65 P10d3 (Q4 a): until G25's local queue nothing waits for another Run, so a direct launch while another
direct Run is live on this machine says so, a line on stderr and a Warning `run.beside_live` its overseer logs."""

from __future__ import annotations

import json
import socket

import zmq.asyncio

from core.cli import run
from core.execution import workdb
from core.execution.overseer import Overseer
from core.logging import read
from core.primitives import paths
from graphs import made, point, task


def _plant(records, aer: str, *, host: str, scheduler: str = "direct", live: bool = True, ended: bool = False):
    record = records / aer
    (record / "logs").mkdir(parents=True)
    lines = [{"kind": "begin", "attempt": 1, "at": "2026-12-21T10:00:00", "host": host, "scheduler": scheduler}]
    if ended:
        lines.append({"kind": "end", "attempt": 1, "at": "2026-12-21T10:05:00", "verdict": "done"})
    (record / "logs" / "attempts.jsonl").write_text("".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8")
    if live:
        (record / "live").mkdir()
        (record / "live" / "endpoint").write_text("tcp://127.0.0.1:1", encoding="utf-8")


def test_a_direct_run_live_here_is_named_and_no_other(scratch, monkeypatch, capsys):
    records = scratch / "records"
    here = socket.gethostname()
    _plant(records, "A/E/here", host=here)
    _plant(records, "A/E/elsewhere", host=here + "-not")
    _plant(records, "A/E/slurm", host=here, scheduler="slurm")
    _plant(records, "A/E/ended", host=here, ended=True)
    _plant(records, "A/E/quiet", host=here, live=False)
    monkeypatch.setenv(paths.RECORDS_VAR, str(records))
    monkeypatch.chdir(scratch)
    paths.forget_work()
    assert run.beside_live() == [{"code": "run.beside_live", "crit": 2, "args": {"aer": "A/E/here"}}]
    assert "A/E/here runs on this machine too" in capsys.readouterr().err


def test_a_launchs_notice_is_logged_at_its_own_criticality(scratch):
    conn = made(scratch / "rec", [task("pa")], [point("pa")])
    workdb.set_meta(conn, notices=[{"code": "run.beside_live", "crit": 2, "args": {"aer": "A/E/R"}}])
    conn.close()
    ctx = zmq.asyncio.Context()
    ov = Overseer(scratch / "rec", 1, desk="inproc://bl", beats="inproc://bl2", context=ctx, workdir=scratch / "w",
                  complete=lambda spec: None, level=3)
    ov.start()
    ov.close()
    ctx.term()
    (stream,) = (scratch / "rec" / "logs" / "001" / "staff").glob("overseer.*.avro")
    warned = [r for r in read.records(stream) if r["code"] == "run.beside_live"]
    assert [(r["crit"], "A/E/R" in str(r["args"])) for r in warned] == [(2, True)]
