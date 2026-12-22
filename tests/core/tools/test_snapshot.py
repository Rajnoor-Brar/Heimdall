"""A run's snapshot and its record (V158): records/<run>/config/ holds the config a run ran with; a record names
where a config goes (`heimdall run|plot|status <P>/<run>/<NN_cfg>`), plans to the identities its points ran with,
and its pages are drawn as it recorded them, whatever the config says today."""

from __future__ import annotations


import pytest


from core.tools import record_snapshot, planning as session_plan
from core.primitives import paths
from core.tools.request import RunRequest
from core.primitives.errors import HeimdallError


@pytest.fixture
def trees(scratch, monkeypatch):
    monkeypatch.setenv("HEIMDALL_RECORDS", str(scratch / "records"))
    monkeypatch.setenv("HEIMDALL_CACHE", str(scratch / "cache"))
    monkeypatch.setenv("HEIMDALL_RESULTS", str(scratch / "results"))
    monkeypatch.delenv("HEIMDALL_CONFIGS", raising=False)
    return scratch


def planned(name: str, key: str, sets=()):
    return session_plan.build_plans(RunRequest(config=name, overrides=tuple(sets)), key)


def snapshot_part(folder, pattern="*") -> list[str]:
    """config/'s snapshot: snapshot.toml and the config files under their Assignment, not what the Run was given."""
    given = {record_snapshot.BASELINE, *(d.name for d in folder.iterdir() if (d / record_snapshot.POINT).is_file())}
    return sorted(str(rel) for f in folder.rglob(pattern) if f.is_file()
                  and (rel := f.relative_to(folder)).parts[0] not in given and ".base." not in rel.name)


def test_a_snapshot_holds_every_file_the_run_imports(scratch, monkeypatch):
    """An import with no [errand] of its own (a project's common.toml) is copied too, with what it imports:
    found on a real study's work dir, whose snapshot missed its common.toml at first."""
    work = scratch / "w"
    (work / "configs" / "P").mkdir(parents=True)
    (work / "heimdall.toml").write_text('[work]\nname = "t"\n', encoding="utf-8")
    for var, value in (("HEIMDALL_WORK", work), ("HEIMDALL_RECORDS", work / "records"), ("HEIMDALL_CACHE", work / "cache"),
                       ("HEIMDALL_RESULTS", work / "results")):
        monkeypatch.setenv(var, str(value))
    monkeypatch.delenv("HEIMDALL_CONFIGS", raising=False)
    paths.reset()
    try:
        configs = work / "configs" / "P"
        (configs / "base.toml").write_text('[file]\n\n[quantities.q]\npoints = [{ tag = "a", value = 1 }, '
                                           '{ tag = "b", value = 2 }]\n', encoding="utf-8")
        (configs / "common.toml").write_text('[file]\nimport = ["base"]\n\n[tools.x]\nuses = "exec"\n'
                                             'executable = "path:true"\nconsumes = ["q"]\n', encoding="utf-8")
        (configs / "run.toml").write_text('[file]\nimport = ["common"]\n\n[errand]\nname = "r"\nassignment = "P"\n'
                                          'configuration = "c"\nevents = 1\nchain = ["x"]\n\n'
                                          '[cfgs.c]\npoints = "q"\n', encoding="utf-8")
        from core.errand import config
        errand = config.load("P/run")
        assert errand.imported == [(configs / "common.toml").resolve(), (configs / "base.toml").resolve()]
        p = planned("P/run", "c")
        folder = record_snapshot.write_snapshot(p.errand, p.configuration, p.every)
        assert snapshot_part(folder, "*.toml") == [".presets/default.toml", "P/base.toml", "P/common.toml", "P/run.toml", "snapshot.toml"]
    finally:
        paths.reset()


def test_an_errand_file_given_by_path_takes_what_is_beside_it(scratch, monkeypatch):
    """An errand file outside configs/ (./elsewhere/run.toml) goes into its snapshot under its assignment, and the
    files beside it it read (its import) beside it, so a run from the record finds them where it did."""
    work = scratch / "w"
    elsewhere = work / "elsewhere"
    elsewhere.mkdir(parents=True)
    (work / "configs").mkdir()
    (work / "heimdall.toml").write_text('[work]\nname = "t"\n', encoding="utf-8")
    for var, value in (("HEIMDALL_WORK", work), ("HEIMDALL_RECORDS", work / "records"), ("HEIMDALL_CACHE", work / "cache"),
                       ("HEIMDALL_RESULTS", work / "results")):
        monkeypatch.setenv(var, str(value))
    monkeypatch.delenv("HEIMDALL_CONFIGS", raising=False)
    paths.reset()
    try:
        (elsewhere / "common.toml").write_text('[file]\n\n[quantities.q]\npoints = [{ tag = "a", value = 1 }]\n\n'
                                               '[tools.x]\nuses = "exec"\nexecutable = "path:true"\nconsumes = ["q"]\n',
                                               encoding="utf-8")
        (elsewhere / "run.toml").write_text('[file]\nimport = ["common"]\n\n[errand]\nname = "r"\nassignment = "P"\n'
                                            'configuration = "c"\nevents = 1\nchain = ["x"]\n\n[cfgs.c]\npoints = "q"\n', encoding="utf-8")
        p = planned(str(elsewhere / "run.toml"), "c")
        folder = record_snapshot.write_snapshot(p.errand, p.configuration, p.every)
        assert snapshot_part(folder, "*.toml") == [".presets/default.toml", "P/common.toml", "P/run.toml", "snapshot.toml"]
    finally:
        paths.reset()


def test_an_event_count_is_a_tag():
    from core.errand.config_model import count_name
    assert [count_name(n) for n in (10_000_000, 100_000, 10_000, 1_500_000, 2_000_000_000, 500, 1234)] == \
        ["10M", "100k", "10k", "1.5M", "2G", "500", "1.23k"]               # one tag: a folder's and a document's


# ── what a Run was given: config/'s own files (auto-serial) ────────────────────────────────────────


def test_a_point_named_as_a_file_of_config_is_refused(scratch):
    from helpers import V3, written
    path = written(scratch, V3.replace('tag = "NNPDF23lo"', 'tag = "baseline"'), "clash.toml")
    with pytest.raises(HeimdallError, match="a point named baseline would clash with config/baseline: retag the quantity value baseline"):
        planned(path, "pdf")


def test_a_sharded_runs_snapshot_holds_its_cards_and_its_base_card(trees):
    """A merged point plans no tool itself; its shards do (design 22). Their base cards are what the Run read, and a
    Slurm worker re-plans from the snapshot alone (round 46 P8.2 on hpc: `base config not found` without them)."""
    p = planned("Demo/jets", "pdf", ["cfgs.pdf.shards=2", "errand.events=400"])
    assert p.every[0].shards and "pythia" not in p.every[0].rendered        # its shards hold the steps, it the merges
    record_snapshot.write_snapshot(p.errand, p.configuration, p.every)
    folder = p.every[0].folders.config
    assert "Demo/ep.cmnd" in snapshot_part(folder)
    assert "PDF:pSet" in (folder / "pythia.base.cmnd").read_text(encoding="utf-8")
