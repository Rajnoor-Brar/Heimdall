"""New kinds in filters.toml (V203): `reason` (quoted by a failure), `fact` (kept with the attempt),
`stat` (a counts table) and `integration` (a prepare step's σ ± err and phase); a folder's rules whatever its
status; Sherpa's and Pythia's rules on real transcripts; [diagnose], a failed tool asked again. Round 65 P10d5: read by
the new staff's `Capture` (today's `status.Reader`), and a failure's reason and [diagnose] through a run of the new
staff (today's `execute.run_point`)."""

from __future__ import annotations

import tomllib
from dataclasses import replace
from pathlib import Path

import pytest

from core.execution import point as execute
from core.logging.capture import Capture
from core.tools import planning as session_plan
from core.tools import tools_folders
from core.tools.request import RunRequest

FOLDERS = Path(__file__).resolve().parents[3] / "framework" / "standard" / "tools"


def rules(folder: str) -> list[dict]:
    return tomllib.loads((FOLDERS / folder / "filters.toml").read_text(encoding="utf-8"))["rule"]


class Recorded:
    """A Stream's stand-in that keeps what it is given."""

    def __init__(self):
        self.records = []

    def log(self, crit, code, **fields):
        self.records.append((crit, code, fields))
        return True


def read(lines, folder: str, tag: str = "sherpa", scratch: Path = Path("/nonexistent")) -> tuple[Capture, Recorded]:
    got = Recorded()
    capture = Capture(tag, 1, stream=got, rules=rules(folder), folder=scratch, task="p")
    capture.feed("".join(line + "\n" for line in lines).encode("utf-8"), final=True)
    return capture, got


def said(got: Recorded) -> set:
    return {("warn" if code == "tool.warning" else "error", fields["line"]) for _, code, fields in got.records
            if code in ("tool.warning", "tool.error")}


def test_sherpas_integration_gives_its_cross_section_and_phase_and_its_result_is_a_fact(scratch):
    capture, _ = read(["Starting the calculation at 07:46:25. Lean back and enjoy ... .",
                       "55556.2 pb +- ( 3784.12 pb = 6.81134 % ) 5000 ( 10944 -> 45.6 % )",
                       "full optimization:  ( 1s elapsed / 2m 14s left ) [07:46:26]",
                       "55063.4 pb +- ( 150.425 pb = 0.273185 % ) 487226 ( 1381641 -> 33.9 % )",
                       "2_2__j__j__j__j : 55063.4 pb +- ( 150.425 pb = 0.273185 % )  exp. eff: 0.25428 %",
                       "  Hard process: P+ (Hadron) + P (Photon)"], "sherpa", "sherpa:prepare", scratch)
    assert capture.progress.phase == "integrating" and capture.record.xsec == (55063.4, 150.425)
    assert len(capture.progress.reported["integration"]) == 2                    # each integration's line, as said
    assert capture.record.facts == ["2_2__j__j__j__j : 55063.4 pb +- ( 150.425 pb = 0.273185 % )  exp. eff: 0.25428 %",
                                    "Hard process: P+ (Hadron) + P (Photon)"]
    assert capture.record.reported()["facts"] == capture.record.facts
    assert capture.record.reported()["xsec_pb"] == [55063.4, 150.425]


def test_an_integrations_steps_are_read_whichever_way_their_error_is_given(scratch):
    capture, _ = read(["Starting the calculation at 07:46:25. Lean back and enjoy ... .",
                       "19808.1 pb +- ( 6575.51 pb <-> 3389.47 pb ) 22070 ( 37863 -> 58.7 % )",
                       "full optimization:  ( 2s elapsed / 47s left ) [14:20:53]"], "sherpa", "sherpa:prepare", scratch)
    assert capture.record.xsec == (19808.1, 6575.51) and len(capture.progress.reported["integration"]) == 1
    assert capture.progress.phase == "integrating" and "47s left" in capture.progress.last_line
    capture.feed(b"55063.4 pb +- ( 150.425 pb = 0.273185 % ) 487226 ( 1381641 -> 33.9 % )\n", final=True)
    assert capture.record.xsec == (55063.4, 150.425)


def test_sherpas_reasons_are_quoted_and_its_frequency_counts_kept(scratch):
    capture, got = read(["Error in initialising ISR (P+ -> e+) Ignoring process.", "No hard process found",
                         "Error messages from 'ShiftMassesDIS' exceeded frequency limit: 340/20",
                         "Error: Sherpa ended without its Results: it set up no process (its reason is in the lines above)"],
                        "sherpa", scratch=scratch)
    assert capture.progress.reported["reason"] == ["Error in initialising ISR (P+ -> e+) Ignoring process.",
                                                   "No hard process found"]
    assert capture.record.stats == {"ShiftMassesDIS": 340}
    assert ("error", "No hard process found") in said(got)
    assert ("warn", "Error messages from 'ShiftMassesDIS' exceeded frequency limit: 340/20") in said(got)


