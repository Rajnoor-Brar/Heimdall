"""App_Pythia as a process (doc:tools-pythia): what it refuses, the sidecar, codecs.

These run the real program on a small hard-QCD card: about a second each.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

from support import apps  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
APP = apps() / "App_Pythia.exe"

CARD = """\
Beams:eCM = 13000.
HardQCD:all = on
PhaseSpace:pTHatMin = 50.
Main:numberOfEvents = 40
Next:numberCount = 0
Random:setSeed = on
Random:seed = 4711
"""

pytestmark = pytest.mark.skipif(not APP.exists(), reason="$HEIMDALL_APPS/App_Pythia.exe not built (heimdall build --framework)")


def run(*args, cwd: Path) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env.pop("HEIMDALL_STATUS_FD", None)
    return subprocess.run([str(APP), *map(str, args)], cwd=cwd, env=env, capture_output=True,
                          text=True, encoding="utf-8", timeout=300)


@pytest.fixture
def card(scratch: Path) -> Path:
    path = scratch / "qcd.cmnd"
    path.write_text(CARD, encoding="utf-8")
    return path


def test_the_sidecar_says_what_was_written(scratch, card):
    result = run("events.hepmc", card, cwd=scratch)
    assert result.returncode == 0, result.stderr
    side = json.loads((scratch / "events.hepmc.json").read_text(encoding="utf-8"))
    assert set(side) >= {"requested", "attempted", "accepted", "written", "sigma_pb", "sigma_err_pb",
                         "sum_w", "threads", "seeds", "random_seed", "outputs", "cards", "stopped"}
    assert side["requested"] == 40 and side["written"] == side["accepted"] <= 40
    assert side["sigma_pb"] > 0 and side["stopped"] is False and side["random_seed"] == 4711
    events = (scratch / "events.hepmc").read_text(encoding="utf-8")
    assert events.count("\nE ") == side["written"]


def parentless(path: Path) -> list[str]:
    """The particle lines whose production vertex is the event's root ("P <id> 0 …"), the two beams aside, and the
    vertex lines with no incoming particle ("V <id> <status> [] …"), which HepMC's reader cannot take."""
    lines = path.read_text(encoding="utf-8").splitlines()
    roots = [line for line in lines if line.startswith("P ") and line.split()[2] == "0" and line.split()[-1] != "4"]
    return roots + [line for line in lines if line.startswith("V ") and line.split()[3] == "[]"]


def test_vincias_shared_daughters_keep_a_parent(scratch, card):
    """Vincia gives the middle daughter of a 2 → 3 branching both parents, and Pythia's converter then leaves another
    daughter with none: "not enough implicit vertices" in Rivet, and now and then a file it stops reading. Each is
    given a parent, every event is written, and the program says so."""
    (scratch / "vincia.cmnd").write_text("PartonShowers:model = 2\n", encoding="utf-8")
    result = run("events.hepmc", card, scratch / "vincia.cmnd", cwd=scratch)
    assert result.returncode == 0, result.stderr
    assert parentless(scratch / "events.hepmc") == []
    side = json.loads((scratch / "events.hepmc.json").read_text(encoding="utf-8"))
    assert 0 < side["repaired"] <= side["written"] and side["skipped"] == 0
    assert side["written"] == side["accepted"]
    assert f"notice: repaired {side['repaired']} of {side['written']} events" in result.stderr


def test_a_shower_that_needs_no_repair_says_nothing(scratch, card):
    result = run("events.hepmc", card, cwd=scratch)
    assert result.returncode == 0, result.stderr
    side = json.loads((scratch / "events.hepmc.json").read_text(encoding="utf-8"))
    assert side["repaired"] == 0 and side["skipped"] == 0
    assert parentless(scratch / "events.hepmc") == []
    assert "repaired" not in result.stderr.replace('"repaired"', "") and "skipped" not in result.stderr.replace('"skipped"', "")


def test_events_pythia_gave_up_on_are_said(scratch, card):
    """L5: a failed event never reaches the output; how many is said, not only left to the sidecar. A resolved photon
    from a lepton under Vincia fails every time."""
    (scratch / "resolved.cmnd").write_text(
        "PartonShowers:model = 2\nBeams:frameType = 2\nBeams:idA = -11\nBeams:idB = 2212\nBeams:eA = 27.5\n"
        "Beams:eB = 920.\nPDF:beamA2gamma = on\nPhoton:ProcessType = 1\nPhaseSpace:pTHatMin = 13.\n"
        "PartonLevel:MPI = off\n", encoding="utf-8")
    result = run("events.hepmc", card, scratch / "resolved.cmnd", cwd=scratch)
    side = json.loads((scratch / "events.hepmc.json").read_text(encoding="utf-8"))
    lost = side["attempted"] - side["accepted"]
    assert lost > 0
    assert f"warn: Pythia gave up on {lost} of {side['attempted']} events" in result.stderr


def test_seeds_must_be_one_per_thread(scratch, card):
    result = run("--threads", 2, "--seeds", "5", "e.hepmc", card, cwd=scratch)
    assert result.returncode == 1
    assert "needs one per thread" in result.stderr
    assert not (scratch / "e.hepmc").exists()


def test_seeds_must_be_in_pythias_range(scratch, card):
    result = run("--threads", 1, "--seeds", "900000001", "e.hepmc", card, cwd=scratch)
    assert result.returncode == 1 and "outside Pythia's range" in result.stderr


def test_a_rejected_setting_writes_nothing(scratch, card):
    bad = scratch / "bad.cmnd"
    bad.write_text("NoSuch:setting = 3\n", encoding="utf-8")
    result = run("e.hepmc", card, bad, cwd=scratch)
    assert result.returncode == 1 and not (scratch / "e.hepmc").exists()


