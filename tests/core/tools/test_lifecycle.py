"""The work dir's lifecycle (V157): a point's records (records/<run>/points/) apart from its
working folder (records/<run>/logs/) and .cache/, a point lock, reserved names, and portable records."""

from __future__ import annotations

import json
import shutil

import pytest


from core.primitives import fileio
from core.ui.printers import house as house_status
from core.tools import identity
from core.tools import record
from core.tools import planning as session_plan
from core.tools.request import RunRequest
from core.primitives.errors import HeimdallError
from core.primitives.paths import cache_root, records_root, results_root


@pytest.fixture
def trees(scratch, monkeypatch):
    for var, name in (("HEIMDALL_RECORDS", "records"), ("HEIMDALL_CACHE", "cache"), ("HEIMDALL_RESULTS", "results")):
        monkeypatch.setenv(var, str(scratch / name))
    return scratch


def planned(name: str, key: str, sets=()):
    return session_plan.build_plans(RunRequest(config=name, overrides=tuple(sets)), key)


OWN = ["errand.library=false"]                   # the points in the Run's own folders, not pooled


def finished(plan) -> None:
    """A point as a completed run leaves it: a log, its cards, a product, its records."""
    (plan.out / "cards").mkdir(parents=True, exist_ok=True)
    (plan.out / "pythia.log").write_text("x\n", encoding="utf-8")
    plan.res.mkdir(parents=True, exist_ok=True)
    record.provenance_file(plan).parent.mkdir(parents=True, exist_ok=True)
    record.provenance_file(plan).write_text(json.dumps({"seed": 1}), encoding="utf-8")
    fileio.write_atomic(record.complete_marker(plan), plan.identity + "\n")


def test_deleting_logs_and_cache_reruns_nothing(trees):
    """V157, G14 a: what a run recorded is in records/<run>/points/, its point's one folder, so the Run's logs/ and
    .cache/ may go."""
    p = planned("Demo/jets", "pdf", OWN)
    for plan in p.every:
        finished(plan)
    first = p.every[0]
    assert record.complete_marker(first) == records_root() / first.folders.record.relative_to(records_root()) / "points" / first.point.name / ".complete"
    assert first.out == first.folders.points / first.point.name and first.res == first.folders.results / "points" / first.point.name
    assert first.res.is_relative_to(results_root()) and first.rendered["pythia"].log == first.out / "pythia.log"
    shutil.rmtree(first.folders.record / "logs", ignore_errors=True)
    (cache_root() / "Demo").mkdir(parents=True, exist_ok=True)
    shutil.rmtree(cache_root())
    again = planned("Demo/jets", "pdf", OWN)
    assert all(record.is_complete(plan) for plan in again.every)
    assert house_status.status([again], {})[0].endswith(f"{len(again.every)} complete")


def test_a_held_lock_always_names_its_holder(trees):
    """a reader never finds a held lock nameless (`pid ? on ?`): the holder is in place before the lock is seen held,
    and gone only after it is let go. One thread takes and lets go the lock over and over while another reads."""
    import threading
    import time
    plan = planned("Demo/jets", "single").every[0]
    nameless, done = [], threading.Event()

    def churn():
        lock = record.PointLock(plan)
        try:
            for _ in range(400):
                while not lock.acquire():                # the reader's own look at it, for an instant
                    time.sleep(0)
                lock.release()
        finally:
            done.set()

    worker = threading.Thread(target=churn)
    worker.start()
    while not done.is_set():
        who = record.holder(plan)
        if who is not None and who.get("pid") == "?":
            nameless.append(who)
        time.sleep(0)
    worker.join()
    assert not nameless, f"{len(nameless)} reads found the lock held and nameless"
    assert record.holder(plan) is None


def test_a_lock_dies_with_its_process(trees):
    """A lock is the kernel's: when the process that held it ends, however it ends, it is free."""
    import subprocess
    import sys
    p = planned("Demo/jets", "single")
    plan = p.every[0]
    plan.out.mkdir(parents=True, exist_ok=True)
    code = ("import fcntl, os, sys; fd = os.open(sys.argv[1], os.O_RDWR | os.O_CREAT); "
            "fcntl.flock(fd, fcntl.LOCK_EX); os.write(fd, b'{\"pid\": 1, \"host\": \"x\"}'); os._exit(9)")
    subprocess.run([sys.executable, "-c", code, str(plan.out / record.LOCK_FILE)], check=False)
    assert record.holder(plan) is None
    lock = record.PointLock(plan)
    assert lock.acquire()
    lock.release()


