"""The points library through real runs (points-library P4): two Errands share a point, and the second
runs nothing; `--rerun` reruns it in its entry; a `library = "fill_only"` run keeps no points folders.

The test makes a small work dir of its own under its scratch folder, with Rivet's MC_JETS, so no fixture config is added.
"""

from __future__ import annotations

import json
import os
import subprocess
import tomllib
from pathlib import Path

import pytest

from support import HEIMDALL3 as HEIMDALL, REPO, apps, env

pytestmark = [pytest.mark.slow,
              pytest.mark.skipif(not (apps() / "App_Pythia.exe").exists(), reason="heimdall build --framework")]

TEMPLATE = """[errand]
assignment = "T"
name    = "{name}"
configuration = "one"
events  = 200
threads = 1
library = {library}
stages  = ["pre", "points", "combine", "post"]
chain   = [["pythia", "rivet"]]

[tools.pythia]
card   = "ep.cmnd"
output = "events.hepmc"

[tools.rivet]
input    = "pythia"
analyses = ["MC_JETS"]
output   = "jets.yoda"

[quantities.pdf]
points = [
  {{ tag = "{first}",  value = "MSTW2008lo68cl",                 label = "MSTW 2008 LO" }},
  {{ tag = "{second}", value = "LHAPDF6:NNPDF23_lo_as_0130_qed", label = "NNPDF 2.3 LO" }},
]

[cfgs.one]
points = "pdf"
"""


def run(work: Path, scratch: Path, name: str, *extra: str):
    return subprocess.run([str(HEIMDALL), "run", f"T/{name}", "--wait", *extra], cwd=work,
                          env={**env(scratch), "HEIMDALL_WORK": str(work)}, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=1800)


def attempts(path: Path) -> int:
    """How often a library entry ran: its index's created and rerun lines (an entry keeps no attempts.jsonl; its tries
    are its Runs' work.db's, G14 a). `path`: <library>/<entry>/attempts.jsonl, as today's tests named it."""
    index = path.parent.parent / "points.jsonl"
    lines = [json.loads(line) for line in index.read_text(encoding="utf-8").splitlines()] if index.is_file() else []
    return sum(1 for line in lines if line["key"][:16] == path.parent.name and line["kind"] in ("created", "rerun"))


def test_two_errands_share_a_point_and_the_second_runs_nothing(scratch):
    work = scratch / "Library"
    (work / "configs" / "T").mkdir(parents=True)
    (work / "heimdall.toml").write_text('[work]\nname = "Library"\n', encoding="utf-8")
    (work / "configs" / "T" / "ep.cmnd").write_bytes((REPO / "tests" / "fixtures" / "work" / "configs" / "Demo" / "ep.cmnd").read_bytes())
    for name, library, tags in (("first", "true", ("mstw", "nnpdf")), ("second", "true", ("old_mstw", "old_nnpdf")),
                                ("third", '"fill_only"', ("a", "b"))):
        (work / "configs" / "T" / f"{name}.toml").write_text(
            TEMPLATE.format(name=name, library=library, first=tags[0], second=tags[1]), encoding="utf-8")
    records, results = scratch / "records" / "T", scratch / "results" / "T"

    done = run(work, scratch, "first")
    assert done.returncode == 0, done.stdout[-2000:] + done.stderr[-2000:]
    entries = sorted(p.name for p in (records / "library").iterdir() if p.is_dir())
    assert len(entries) == 2
    link = records / "first" / "01_one" / "points" / "mstw"
    assert link.is_symlink() and link.resolve().parent == (records / "library").resolve()
    assert (results / "first" / "01_one" / "points" / "mstw").resolve().parent == (results / "library").resolve()
    assert (results / "first" / "01_one" / "points" / "mstw" / "jets.yoda").is_file()          # through the link
    assert all(attempts(records / "library" / e / "attempts.jsonl") == 1 for e in entries)
    given = records / "first" / "01_one" / "configs" / "mstw"                # what the Run was given: its own folder
    assert given.is_dir() and not given.is_symlink() and (given / "pythia.cmnd").is_file()
    assert tomllib.loads((given / "point.toml").read_text(encoding="utf-8"))["library"] in entries

    shared = run(work, scratch, "second")                                  # the same physics under other names
    assert shared.returncode == 0, shared.stdout[-2000:] + shared.stderr[-2000:]
    assert "2 point(s) come from the library, not run again" in shared.stdout
    assert sorted(p.name for p in (records / "library").iterdir() if p.is_dir()) == entries       # no new entry
    assert all(attempts(records / "library" / e / "attempts.jsonl") == 1 for e in entries)        # nothing ran
    for name in ("old_mstw", "old_nnpdf"):
        assert (records / "second" / "01_one" / "points" / name).resolve().parent == (records / "library").resolve()
    assert (results / "second" / "01_one" / "points" / "old_mstw" / "jets.yoda").is_file()
    index = [json.loads(line) for line in (records / "library" / "points.jsonl").read_text(encoding="utf-8").splitlines()]
    assert {line["kind"] for line in index} == {"created", "used"}

    plan = run(work, scratch, "second", "--rerun", "--plan")               # G8: the Runs a rerun changes, before it runs
    assert plan.returncode == 0, plan.stdout[-2000:] + plan.stderr[-2000:]
    assert "rerun pools: 2 library point(s) that other Runs link too, replaced for them as well:" in plan.stdout
    assert all(f"  {e}  linked by T/first/01_one" in plan.stdout for e in entries)
    assert "rerun pools" not in run(work, scratch, "second", "--plan").stdout
    again = run(work, scratch, "second", "--rerun")
    assert again.returncode == 0, again.stdout[-2000:] + again.stderr[-2000:]
    assert "--rerun replaces the library point" in again.stdout and "T/first/01_one" in again.stdout
    assert all(attempts(records / "library" / e / "attempts.jsonl") == 2 for e in entries)

    only = run(work, scratch, "third")                                     # "fill_only": the points are all in the library
    assert only.returncode == 0, only.stdout[-2000:] + only.stderr[-2000:]
    assert not [p for p in (records / "third" / "01_one" / "points").rglob("*") if p.is_file() or p.is_symlink()]  # G14 a: made, empty
    assert not (records / "third" / "01_one" / "points.json").exists()
    assert not (results / "third").exists() or not any((results / "third").rglob("points"))
    assert sorted(p.name for p in (records / "library").iterdir() if p.is_dir()) == entries


