"""The points library's layout, index, links and lock (points-library P3): a Run's points/<name> links into
records/<A>/library/<key16>, so every reader keeps its paths, and one entry serves the Runs that link it."""

from __future__ import annotations

import io
import json
import os

import pytest


from core.primitives import fileio
from core.tools import library, record
from core.primitives.errors import HeimdallError
from core.primitives.paths import records_root, results_root

from helpers import finished, planned, trees  # noqa: F401  (the fixture)


def pooled(name="Demo/jets", key="pdf"):
    """A configuration's plans with each generation point given its library key, as phase 4's planning does."""
    p = planned(name, key)
    for plan in p.every:
        plan.library = library.key(plan)
    return p


def test_a_library_point_links_relatively_into_the_assignments_library(trees):
    p = pooled()
    plan = p.every[0]
    assert library.link(plan) is True and library.link(plan) is False       # again: nothing to do
    link = plan.folders.points / plan.point.name
    assert link.is_symlink() and os.readlink(link) == f"../../../library/{plan.library[:16]}"
    assert link.resolve() == (records_root() / "Demo" / "library" / plan.library[:16]).resolve()
    assert os.readlink(plan.res) == f"../../../library/{plan.library[:16]}"
    assert plan.res.resolve() == (results_root() / "Demo" / "library" / plan.library[:16]).resolve()
    assert plan.folders.library_records == records_root() / "Demo" / "library"


def test_a_point_complete_through_its_link_is_complete_for_every_run_with_its_key(trees):
    first = pooled().every[0]
    library.link(first)
    assert not record.is_complete(first)
    finished(first)                                                   # writes through the links
    fileio.write_atomic(record.complete_marker(first), record.marker_text(first) + "\n")
    assert (first.folders.library_entry(first.library) / ".complete").read_text(encoding="utf-8").strip() == first.library
    assert record.is_complete(first) and record.recorded_identity(first) == first.identity
    other = pooled("Demo/jets", "pdf").every[0]                      # another Run's plan of the same point
    other.identity = "0" * 64                                         # … with another name's identity
    assert record.is_complete(other)                                  # the key is what the entry is complete for
    other.library = "f" * 64
    assert not record.is_complete(other)                              # another key: not


def test_a_name_that_changed_physics_is_relinked_and_a_folder_of_the_runs_own_is_refused(trees):
    p = pooled()
    plan = p.every[0]
    library.link(plan)
    old = plan.library
    plan.library = "a" * 64
    assert library.link(plan) is True and os.readlink(plan.folders.points / plan.point.name).endswith("a" * 16)
    assert (records_root() / "Demo" / "library" / old[:16]).is_dir()      # the old entry stays
    mine = p.every[1]
    (mine.folders.points / mine.point.name).mkdir(parents=True)
    (mine.folders.points / mine.point.name / "provenance.json").write_text("{}", encoding="utf-8")
    with pytest.raises(HeimdallError, match="folder of this Run's own"):
        library.link(mine)
    empty = p.every[2]
    (empty.folders.points / empty.point.name).mkdir(parents=True)
    assert library.link(empty) is True                          # an empty one is replaced


def test_one_lock_serves_every_run_of_an_entry(trees):
    plan = pooled().every[0]
    other = pooled().every[0]
    assert record.lock_file(plan) == plan.folders.library_entry(plan.library) / ".lock" != plan.out / ".lock"
    lock, second = record.PointLock(plan), record.PointLock(other)
    assert lock.acquire() and not second.acquire()
    assert record.holder(other) is not None
    lock.release()
    assert second.acquire()
    second.release()


def test_the_index_folds_its_lines_and_passes_over_a_cut_one(trees):
    p = pooled()
    plan, errand = p.every[0], p.errand
    library.note(plan, errand, "created")
    library.note(plan, errand, "used")
    path = library.index_file("Demo")
    path.write_text(path.read_text(encoding="utf-8") + '{"kind": "used", "key"\n', encoding="utf-8")      # a write cut short
    library.note(plan, errand, "rerun")
    entry = library.entries("Demo")[plan.library]
    assert entry["first_run"] == entry["runs"][0] == str(plan.folders.record.relative_to(records_root()))
    assert entry["events"] == plan.events and entry["seed"] == plan.seed and entry["reruns"] == 1
    assert entry["coordinates"]["pdf"] == plan.point.name and set(entry["coordinates"]) >= {"pdf"}
    assert len(library.entries("Demo")) == 1 and library.entries("Nowhere") == {}