def test_a_reserved_name_is_refused(scratch):
    """plots, pre, post and cluster live beside the points."""
    from core.errand import config
    from core.errand import sweep
    text = ('[errand]\nname = "r"\nassignment = "Demo"\nconfiguration = "c"\nevents = 1\n\n'
            '[cfgs.c]\npoints = "q"\nchain = ["x"]\n\n[tools.x]\nuses = "exec"\nexecutable = "path:true"\n'
            'consumes = ["q"]\n\n[quantities.q]\npoints = [{ tag = "plots", value = 1 }, { tag = "b", value = 2 }]\n')
    path = scratch / "reserved.toml"
    path.write_text(text, encoding="utf-8")
    errand = config.load(str(path))
    with pytest.raises(HeimdallError, match="a point is named 'plots'"):
        sweep.points(errand, errand.pick("c"))


def test_the_provenance_is_portable(trees, monkeypatch):
    """paths in a record are written under their roots ({work}, {apps}), so a moved work dir or
    Himinbjorg still reads; heimdall u-rec reproduce turns them back."""
    from support import WORK
    from core.primitives.paths import unportable
    monkeypatch.setenv("HEIMDALL_RECORDS", str(WORK / "records"))      # as a real run's: a root of its own, the work dir's
    p = planned("Demo/jets", "single")
    made = record.provenance(p.every[0], p.errand, p.configuration, "a", "b", {})
    assert made["config_file"].startswith("{work}/configs/Demo/")
    assert unportable(made["config_file"]) == str(p.errand.path)
    pythia = next(t for t in made["tools"] if t["tag"] == "pythia")
    assert pythia["card"].startswith("{") and not any(a.startswith(str(records_root())) for a in pythia["argv"])


def test_provenance_and_the_manifest_carry_the_record_format(trees):
    """points.json and provenance.json say `format` (identity.json and plot.toml's [source] do too); none is format 0."""
    p = planned("Demo/jets", "single")
    assert record.provenance(p.every[0], p.errand, p.configuration, "a", "b", {})["format"] == record.FORMAT
    assert record.points_manifest(p.every, p.errand, p.configuration)["format"] == record.FORMAT
    with pytest.raises(HeimdallError, match="has no format"):
        record.check_format({}, "x")
    record.check_format({"format": record.FORMAT}, "x")
    with pytest.raises(HeimdallError, match="reads up to"):
        record.check_format({"format": record.FORMAT + 1}, "x")


def test_moving_the_himinbjorg_and_the_work_dir_changes_no_fingerprint(trees, monkeypatch):
    """V137: a fingerprint names its programs and cards under {apps}, {work} and the other roots, so a
    work dir copied elsewhere, with its Himinbjorg (its apps) somewhere else too, plans to the same
    identity at every point of every configuration."""
    import os
    from support import WORK
    from core.errand import config
    from core.primitives import paths
    names = ["Demo/jets", "Demo/validation", "Decay/decay"]

    def identities() -> dict:
        out = {}
        for name in names:
            for key in config.load(name).configurations:
                for plan in planned(name, key).every:
                    out[(name, key, plan.point.name)] = plan.identity
        return out

    here = identities()
    moved = trees / "elsewhere"
    shutil.copytree(WORK, moved / "work", symlinks=True)
    (moved / "machine").mkdir()
    (moved / "machine" / "apps").symlink_to(paths.apps_dir().resolve())
    monkeypatch.setenv("HEIMDALL_WORK", str(moved / "work"))
    monkeypatch.setenv("HIMINBJORG", str(moved / "machine"))
    monkeypatch.setenv("HEIMDALL_APPS", str(moved / "machine" / "apps"))
    paths.reset()
    try:
        there = identities()
        parts = json.dumps(identity.identity_parts(planned("Demo/jets", "single").every[0]))
    finally:
        paths.reset()
    assert there == here
    assert str(moved) not in parts and str(WORK) not in parts and os.path.expanduser("~/Himinbjorg") not in parts
