"""The Runs a machine knows (round 63 P9c; A17) and the plain lines (06 § What opens what), over P9a's recorded
fixtures placed under a records/ folder of the test's."""

from __future__ import annotations

import io
import shutil
from pathlib import Path

import pytest
from rich.console import Console

from core.primitives.errors import HeimdallError
from core.ui.printers import plain
from core.watcher import find, runs, view
from recorded import FIXTURES


def placed(records: Path) -> dict[str, Path]:
    out = {}
    for case, aer in (("direct", "Demo/jets/single_direct"), ("slurm_lost", "Demo/jets/single_slurm"),
                      ("finished", "Demo/seed_sweep/default")):
        out[case] = records / aer
        shutil.copytree(FIXTURES / case, out[case])
    return out


def test_the_scan_reads_the_registered_work_dirs_records(scratch, monkeypatch):
    work = scratch / "elsewhere"
    placed(work / "records")
    registry = scratch / "workdirs.toml"
    registry.write_text(f'["elsewhere"]\npath = "{work}"\nrecognised = "2027-01-15"\n', encoding="utf-8")
    monkeypatch.setenv("HEIMDALL_WORKDIRS", str(registry))
    assert (work / "records").resolve() in runs.records_folders()
    monkeypatch.setattr(runs, "records_folders", lambda: [(work / "records").resolve()])
    by = {e.aer: e for e in runs.scan()}
    assert set(by) == {"Demo/jets/single_direct", "Demo/jets/single_slurm", "Demo/seed_sweep/default"}
    assert by["Demo/jets/single_direct"].state == "live" and by["Demo/seed_sweep/default"].state == "done"


def test_resolve_by_aer_by_tail_and_the_newest_live(scratch, monkeypatch):
    places = placed(scratch / "records")
    monkeypatch.setattr(runs, "records_folders", lambda: [(scratch / "records").resolve()])
    assert runs.resolve("Demo/seed_sweep/default").record == places["finished"].resolve()
    assert runs.resolve("default").record == places["finished"].resolve()
    assert runs.resolve(None).live
    with pytest.raises(HeimdallError, match="no Run nothing"):
        runs.resolve("nothing")


def test_plain_lines_say_what_changed_and_the_runs_line(scratch):
    record = shutil.copytree(FIXTURES / "slurm_lost", scratch / "r")
    run = view.watch(record, find.Reader())
    said = plain.changes(None, run)
    assert "phase " + run.phase in said and any(line.startswith("f02 lost") for line in said)
    assert plain.changes(run, run) == []
    assert run_line_parts(plain.run_line(run))


def run_line_parts(line: str) -> bool:
    return " · attempt 1 · " in line and " · points " in line and "ETA" in line


def test_follow_ends_with_the_verdict_of_a_finished_run(scratch):
    record = shutil.copytree(FIXTURES / "finished", scratch / "r")
    out = io.StringIO()
    verdict = plain.follow(record, console=Console(file=out, width=200), sleep=lambda s: None)
    assert verdict == "done"
    assert " · done · " in out.getvalue().splitlines()[-1]


def test_follow_says_lost_when_the_overseer_is_gone_with_no_end(scratch):
    record = shutil.copytree(FIXTURES / "direct", scratch / "r")            # live: no end written
    out = io.StringIO()
    asked = []

    def gone():
        asked.append(1)
        return len(asked) > 1                                               # alive at the first ask, gone at the next
    verdict = plain.follow(record, console=Console(file=out, width=200), sleep=lambda s: None, gone=gone,
                           gone_every=0.0)
    assert verdict == "lost" and len(asked) == 2
    assert out.getvalue().splitlines()[-1].endswith("its overseer is gone with no end written: lost")


def test_follow_takes_an_end_written_just_before_the_overseer_went(scratch):
    record = shutil.copytree(FIXTURES / "finished", scratch / "r")
    verdict = plain.follow(record, console=Console(file=io.StringIO(), width=200), sleep=lambda s: None,
                           gone=lambda: True)
    assert verdict == "done"


def test_follow_takes_a_durable_end_while_another_overseer_has_live_state(scratch):
    """A singleton successor's live snapshot cannot make the completed launch look lost."""
    record = shutil.copytree(FIXTURES / "direct", scratch / "r")
    with (record / "logs" / "attempts.jsonl").open("a", encoding="utf-8") as handle:
        handle.write('\n{"kind":"end","attempt":1,"verdict":"done"}\n')
    assert not view.watch(record, find.Reader()).ended
    out = io.StringIO()
    verdict = plain.follow(record, console=Console(file=out, width=200), sleep=lambda s: None,
                           gone=lambda: True)
    assert verdict == "done", out.getvalue()


def test_follow_keeps_the_original_attempt_when_a_later_attempt_begins(scratch):
    record = shutil.copytree(FIXTURES / "direct", scratch / "r")
    with (record / "logs" / "attempts.jsonl").open("a", encoding="utf-8") as handle:
        handle.write('\n{"kind":"end","attempt":1,"verdict":"done"}\n')

    def gone():
        with (record / "logs" / "attempts.jsonl").open("a", encoding="utf-8") as handle:
            handle.write('{"kind":"begin","attempt":2}\n{"kind":"end","attempt":2,"verdict":"failed"}\n')
        return False

    verdict = plain.follow(record, console=Console(file=io.StringIO(), width=200), sleep=lambda s: None,
                           gone=gone, attempt=1, once=True)
    assert verdict == "done"