def test_a_newer_heimdalls_index_lines_are_folded_and_said_once(trees):
    p = pooled()
    plan, errand = p.every[0], p.errand
    library.note(plan, errand, "created")
    assert library.INDEX_VERSION == 1
    library.append("Demo", {"kind": "used", "key": plan.library, "run": "Demo/x/01_y", "v": 2})
    library.append("Demo", {"kind": "used", "key": plan.library, "run": "Demo/x/02_y", "v": 2})
    assert library.entries("Demo")[plan.library]["runs"][1:] == ["Demo/x/01_y", "Demo/x/02_y"]
    said = "(a newer Heimdall's lines: shown as far as they are understood)"
    assert library.list_lines("Demo").count(said) == 1
    assert said not in library.list_lines("Nowhere")


def test_the_manifest_names_the_library_and_its_key_is_the_identity_it_holds(trees):
    p = pooled()
    plan = p.every[0]
    library.link(plan)
    finished(plan)
    fileio.write_atomic(record.complete_marker(plan), record.marker_text(plan) + "\n")
    made = record.points_manifest([plan], p.errand, p.configuration)
    entry = made["points"][0]
    assert entry["library"] == plan.library[:16] and entry["identity"] == plan.library and entry["complete"] is True
    unlinked = planned("Demo/jets", "pdf", ["errand.library=false"]).every[1]   # [0]'s folder is a link now: a library point
    assert "library" not in record.points_manifest([unlinked], p.errand, p.configuration)["points"][0]


# ── library = true | "fill_only" | "existing_only" ─────────────────────────────────────────────────────────────────────

import re
from pathlib import Path

from core.primitives import paths


class Said:
    def __init__(self):
        self.lines = []

    def say(self, text):
        self.lines.append(text)


@pytest.fixture
def lib_configs(trees):
    """Demo/lib_a and Demo/lib_b: Demo/jets with `library = true`, the second under other names (errand, pdf tags)."""
    configs = Path(paths.configs_root()) / "Demo"
    text = (configs / "jets.toml").read_text(encoding="utf-8")
    first = re.sub(r'^name\s*=\s*"jets"', 'name = "lib_a"\nlibrary = true', text, count=1, flags=re.M)
    second = re.sub(r'^name\s*=\s*"jets"', 'name = "lib_b"\nlibrary = true', text, count=1, flags=re.M)
    for tag in ("MSTW08lo", "NNPDF23lo", "NNPDF23nlo", "PDF4LHC21"):
        second = second.replace(f'tag = "{tag}"', f'tag = "x_{tag}"').replace(f'fixed  = "{tag}"', f'fixed  = "x_{tag}"')
    (configs / "lib_a.toml").write_text(first, encoding="utf-8")
    (configs / "lib_b.toml").write_text(second, encoding="utf-8")
    (configs / "plain_a.toml").write_text(first.replace("name = \"lib_a\"\nlibrary = true", 'name = "plain_a"\nlibrary = false'),
                                         encoding="utf-8")
    (configs / "plain_b.toml").write_text(second.replace("name = \"lib_b\"\nlibrary = true", 'name = "plain_b"\nlibrary = false'),
                                         encoding="utf-8")
    yield
    for name in ("lib_a", "lib_b", "plain_a", "plain_b"):
        (configs / f"{name}.toml").unlink(missing_ok=True)


def test_the_setting_is_true_false_or_only(lib_configs):
    from core.errand import config
    assert config.load("Demo/lib_a").pick("pdf").library is True
    assert config.load("Demo/jets").pick("pdf").library is True            # the default
    assert config.load("Demo/plain_a").pick("pdf").library is False
    bad = Path(paths.configs_root()) / "Demo" / "lib_a.toml"
    bad.write_text(bad.read_text(encoding="utf-8").replace("library = true", 'library = "yes"'), encoding="utf-8")
    with pytest.raises(HeimdallError, match="library must be one of"):
        config.load("Demo/lib_a")
    bad.write_text(bad.read_text(encoding="utf-8").replace('library = "yes"', 'library = "only"'), encoding="utf-8")
    with pytest.raises(HeimdallError, match="library must be one of") as caught:    # the old word: an unknown choice
        config.load("Demo/lib_a")
    assert "fill_only" in str(caught.value)
    for word in ("fill_only", "existing_only"):
        bad.write_text(re.sub(r'library = "[a-z_]+"', f'library = "{word}"', bad.read_text(encoding="utf-8")), encoding="utf-8")
        assert config.load("Demo/lib_a").pick("pdf").library == word