def test_usage_errors_exit_2(scratch):
    assert run("--bogus", "x", cwd=scratch).returncode == 2
    assert run("only-one-arg", cwd=scratch).returncode == 2


@pytest.mark.parametrize(("name", "magic"), [("e.hepmc.gz", b"\x1f\x8b"), ("e.hepmc.zst", b"\x28\xb5\x2f\xfd")])
def test_the_suffix_picks_the_codec(scratch, card, name, magic):
    result = run(name, card, cwd=scratch)
    assert result.returncode == 0, result.stderr
    assert (scratch / name).read_bytes()[:len(magic)] == magic


def events_of(path: Path) -> dict[int, list[str]]:
    """Each event's lines by its number, without its σ line."""
    events: dict[int, list[str]] = {}
    current = None
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("E "):
            current = int(line.split()[1])
            events[current] = [line]
        elif line.startswith("HepMC::"):
            current = None
        elif current is not None and " GenCrossSection " not in line:
            events[current].append(line)
    return events


def test_fan_out_writes_the_same_events_everywhere(scratch, card):
    """V16: every output gets every event. Not byte for byte: callbacks run in parallel and each output
    has its own writer (V31), so two outputs may take the same events in another order, and each
    output's last event carries the latest σ (L28)."""
    result = run("a.hepmc,b.hepmc", card, cwd=scratch)
    assert result.returncode == 0, result.stderr
    a, b = events_of(scratch / "a.hepmc"), events_of(scratch / "b.hepmc")
    assert a and a == b


def event_numbers(path: Path) -> list[int]:
    return [int(line.split()[1]) for line in path.read_text(encoding="utf-8").splitlines() if line.startswith("E ")]


def test_a_deal_group_splits_the_events_and_counts_each_share(scratch, card):
    """V31: `a+b,c`: every event goes to one of a and b, and to c. The sidecar counts each output, and
    the events are numbered once across the threads, from 0."""
    (scratch / "more.cmnd").write_text("Main:numberOfEvents = 400\n", encoding="utf-8")
    result = run("--threads", 4, "--seeds", "11,12,13,14", "a.hepmc+b.hepmc,c.hepmc", card, scratch / "more.cmnd",
                 cwd=scratch)
    assert result.returncode == 0, result.stderr
    side = json.loads((scratch / "a.hepmc.json").read_text(encoding="utf-8"))
    counts = side["written_per_output"]
    assert counts["a.hepmc"] + counts["b.hepmc"] == side["written"] == counts["c.hepmc"]
    assert counts["a.hepmc"] > 0 and counts["b.hepmc"] > 0
    a, b, c = (event_numbers(scratch / f"{n}.hepmc") for n in "abc")
    assert (len(a), len(b)) == (counts["a.hepmc"], counts["b.hepmc"])
    assert not set(a) & set(b) and sorted(a + b) == sorted(c) == list(range(side["written"]))
    assert side["outputs"] == ["a.hepmc", "b.hepmc", "c.hepmc"]


def last_sigma(path: Path) -> str:
    return [line for line in path.read_text(encoding="utf-8").splitlines() if " GenCrossSection " in line][-1]


def test_every_output_ends_on_the_same_sigma(scratch, card):
    """L2 per output (L28): a CLI Rivet takes σ from the last event it reads, so every member of a deal
    group, and every copy output, ends on the σ of the last event stamped, not on an older running one."""
    (scratch / "more.cmnd").write_text("Main:numberOfEvents = 400\n", encoding="utf-8")
    result = run("--threads", 4, "--seeds", "11,12,13,14", "a.hepmc+b.hepmc+d.hepmc,c.hepmc", card,
                 scratch / "more.cmnd", cwd=scratch)
    assert result.returncode == 0, result.stderr
    ends = {n: last_sigma(scratch / f"{n}.hepmc") for n in "abcd"}
    assert len(set(ends.values())) == 1, ends


def test_a_failed_init_is_asked_again_and_pythias_own_reason_quoted(scratch, monkeypatch):
    """[diagnose] (V203): App_Pythia exits 3 saying only that init failed (PythiaParallel keeps its instances'
    messages); the folder's diagnose.py reads the same cards into one plain Pythia, which says why."""
    from core.tools.request import RunRequest
    from dataclasses import replace
    from core.execution import point as execute
    from core.tools import planning as session_plan
    for var, name in (("HEIMDALL_RECORDS", "records"), ("HEIMDALL_CACHE", "cache"), ("HEIMDALL_RESULTS", "results")):
        monkeypatch.setenv(var, str(scratch / name))
    bad = scratch / "bad.cmnd"
    bad.write_text("Beams:eCM = 100.\nHardQCD:all = on\nPhaseSpace:pTHatMin = 60.\n", encoding="utf-8")
    events = scratch / "events.hepmc"
    done = run("--threads", 1, "--events", 10, events, bad, cwd=scratch)
    assert done.returncode == 3 and "vanishing" not in done.stdout + done.stderr
    p = session_plan.build_plans(RunRequest(config="Demo/jets"), "single")
    plan = p.every[0]
    step = replace(plan.rendered["pythia"], argv=[str(APP), "--threads", "1", str(events), str(bad)], outputs=[])
    plan.out.mkdir(parents=True, exist_ok=True)
    logs = scratch / "logs"
    logs.mkdir()
    said = execute.diagnose(plan, step, done.returncode, logs)
    assert said.startswith("PYTHIA Error in ProcessLevel::init: all processes have vanishing cross sections")
    log = (logs / f"{step.tag}.diagnose.log").read_text(encoding="utf-8")
    assert log.startswith(f"# tag {step.tag} (asked again: [diagnose]) · exit 3") and not events.exists()
