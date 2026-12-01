"""The points library's layout, index, links and lock (points-library P3): a Run's points/<name> links into
records/<A>/library/<key16>, so every reader keeps its paths, and one entry serves the Runs that link it."""

from __future__ import annotations

import dataclasses
import io
import json
import os
import sys

import pytest


from runner import cli, fileio, library, record, results, session
from runner import house_clean
from runner import house_status
from runner.errors import HeimdallError
from runner.paths import records_root, results_root

from test_lifecycle import finished, planned, trees  # noqa: F401  (the fixture)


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


def test_every_reader_passes_through_a_linked_point(trees):
    p = pooled()
    plan = p.every[0]
    library.link(plan)
    finished(plan)
    fileio.write_atomic(record.complete_marker(plan), record.marker_text(plan) + "\n")
    (plan.res / "x.yoda").write_text("BEGIN YODA_HISTO1D_V2 /A\nEND YODA_HISTO1D_V2\n", encoding="utf-8")
    manifest = record.points_manifest(p.every, p.errand, p.configuration)
    fileio.write_atomic(p.every[0].folders.manifest, json.dumps(manifest))
    assert house_status.status([p], {})[0].endswith(f"1 complete, {len(p.every) - 1} to run")         # status
    shown = house_status.show_data(plan.folders.record, plan.point.name)                              # show
    assert shown["state"] == "complete" and shown["products"] == ["jets.root", "jets.yoda"]
    assert house_status.point_log(plan.folders.record, plan.point.name)[0].startswith(f"{plan.point.name}:")          # log
    loaded = {pt.name: pt for pt in results.load("Demo/jets", "pdf")}[plan.point.name]         # results.load
    assert loaded.complete and loaded.identity == plan.library
    from runner import plot_data
    members = {m.point.name: m for m in plot_data.recorded(p.errand, p.configuration)}               # plot_data.recorded
    assert members[plan.point.name].recorded == members[plan.point.name].identity == plan.library


def test_a_page_document_of_a_planned_library_point_reads_back_complete(trees):
    from runner import plotdoc
    p = pooled()
    plan = p.every[0]
    library.link(plan)
    finished(plan)
    fileio.write_atomic(record.complete_marker(plan), record.marker_text(plan) + "\n")
    (plan.res / "x.yoda").write_text("BEGIN YODA_HISTO1D_V2 /A\nEND YODA_HISTO1D_V2\n", encoding="utf-8")
    plan.interfaces = {}
    entry = plotdoc._member(plan)
    assert entry["identity"] == plan.library


# ── library = true | "fill_only" | "existing_only" ─────────────────────────────────────────────────────────────────────

import re
from pathlib import Path

from runner import paths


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
    from runner import config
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


def test_a_run_links_its_pooled_points_notes_the_library_and_names_who_a_rerun_replaces(lib_configs):
    first = planned("Demo/lib_a", "pdf")
    a = first.every[0]
    library.link(a)
    finished(a)
    fileio.write_atomic(record.complete_marker(a), record.marker_text(a) + "\n")
    library.note(a, first.errand, "created")
    second = planned("Demo/lib_b", "pdf")
    said = Said()
    session.pool_points(second.every, second.errand, False, said)
    hit = second.every[0]
    assert (hit.folders.points / hit.point.name).is_symlink() and hit.res.is_symlink()
    assert said.lines == [f"   note: 1 point(s) come from the library, not run again (first made by "
                           f"{a.folders.record.relative_to(records_root())})"]
    assert second.every[1].folders.points.joinpath(second.every[1].point.name).is_symlink()            # a miss is linked too
    entry = library.entries("Demo")[hit.library]
    assert entry["runs"] == [str(a.folders.record.relative_to(records_root())), str(hit.folders.record.relative_to(records_root()))]
    said = Said()
    session.pool_points(second.every, second.errand, True, said)
    assert said.lines == [f"   note: --rerun replaces the library point {hit.point.name} for every Run that links it: "
                          f"{a.folders.record.relative_to(records_root())}"]