def test_a_run_made_without_the_library_runs_as_its_own_when_the_library_is_turned_on(scratch):
    import hashlib
    work = scratch / "Library"
    (work / "configs" / "T").mkdir(parents=True)
    (work / "heimdall.toml").write_text('[work]\nname = "Library"\n', encoding="utf-8")
    (work / "configs" / "T" / "ep.cmnd").write_bytes((REPO / "tests" / "fixtures" / "work" / "configs" / "Demo" / "ep.cmnd").read_bytes())
    config = work / "configs" / "T" / "own.toml"
    config.write_text(TEMPLATE.format(name="own", library="false", first="mstw", second="nnpdf"), encoding="utf-8")
    records, results = scratch / "records" / "T", scratch / "results" / "T"
    made = run(work, scratch, "own")
    assert made.returncode == 0, made.stdout[-2000:] + made.stderr[-2000:]

    def points():                                    # what the points made: everything under the Run's points/
        return {str(f): hashlib.sha256(f.read_bytes()).hexdigest() for root in (records, results)
                for f in sorted((root / "own" / "01_one" / "points").rglob("*")) if f.is_file()}
    before = points()
    config.write_text(TEMPLATE.format(name="own", library="true", first="mstw", second="nnpdf"), encoding="utf-8")
    line = "library: 2 point(s) of this Run are its own, not pooled: heimdall library adopt T/own/01_one pools them"
    plan = run(work, scratch, "own", "--plan")
    assert plan.returncode == 0 and plan.stdout.count(line) == 1, plan.stdout[-2000:] + plan.stderr[-2000:]
    again = run(work, scratch, "own")
    assert again.returncode == 0, again.stdout[-2000:] + again.stderr[-2000:]
    assert again.stdout.count(line) == 1
    assert points() == before                                              # nothing ran, nothing moved or rewritten
    assert not any(p.is_symlink() for p in (records / "own" / "01_one" / "points").iterdir())
    assert not (records / "library").exists() or not any(p.is_dir() for p in (records / "library").iterdir())