def test_pythias_error_statistics_are_a_counts_table_and_its_errors_reasons(scratch):
    capture, got = read([" *-------  PYTHIA Error and Warning Messages Statistics  ------------------*",
                         " |  times   message                                                     |",
                         " | 486209   Abort from Pythia::next: parton+hadronLevel failed; giving up    |",
                         " | 51243763   Error in BeamRemnants::setKinematics: kinematics construction failed",
                         " |  40738   Warning in HadronWidths::pickMasses: angular momentum not used   |",
                         " PYTHIA Abort from Pythia::init: all processes have vanishing cross sections",
                         " | q g -> q gamma (udscb)                      201    1.234e-06     |"], "pythia", "pythia", scratch)
    assert capture.record.stats == {"Abort from Pythia::next: parton+hadronLevel failed; giving up": 486209,
                                    "Error in BeamRemnants::setKinematics: kinematics construction failed": 51243763,
                                    "Warning in HadronWidths::pickMasses: angular momentum not used": 40738}
    assert capture.progress.reported["reason"] == ["PYTHIA Abort from Pythia::init: all processes have vanishing cross sections"]
    assert capture.record.facts == ["| q g -> q gamma (udscb)                      201    1.234e-06     |"]
    assert not [line for level, line in said(got) if level == "warn"]                 # counted, not said


def test_a_folders_rules_read_its_output_whatever_its_status(scratch):
    p = session_plan.build_plans(RunRequest(config="Demo/jets"), "single")
    pythia = p.every[0].rendered["pythia"]
    assert pythia.status == "standard" and pythia.filters == rules("pythia")
    assert {"exits", "card", "quote"} <= set(tools_folders.folders()["pythia"].spec["diagnose"])


@pytest.fixture
def trees(scratch, monkeypatch):
    for var, name in (("HEIMDALL_RECORDS", "records"), ("HEIMDALL_CACHE", "cache"), ("HEIMDALL_RESULTS", "results")):
        monkeypatch.setenv(var, str(scratch / name))
    return scratch


LOUD = """#!/bin/bash
for a in "$@"; do case "$a" in *diagnose.cmnd) echo "loud now"
    echo " PYTHIA Abort from Pythia::init: all processes have vanishing cross sections"; exit 1;; esac; done
echo "Print:quiet = on"; echo " PYTHIA Error in quietness: nothing said"; exit 3
"""
LOUD_TOML = """[tool]
category    = "custom"
config_file = true
status      = "filters"

[card]
style = "none"

[command]
argv = ["{exe}", "{config}", "{arguments}"]

[diagnose]
exits = [3]
card  = ["Print:quiet = off"]
ext   = "cmnd"
quote = "PYTHIA (?:Error|Abort)"
"""
LOUD_FILTERS = """[[rule]]
match = "^ PYTHIA Error"
emit  = "reason"
level = "error"
"""


def test_a_failure_quotes_its_reason_and_diagnose_asks_the_tool_again(scratch):
    """Today's case through `execute.run_point`, by the new staff (round 65 P10d5): the try's message quotes the
    tool's reason, then what it said when asked again; its diagnose log is kept, its scratch output gone."""
    from work_stub import Work
    from core.watcher import record as recorded
    w = Work(scratch)
    folder = w.root / "tools" / "loud"
    folder.mkdir(parents=True)
    (folder / "tool.toml").write_text(LOUD_TOML, encoding="utf-8")
    (folder / "filters.toml").write_text(LOUD_FILTERS, encoding="utf-8")
    (w.root / "loud.sh").write_text(LOUD, encoding="utf-8")
    (w.root / "loud.sh").chmod(0o755)
    errand = w.root / "configs" / "P" / "c.toml"
    errand.write_text(errand.read_text(encoding="utf-8").replace('uses        = "exec"\nexecutable  = "' + str(w.tool) + '"',
                                                                 'uses        = "loud"\nexecutable  = "' + str(w.root / "loud.sh") + '"', 1),
                      encoding="utf-8")
    done = w.heimdall("run", "P/c", "--stages", "points", "--points", "a", "--wait")
    assert done.returncode != 0, done.stdout + done.stderr
    record = w.root / "records" / "P" / "c" / "01_three"
    (attempt,) = recorded.attempts(record, "a")
    assert attempt["message"] == ("make exited with exit code 3: PYTHIA Error in quietness: nothing said; asked again: "
                                  "PYTHIA Abort from Pythia::init: all processes have vanishing cross sections"), attempt
    (log,) = (record / "logs").rglob("make.diagnose.log")
    assert "loud now" in log.read_text(encoding="utf-8").splitlines()
    assert not list((record / "points").rglob("diagnose"))                    # its scratch output is gone


def test_diagnose_runs_its_program_in_place_of_the_executable(trees):
    p = session_plan.build_plans(RunRequest(config="Demo/jets"), "single")
    plan = p.every[0]
    step = plan.rendered["pythia"]
    script = 'for last; do :; done; echo "said: $(basename {exe}) $# $(cat "$last")"'
    folder = replace(step.folder, spec={**step.folder.spec, "diagnose": {
        "exits": [3], "card": ["x = 1"], "ext": "cmnd", "quote": "^said", "program": ["/bin/bash", "-c", script, "it"]}})
    step = replace(step, folder=folder, argv=["/no/such/exe", "out.hepmc", "card.cmnd"], outputs=[])
    plan.out.mkdir(parents=True, exist_ok=True)
    logs = trees / "logs"
    assert execute.diagnose(plan, step, 3, logs) == f"said: {step.exe.name} 3 x = 1"      # its arguments, then the card
    assert execute.diagnose(plan, step, 1, logs) == ""                                     # an exit it does not name
    assert (logs / f"{step.tag}.diagnose.log").is_file()