def test_plan_and_why_say_what_the_library_gives(lib_configs, capsys):
    a = planned("Demo/lib_a", "pdf").every[0]
    library.link(a)
    finished(a)
    fileio.write_atomic(record.complete_marker(a), record.marker_text(a) + "\n")
    library.note(a, planned("Demo/lib_a", "pdf").errand, "created")
    assert cli.main(["run", "Demo/lib_b", "pdf", "--why"]) == 0
    assert f"x_{a.point.name}   from the library (first by {a.folders.record.relative_to(records_root())})" in capsys.readouterr().out
    assert cli.main(["run", "Demo/lib_b", "pdf", "--plan"]) == 0
    assert f"complete; library {a.library[:16]}, first by" in capsys.readouterr().out


def test_rerun_plan_names_the_other_runs_a_pooled_point_is_replaced_for(lib_configs, capsys):
    first = planned("Demo/lib_a", "pdf")
    a = first.every[0]
    library.link(a)
    finished(a)
    fileio.write_atomic(record.complete_marker(a), record.marker_text(a) + "\n")
    library.note(a, first.errand, "created")
    run_a = a.folders.record.relative_to(records_root())
    assert cli.main(["run", "Demo/lib_b", "pdf", "--rerun", "--plan"]) == 0
    out = capsys.readouterr().out
    assert ("rerun pools: 1 library point(s) that other Runs link too, replaced for them as well:\n"
            f"  {a.library[:16]}  linked by {run_a}\n") in out
    assert cli.main(["run", "Demo/lib_b", "pdf", "--plan"]) == 0
    assert "rerun pools" not in capsys.readouterr().out
    assert cli.main(["run", "Demo/lib_a", "pdf", "--rerun", "--plan"]) == 0          # its own Run is no other
    assert "rerun pools" not in capsys.readouterr().out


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


def test_clean_removes_a_runs_link_into_the_library_and_never_the_entry(lib_configs):
    p = planned("Demo/lib_a", "pdf")
    plan = p.every[0]
    library.link(plan)
    finished(plan)
    gone = p.every[1]
    library.link(gone)
    library.link(plan)
    # a Run that no longer plans its second point: its link is a target of `clean --records`, its entry is not
    narrower = dataclasses.replace(p, every=[plan], plans=[plan])
    outs, _ = house_clean.clean_targets([narrower], False, records=True)
    link = gone.folders.points / gone.point.name
    assert link in outs and plan.folders.points / plan.point.name not in outs
    house_clean.remove(outs)
    assert not link.exists() and not link.is_symlink()
    assert gone.folders.library_entry(gone.library).is_dir() and (plan.folders.library_entry(plan.library) / "provenance.json").is_file()


# ── heimdall library (P5) ────────────────────────────────────────────────────────────────────────────

import shutil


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


def test_adopt_says_what_it_would_do_and_changes_nothing_without_yes(lib_configs, capsys):
    p, run = own_run("Demo/plain_a")
    assert cli.main(["library", "adopt", run]) == 0
    out = capsys.readouterr().out
    assert out.count("would move") == 4 and "a dry run: --yes makes these moves" in out
    assert not (p.every[0].folders.points / p.every[0].point.name).is_symlink() and not (records_root() / "Demo" / "library").exists()


def test_adopt_files_a_runs_complete_points_under_the_key_a_plan_gives_and_links_them_back(lib_configs, capsys):
    p, run = own_run("Demo/plain_a")
    assert cli.main(["library", "adopt", run, "--yes"]) == 0
    assert capsys.readouterr().out.count("move ") == 4
    for plan in p.every:
        key = library.key(plan)                           # the key a library plan of it has
        link = plan.folders.points / plan.point.name
        assert link.is_symlink() and (records_root() / "Demo" / "library" / key[:16] / ".complete").read_text(encoding="utf-8").strip() == key
        assert (plan.res / "jets.yoda").is_file() and (results_root() / "Demo" / "library" / key[:16] / "jets.yoda").is_file()
    manifest = json.loads(p.every[0].folders.manifest.read_text(encoding="utf-8"))
    assert [e["library"] for e in manifest["points"]] == [library.key(q)[:16] for q in p.every]
    again = planned("Demo/lib_a", "pdf")                           # the same physics, planned as a library point now
    assert all(record.is_complete(q) for q in again.every)
    assert cli.main(["library", "adopt", run, "--yes"]) == 0
    assert capsys.readouterr().out.count("already in the library") == 4
    entries = library.entries("Demo")
    assert len(entries) == 4 and all(e["first_run"] == run for e in entries.values())
    assert {e["coordinates"]["pdf"] for e in entries.values()} == {q.point.name for q in p.every}