def test_a_swept_value_changed_inside_a_run_reruns_its_point_in_place_relinked_or_overwritten(scratch):
    work = scratch / "Library"
    (work / "configs" / "T").mkdir(parents=True)
    (work / "heimdall.toml").write_text('[work]\nname = "Library"\n', encoding="utf-8")
    (work / "configs" / "T" / "ep.cmnd").write_bytes((REPO / "tests" / "fixtures" / "work" / "configs" / "Demo" / "ep.cmnd").read_bytes())
    records = scratch / "records" / "T"
    for name, pooled in (("pooled", "true"), ("own", "false")):
        config = work / "configs" / "T" / f"{name}.toml"
        config.write_text(TEMPLATE.format(name=name, library=pooled, first="mstw", second="nnpdf"), encoding="utf-8")
        made = run(work, scratch, name)
        assert made.returncode == 0, made.stdout[-2000:] + made.stderr[-2000:]
        point = records / name / "01_one" / "points" / "mstw"
        before = os.readlink(point) if point.is_symlink() else (point / ".complete").read_text(encoding="utf-8")
        config.write_text(TEMPLATE.format(name=name, library=pooled, first="mstw", second="nnpdf")
                          .replace('value = "MSTW2008lo68cl"', 'value = "LHAPDF6:NNPDF23_nlo_as_0119_qed"'), encoding="utf-8")
        again = run(work, scratch, name)
        assert again.returncode == 0, again.stdout[-2000:] + again.stderr[-2000:]
        counts = "(1 relinked, 0 overwritten)" if pooled == "true" else "(0 relinked, 1 overwritten)"
        assert f"1 point(s) changed inside 01_one: run again in place {counts}" in again.stdout, again.stdout[-2000:]
        assert "01_one has this baseline" in again.stdout and not (records / name / "02_one").exists()
        if pooled == "true":
            assert os.readlink(point) != before and (point.parent / before).resolve().is_dir()   # relinked; the old entry kept
        else:
            assert (point / ".complete").read_text(encoding="utf-8") != before                   # overwritten
        assert "NNPDF23_nlo" in (records / name / "01_one" / "configs" / "mstw" / "pythia.cmnd").read_text(encoding="utf-8")


def test_existing_only_links_what_the_library_holds_and_runs_nothing(scratch):
    """`library = "existing_only"`: of four points, the two a `fill_only` run made are linked and drawn; the two the
    library lacks are recorded absent, "not in the library", and no generator starts."""
    work = scratch / "Library"
    (work / "configs" / "T").mkdir(parents=True)
    (work / "heimdall.toml").write_text('[work]\nname = "Library"\n', encoding="utf-8")
    (work / "configs" / "T" / "ep.cmnd").write_bytes((REPO / "tests" / "fixtures" / "work" / "configs" / "Demo" / "ep.cmnd").read_bytes())
    (work / "configs" / "T" / "fill.toml").write_text(
        TEMPLATE.format(name="fill", library='"fill_only"', first="mstw", second="nnpdf"), encoding="utf-8")
    four = (TEMPLATE.format(name="four", library='"existing_only"', first="a", second="b")
            .replace('stages  = ["pre", "points", "combine", "post"]', 'stages  = ["points", "plot"]')
            .replace("]\n\n[cfgs.one]", '  { tag = "c", value = "LHAPDF6:NNPDF23_nlo_as_0119_qed", label = "NNPDF 2.3 NLO" },\n'
                     '  { tag = "d", value = "LHAPDF6:PDF4LHC21_40", label = "PDF4LHC21" },\n]\n\n[cfgs.one]'))
    (work / "configs" / "T" / "four.toml").write_text(four, encoding="utf-8")
    records = scratch / "records" / "T"
    filled = run(work, scratch, "fill")
    assert filled.returncode == 0, filled.stdout[-2000:] + filled.stderr[-2000:]
    entries = sorted(p.name for p in (records / "library").iterdir() if p.is_dir())

    plan = run(work, scratch, "four", "--plan")
    assert plan.returncode == 0, plan.stdout[-2000:] + plan.stderr[-2000:]
    assert "library: 2 of 4 in the library; 2 not in it, not run" in plan.stdout
    linked = run(work, scratch, "four")
    assert linked.returncode == 0, linked.stdout[-2000:] + linked.stderr[-2000:]
    assert all(attempts(records / "library" / e / "attempts.jsonl") == 1 for e in entries)    # nothing generated
    assert sorted(p.name for p in (records / "library").iterdir() if p.is_dir()) == entries  # no entry made
    manifest = json.loads((records / "four" / "01_one" / "points.json").read_text(encoding="utf-8"))
    states = {p["name"]: (p["state"], p.get("cause")) for p in manifest["points"]}
    assert states == {"a": ("complete", None), "b": ("complete", None),
                      "c": ("absent", "not in the library"), "d": ("absent", "not in the library")}
    status = subprocess.run([str(HEIMDALL), "show", "T/four", "one", "--each"], cwd=work, env={**env(scratch), "HEIMDALL_WORK": str(work)},
                            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
    assert "2 complete, 2 absent" in status.stdout, status.stdout + status.stderr
    assert "not in the library" in status.stdout