def test_two_errands_plan_one_physics_as_one_library_point(lib_configs):
    a, b = planned("Demo/lib_a", "pdf"), planned("Demo/lib_b", "pdf")
    assert [p.library for p in a.every] == [p.library for p in b.every] and all(p.library for p in a.every)
    assert [p.point.name for p in b.every] == [f"x_{p.point.name}" for p in a.every]
    assert planned("Demo/plain_a", "pdf").every[0].library == ""


def test_a_point_the_first_errand_made_is_complete_for_the_second_with_the_seed_it_had(lib_configs):
    first = planned("Demo/lib_a", "pdf").every[0]
    library.link(first)
    finished(first)                                                       # provenance seed 1
    fileio.write_atomic(record.complete_marker(first), record.marker_text(first) + "\n")
    second = planned("Demo/lib_b", "pdf")
    hit = second.every[0]
    assert record.is_complete(hit) and hit.seed == 1 and hit.seed_kept
    assert not any(record.is_complete(p) for p in second.every[1:])
    assert not (hit.folders.points / hit.point.name).exists()             # planning wrote nothing
    assert "from the library" not in "".join(record.why(hit))


def test_an_only_run_removes_its_links_and_never_an_entry(lib_configs):
    p = planned("Demo/lib_a", "pdf")
    for plan in p.every:
        library.link(plan)
    finished(p.every[0])
    library.unlink_run(p.every)
    for plan in p.every:
        assert not (plan.folders.points / plan.point.name).exists() and not plan.res.exists()
    assert not p.every[0].folders.points.exists()
    assert (p.every[0].folders.library_entry(p.every[0].library) / "provenance.json").is_file()      # the entry stays


# ── heimdall library (P5) ────────────────────────────────────────────────────────────────────────────



def own_run(name: str):
    """A Run of `name`'s pdf configuration as it leaves its own folders (no library): every point complete with its recorded
    identity, products and a points.json."""
    p = planned(name, "pdf")
    for plan in p.every:
        finished(plan)
        record.write_identity(plan)
        fileio.write_atomic(record.complete_marker(plan), plan.identity + "\n")
        (plan.res / "jets.yoda").write_text("BEGIN YODA_HISTO1D_V2 /A\nEND YODA_HISTO1D_V2\n", encoding="utf-8")
    fileio.write_atomic(p.every[0].folders.manifest, json.dumps(record.points_manifest(p.every, p.errand, p.configuration)))
    return p, str(p.every[0].folders.record.relative_to(records_root()))


def counts_of(events: list, name: str) -> tuple[int | None, int | None]:
    """A step's total as it started, and its last count."""
    started = [e["total"] for e in events if e["name"] == name and e["state"] == "started"]
    counted = [e["done"] for e in events if e["name"] == name and e["state"] == "counted"]
    return (started[0] if started else None), (counted[-1] if counted else None)


class Terminal(io.StringIO):
    """A stderr that is a terminal: what `progress.counted` writes to."""

    def isatty(self) -> bool:
        return True


EXISTING = ['errand.library="existing_only"']


def _two_in_the_library() -> list:
    """Demo/lib_a's first two points made into the library (linked, finished, their entries complete), no generator run."""
    made = planned("Demo/lib_a", "pdf").every[:2]
    for p in made:
        library.link(p)
        finished(p)
        fileio.write_atomic(record.complete_marker(p), record.marker_text(p) + "\n")
    return made


def test_existing_only_refuses_a_rerun_and_a_library_that_holds_none(lib_configs):
    with pytest.raises(HeimdallError, match="none of its .* is in the library") as caught:
        planned("Demo/lib_b", "pdf", EXISTING)
    assert caught.value.hint == "library = true runs them into the library"
    _two_in_the_library()
    from core.tools import planning as session_plan
    from core.tools.request import RunRequest
    with pytest.raises(HeimdallError, match="--rerun runs points again"):
        session_plan.build_plans(RunRequest(config="Demo/lib_b", overrides=tuple(EXISTING), rerun=True), "pdf")