def test_adopt_writes_a_format_2_manifest_again_as_format_3_its_paths_through_the_links(lib_configs, capsys):
    p, run = own_run("Demo/plain_a")
    folders = p.every[0].folders
    old = json.loads(folders.manifest.read_text(encoding="utf-8"))         # as a format-2 run wrote it: absolute
    for entry, plan in zip(old["points"], p.every):
        entry.update(products={"jets.yoda": str(plan.res / "jets.yoda")}, results=str(plan.res), output=str(plan.out))
    folders.manifest.write_text(json.dumps({**old, "format": 2}), encoding="utf-8")
    assert cli.main(["library", "adopt", run, "--yes"]) == 0
    manifest = json.loads(folders.manifest.read_text(encoding="utf-8"))
    assert manifest["format"] == 3 and manifest["roots"]["results"] == str(folders.results)
    for entry, plan in zip(manifest["points"], p.every):
        yoda = record.manifest_path(folders.results, entry["products"]["jets.yoda"])
        assert entry["products"]["jets.yoda"] == f"points/{plan.point.name}/jets.yoda" and yoda.is_file()
        assert yoda.resolve().is_relative_to((results_root() / "Demo" / "library").resolve())


def test_an_adopted_run_stays_complete_for_its_own_config_that_does_not_pool(lib_configs, capsys):
    p, run = own_run("Demo/plain_a")
    assert cli.main(["library", "adopt", run, "--yes"]) == 0
    capsys.readouterr()
    mine = planned("Demo/plain_a", "pdf")                          # the Run's own config: no [errand].library
    assert str(mine.every[0].folders.record.relative_to(records_root())) == run   # the same Run, not a new number
    for plan in mine.every:
        assert plan.library == library.key(plan) and record.is_complete(plan)
        assert record.record_dir(plan) == plan.folders.library_entry(plan.library)  # a rerun writes the entry, not the link
    assert cli.main(["status", "Demo/plain_a", "pdf"]) == 0
    assert f"({run}): 4 complete" in capsys.readouterr().out


def test_a_second_runs_same_physics_is_linked_and_its_own_folders_kept_until_prune_duplicates(lib_configs, capsys):
    a, run_a = own_run("Demo/plain_a")
    b, run_b = own_run("Demo/plain_b")
    assert cli.main(["library", "adopt", run_a, "--yes"]) == 0
    assert cli.main(["library", "adopt", run_b, "--yes"]) == 0
    assert capsys.readouterr().out.count("its own folders kept as") == 4
    first = b.every[0]
    assert (first.folders.points / first.point.name).is_symlink()
    assert (first.folders.points / f"{first.point.name}.adopted-duplicate" / "provenance.json").is_file()
    assert (first.folders.results / "points" / f"{first.point.name}.adopted-duplicate" / "jets.yoda").is_file()
    assert len(list((records_root() / "Demo" / "library").glob("*/"))) == 4
    assert cli.main(["library", "list"]) == 0
    out = capsys.readouterr().out
    assert "Demo: 4 library point(s)" in out and f"linked by 2 Run(s): {run_a}, {run_b}" in out
    assert cli.main(["library", "list", "--json"]) == 0
    rows = __import__("json").loads(capsys.readouterr().out)
    assert len(rows) == 4 and all(set(r) == {k for k, _ in library.LIST_COLUMNS} for r in rows)
    assert all(r["linked_by"] == sorted([run_a, run_b]) and r["complete"] for r in rows)
    assert cli.main(["library", "verify"]) == 0 and "4 entries checked" in capsys.readouterr().out
    assert cli.main(["library", "prune"]) == 0 and "nothing to prune" in capsys.readouterr().out
    assert cli.main(["library", "prune", "--duplicates"]) == 0
    assert capsys.readouterr().out.count("would remove") == 8                                   # records and results, four each
    assert cli.main(["library", "prune", "--duplicates", "--yes"]) == 0
    assert not list((records_root() / "Demo").glob("*/*/points/*.adopted-duplicate"))


def test_prune_removes_what_no_run_links_and_verify_reports_what_is_wrong(lib_configs, capsys):
    p, run = own_run("Demo/plain_a")
    assert cli.main(["library", "adopt", run, "--yes"]) == 0
    capsys.readouterr()
    entry = records_root() / "Demo" / "library" / os.readlink(p.every[0].folders.points / p.every[0].point.name).split("/")[-1]
    (entry / ".complete").write_text("0" * 64 + "\n", encoding="utf-8")                          # broken, not the one gone
    link = p.every[1].folders.points / p.every[1].point.name
    shutil.rmtree(records_root() / "Demo" / "library" / os.readlink(link).split("/")[-1])                 # an entry gone
    assert cli.main(["library", "verify"]) == 1
    out = capsys.readouterr().out
    assert "not this entry's key" in out and "dangles" in out and "problem(s) in" in out
    for plan in p.every:                                           # the Run goes: its links, never the entries
        for gone in (plan.folders.points / plan.point.name, plan.res):
            gone.unlink()
    assert cli.main(["library", "prune"]) == 0
    out = capsys.readouterr().out
    assert out.count("would remove") == 3 and "a dry run: --yes removes them" in out
    assert len(list((records_root() / "Demo" / "library").glob("*/"))) == 3
    assert cli.main(["library", "prune", "--yes"]) == 0
    assert capsys.readouterr().out.count("removed Demo/library") == 3
    assert [d for d in (records_root() / "Demo" / "library").iterdir() if d.is_dir()] == []
    assert len(library.entries("Demo")) == 1                # the index forgets what prune removed; the one removed by hand stays


def test_adopt_leaves_what_is_not_complete(lib_configs, capsys):
    p, run = own_run("Demo/plain_a")
    (p.every[0].folders.points / p.every[0].point.name / ".complete").write_text("stale\n", encoding="utf-8")
    assert cli.main(["library", "adopt", run, "--yes"]) == 0
    out = capsys.readouterr().out
    assert f"{p.every[0].point.name}: left (its .complete is not the hash of its identity.json)" in out and out.count("move ") == 3
    assert cli.main(["library", "adopt", "Demo/plain_a"]) == 2
    assert "not a Run" in capsys.readouterr().err


def test_an_adopted_runs_plot_document_still_draws_every_point_and_a_changed_one_reads_stale(lib_configs, capsys):
    from runner import plot, plot_data, plotdoc
    p, run = own_run("Demo/plain_a")
    target, _ = plotdoc.write(p.errand, p.configuration, p.every)
    before = target.read_text(encoding="utf-8")
    assert len(plot_data.drawable(plotdoc.load(target)[2])[0]) == 4
    assert cli.main(["library", "adopt", run, "--yes"]) == 0
    assert "its plot document needs no rewrite: it names the keys already" in capsys.readouterr().out
    members = plotdoc.load(target)[2]
    assert len(plot_data.drawable(members)[0]) == 4                       # the drawing still finds every point complete
    assert {m.identity for m in members} == {library.key(q) for q in p.every}   # an identity is its key
    assert target.read_text(encoding="utf-8") == before
    mine = planned("Demo/plain_a", "pdf")
    plan = mine.every[0]
    plan.library = plan.identity = "e" * 64                          # the config changed its physics: another key
    assert record.state_of(plan)[0] == "stale"                       # its link's entry is complete for the old key
    assert record.recorded_identity(plan) == library.key(p.every[0])    # this Run's folder holds the old physics …
    assert record.overwritten([plan]) == [plan] and not record.is_complete(plan)   # … so a new number, as before adopting


def test_prune_duplicates_keeps_a_duplicate_drawn_with_another_seed(lib_configs, capsys):
    a, run_a = own_run("Demo/plain_a")
    b, run_b = own_run("Demo/plain_b")
    assert cli.main(["library", "adopt", run_a, "--yes"]) == 0 and cli.main(["library", "adopt", run_b, "--yes"]) == 0
    other = b.every[0]
    dup = other.folders.points / f"{other.point.name}.adopted-duplicate"
    (dup / "provenance.json").write_text(json.dumps({"seed": 2}), encoding="utf-8")    # its entry's is 1: other events
    capsys.readouterr()
    assert cli.main(["library", "prune", "--duplicates", "--yes"]) == 0
    out = capsys.readouterr().out
    assert out.count("kept ") == 2 and "seed 2, its entry's 1" in out and out.count("removed ") == 6
    assert dup.is_dir() and (other.folders.results / "points" / dup.name).is_dir()
    assert len(list((records_root() / "Demo").glob("*/*/points/*.adopted-duplicate"))) == 1


def test_a_runs_own_folders_stay_its_own_when_the_library_is_turned_on_and_a_new_point_is_pooled(lib_configs, capsys):
    import hashlib
    p, run = own_run("Demo/plain_a")
    config = paths.configs_root() / "Demo" / "plain_a.toml"
    config.write_text(config.read_text(encoding="utf-8").replace("library = false", "library = true"), encoding="utf-8")
    new = p.every[-1]
    shutil.rmtree(new.folders.points / new.point.name)                  # a point the Run has not made yet
    shutil.rmtree(new.res)

    def tree():
        return {str(f): hashlib.sha256(f.read_bytes()).hexdigest()
                for root in (p.every[0].folders.record, p.every[0].folders.results) for f in sorted(root.rglob("*")) if f.is_file()}
    before = tree()
    again = planned("Demo/plain_a", "pdf")
    assert [bool(q.library) for q in again.every] == [False] * (len(again.every) - 1) + [True]
    assert all(record.is_complete(q) for q in again.every[:-1]) and not record.is_complete(again.every[-1])
    line = f"library: {len(again.every) - 1} point(s) of this Run are its own, not pooled: heimdall library adopt {run} pools them"
    assert library.own_line(again.every, again.configuration) == line
    assert cli.main(["run", "Demo/plain_a", "pdf", "--plan"]) == 0
    assert capsys.readouterr().out.count(line) == 1
    said = Said()
    session.pool_points(again.every, again.errand, False, said)
    assert tree() == before                                              # nothing of the Run's own changed
    assert (new.folders.points / new.point.name).is_symlink()           # the new point is pooled
    assert not any((q.folders.points / q.point.name).is_symlink() for q in again.every[:-1])
    pooled_run = planned("Demo/lib_a", "pdf")
    assert library.own_line(pooled_run.every, pooled_run.configuration) == ""                  # nothing of its own


def recorded(stage: str = "library"):
    """A progress.Reporter on a bus whose step events are kept: (the reporter, the events)."""
    from runner import progress
    from runner.events import Bus
    bus, events = Bus(), []
    bus.subscribe(lambda event: events.append(event) if event.get("k") == "step" else None)
    return progress.Reporter(bus=bus, stage=stage), events


def counts_of(events: list, name: str) -> tuple[int | None, int | None]:
    """A step's total as it started, and its last count."""
    started = [e["total"] for e in events if e["name"] == name and e["state"] == "started"]
    counted = [e["done"] for e in events if e["name"] == name and e["state"] == "counted"]
    return (started[0] if started else None), (counted[-1] if counted else None)


def test_adopt_and_verify_count_by_point_to_their_total(lib_configs, capsys):
    p, run = own_run("Demo/plain_a")
    report, events = recorded()
    library.adopt(run, apply=True, report=report)
    assert counts_of(events, "adopt") == (4, 4)
    report, events = recorded()
    assert library.verify("", report=report)[1] == 0
    assert counts_of(events, "verify") == (4, 4)


class Terminal(io.StringIO):
    """A stderr that is a terminal: what `progress.counted` writes to."""

    def isatty(self) -> bool:
        return True


@pytest.mark.parametrize("terminal", [True, False])
def test_library_adopt_and_verify_count_on_a_terminal_and_clear_the_line(lib_configs, monkeypatch, terminal):
    p, run = own_run("Demo/plain_a")
    err = Terminal() if terminal else io.StringIO()
    monkeypatch.setattr(sys, "stderr", err)
    assert cli.main(["library", "adopt", run, "--yes"]) == 0
    assert cli.main(["library", "verify"]) == 0
    shown = err.getvalue()
    if not terminal:
        assert shown == ""                                     # a pipe or a log: no count
        return
    assert "\r\033[Kadopt: 0/4 points" in shown and "\r\033[Kverify: 0/4 points" in shown
    assert shown.endswith("\r\033[K")                         # each step's line cleared at its end


@pytest.mark.parametrize("parallelism", [1, 2])
def test_two_points_of_one_run_with_one_entry_run_it_once(trees, monkeypatch, parallelism):
    """Two points of one Run that differ in name only (a quantity no tool reads) have one library key: the entry is run
    once, and the other point waits for it and comes from the library, neither skipped as another session's nor run
    again."""
    import threading
    import time
    from runner import execute, stopping
    p = pooled()
    plan = p.every[0]
    twin = dataclasses.replace(plan, point=dataclasses.replace(plan.point, name=plan.point.name + "_twin"))
    ran = []

    def run(one, errand, configuration, **_):
        ran.append(one.point.name)
        time.sleep(0.3)
        fileio.write_atomic(record.complete_marker(one), record.marker_text(one) + "\n")
        return execute.PointResult(True)

    monkeypatch.setattr(execute, "_run_point", run)
    heard = []
    lock = threading.Lock()

    class Bus:
        def emit(self, point, tool, event):
            with lock:
                heard.append((point, event))

    configuration = dataclasses.replace(p.configuration, parallelism=parallelism)
    done, failed, stopped = execute.run_points([plan, twin], p.errand, configuration, bus=Bus(),
                                               stopper=stopping.Stopper(), rerun=False)
    assert len(ran) == 1 and (done, failed, stopped) == (1, 0, False)
    other = next(name for name in (plan.point.name, twin.point.name) if name not in ran)
    said = [e for name, e in heard if name == other and e.get("state") == "skipped"]
    assert said and said[-1]["msg"].startswith("from the library") and "another session" not in said[-1]["msg"]


EXISTING = ['errand.library="existing_only"']


def _two_in_the_library() -> list:
    """Demo/lib_a's first two points made into the library (linked, finished, their entries complete), no generator run."""
    made = planned("Demo/lib_a", "pdf").every[:2]
    for p in made:
        library.link(p)
        finished(p)
        fileio.write_atomic(record.complete_marker(p), record.marker_text(p) + "\n")
    return made


def test_existing_only_plans_what_the_library_holds_and_marks_the_rest_absent(lib_configs, capsys):
    """`library = "existing_only"`: a point the library holds is planned to link, one it lacks is planned absent (in
    every, never run, recorded "not in the library"); nothing pre, nothing generated."""
    made = _two_in_the_library()
    other = planned("Demo/lib_b", "pdf", EXISTING)
    assert len(other.every) > 2 and [p.library for p in other.plans] == [p.library for p in made]
    absent = [p for p in other.every if p.absent]
    assert len(absent) == len(other.every) - 2 and all(p.absent == "not in the library" for p in absent)
    assert {record.state_of(p)[0] for p in absent} == {"absent"}
    assert record._last(absent[0]) == {"state": "absent", "cause": "not in the library"}
    assert cli.main(["run", "Demo/lib_b", "pdf", "--plan", "-D", EXISTING[0]]) == 0
    out = capsys.readouterr().out
    assert f"library: 2 of {len(other.every)} in the library; {len(absent)} not in it, not run" in out
    assert "pre (before every point)" not in out


def test_existing_only_refuses_a_rerun_and_a_library_that_holds_none(lib_configs):
    with pytest.raises(HeimdallError, match="none of its .* is in the library") as caught:
        planned("Demo/lib_b", "pdf", EXISTING)
    assert caught.value.hint == "library = true runs them into the library"
    _two_in_the_library()
    from runner import session_plan
    from runner.request import RunRequest
    with pytest.raises(HeimdallError, match="--rerun runs points again"):
        session_plan.build_plans(RunRequest(config="Demo/lib_b", overrides=tuple(EXISTING), rerun=True), "pdf")
