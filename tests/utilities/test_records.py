"""`u-rec clean`, `reproduce`, the `results` API and a fetched Run's `unify` and read in place (round 64 P10b): today's
cases from `tests/runner/test_house.py` and `test_sites.py`, over the new records. A point's working folder is its one
folder `points/<p>/`, so a stray one is a record, removed only with `--records`; `logs/` is a Run's account, never
cleaned; a fetched Run still going is not unified."""

from __future__ import annotations

import argparse
import json
import tomllib
from types import SimpleNamespace

import pytest

from core.cli import rec
from core.execution import workdb
from core.offices import clean
from core.primitives import paths
from core.primitives.errors import HeimdallError
from core.tools import planning, record
from core.tools.request import RunRequest
from utilities.fetched import fetched


@pytest.fixture
def trees(scratch, monkeypatch):
    monkeypatch.setenv("HEIMDALL_RECORDS", str(scratch / "records"))
    monkeypatch.setenv("HEIMDALL_CACHE", str(scratch / "cache"))
    monkeypatch.setenv("HEIMDALL_RESULTS", str(scratch / "results"))
    paths.reset()
    yield scratch
    paths.reset()


def planned(name: str, key: str):
    return planning.build_plans(RunRequest(config=name), key)


def test_clean_takes_only_what_no_plan_uses_and_never_results_or_logs(trees):
    p = planned("Demo/jets", "single")
    point = p.every[0]
    assert point.out == point.folders.points / point.point.name          # G14 a: the working folder is the record's
    orphan = point.folders.points / "oldtag"                            # a point a quantity's tags no longer make
    (orphan / "cards").mkdir(parents=True)
    base_res = point.res.parent
    (base_res / "oldtag").mkdir(parents=True)
    point.res.mkdir(parents=True)
    (point.res / "jets.partial.yoda").write_text("x", encoding="utf-8")                  # an attempt's leftover
    (point.res / "jets.yoda").write_text("kept", encoding="utf-8")
    point.out.mkdir(parents=True)
    (point.out / "jets.partial.hepmc").write_text("x", encoding="utf-8")
    (point.folders.record / "logs" / "001" / "points" / "oldtag").mkdir(parents=True)    # the Run's account
    (point.folders.record / "cluster" / "20261013-1200").mkdir(parents=True)
    old_run = trees / "records" / "Demo" / "old" / "01_x"
    (old_run / "logs" / "001").mkdir(parents=True)
    (old_run / "points" / "a").mkdir(parents=True)
    targets, kept = clean.clean_targets([p], everything=False)
    assert set(targets) == {point.res / "jets.partial.yoda", point.out / "jets.partial.hepmc"}   # records: never by default
    with_records, _ = clean.clean_targets([p], everything=False, records=True)
    assert set(with_records) == set(targets) | {orphan}                                  # never cluster/, never logs/
    assert kept == [base_res / "oldtag"]
    everything, _ = clean.clean_targets([p], everything=True, records=True)
    assert not any("logs" in t.parts or t.is_relative_to(old_run) for t in everything)
    clean.remove(targets)
    assert (point.res / "jets.yoda").read_text(encoding="utf-8") == "kept" and orphan.is_dir()
    for old in ("root", "mpl"):                                       # round 24 P3.3: an older drawing's folders
        (point.folders.plots / "totality" / old / "em").mkdir(parents=True)
    (point.folders.plots / "totality" / "em").mkdir(parents=True)     # today's pages: not listed
    assert clean.older_drawings([p]) == [point.folders.plots / "totality" / "mpl", point.folders.plots / "totality" / "root"]


def test_clean_asks_unless_told_and_waits_for_a_run_going(trees, monkeypatch, capsys):
    p = planned("Demo/jets", "single")
    leftover = p.every[0].res / "jets.partial.yoda"
    leftover.parent.mkdir(parents=True)
    leftover.write_text("x", encoding="utf-8")
    args = rec.parser().parse_args(["clean", "Demo/jets"])
    monkeypatch.setattr("sys.stdin.isatty", lambda: False)
    with pytest.raises(HeimdallError, match="not deleted"):
        rec.cmd_clean(args)
    assert leftover.exists()
    args.plan = True
    assert rec.cmd_clean(args) == 0 and "(--plan)" in capsys.readouterr().out
    monkeypatch.setattr(rec, "going_here", lambda work=None: [SimpleNamespace(aer="Demo/jets/01_single")])
    args.plan, args.yes = False, True
    with pytest.raises(HeimdallError, match="Demo/jets/01_single"):
        rec.cmd_clean(args)
    monkeypatch.setattr(rec, "going_here", lambda work=None: [])
    assert rec.cmd_clean(args) == 0 and not leftover.exists()


def test_clean_yes_takes_a_partial_in_a_points_folder_and_still_asks_for_a_record_folder(trees, monkeypatch):
    """A `.partial` left in a point's folder (its {out}, its record since G14 a) is a leftover, gone with `--yes`; a
    stray point folder is a record, asked for on a terminal even with `--yes` (the leftover was asked for as a
    record folder, so `--yes` off a terminal removed nothing)."""
    p = planned("Demo/jets", "single")
    point = p.every[0]
    point.out.mkdir(parents=True)
    leftover = point.out / "jets.partial.hepmc"
    leftover.write_text("x", encoding="utf-8")
    monkeypatch.setattr("sys.stdin.isatty", lambda: False)
    monkeypatch.setattr(rec, "going_here", lambda work=None: [])
    args = rec.parser().parse_args(["clean", "Demo/jets", "--yes"])
    assert rec.cmd_clean(args) == 0 and not leftover.exists()
    stray = point.folders.points / "oldtag"
    stray.mkdir(parents=True)
    args = rec.parser().parse_args(["clean", "Demo/jets", "--yes", "--records"])
    with pytest.raises(HeimdallError, match="1 record folders to remove: not deleted"):
        rec.cmd_clean(args)
    assert stray.is_dir()


def test_results_load_reads_the_manifest_and_runner_results_is_it(trees):
    """V77: results reads points.json, plans nothing; `from runner import results` is the same module (L2 a)."""
    from core.tools import results
    from runner import results as kept
    assert kept is results
    p = planned("Demo/jets", "pdf")
    path = record.manifest_file(p.every)
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(record.points_manifest(p.every, p.errand, p.configuration), default=str), encoding="utf-8")
    points = results.load("Demo/jets", "pdf")
    assert [q.name for q in points] == [q.point.name for q in p.every]
    first = points[0]
    assert first.values["pdf"].tag == "MSTW08lo" and first.values["pdf"].swept and not first.complete
    assert first.yoda() == p.every[0].res / "jets.yoda"
    assert set(results.runs("Demo/jets")) == {"pdf"}
    with pytest.raises(HeimdallError, match="no results yet"):
        results.load("Demo/jets", "single")


def _provenance(p, **given):
    point = p.every[0]
    record.record_dir(point).mkdir(parents=True)
    record.provenance_file(point).write_text(json.dumps({
        "config_file": str(p.errand.path), "configuration": "single", "point": point.point.name, "run": "jets",
        "project": "Demo", "identity": "0" * 64, "seed": 1, "sets": [], "format": 2, **given}), encoding="utf-8")
    return record.record_dir(point)


def test_reproduce_refuses_a_setup_that_changed(trees, capsys):
    """V77: a provenance whose identity is not today's plan's is a different point."""
    folder = _provenance(planned("Demo/jets", "single"))
    with pytest.raises(HeimdallError, match="not reproduced"):
        rec.cmd_reproduce(argparse.Namespace(provenance=str(folder), anyway=False))
    assert "changed since it ran" in capsys.readouterr().out


def test_reproduce_refuses_a_provenance_of_a_newer_format(trees):
    folder = _provenance(planned("Demo/jets", "single"), format=record.FORMAT + 1)
    with pytest.raises(HeimdallError, match="reads up to"):
        rec.cmd_reproduce(argparse.Namespace(provenance=str(folder), anyway=False))


RUN = "01_single"


@pytest.fixture
def client(scratch, monkeypatch):
    """A work dir holding `sites/hpc/`, a Run P/c/01_single fetched there (ended, its work.db naming it)."""
    for var in (paths.RESULTS_VAR, paths.RECORDS_VAR, paths.CACHE_VAR, paths.REPORTS_VAR, paths.CONFIGS_VAR):
        monkeypatch.delenv(var, raising=False)
    work = scratch / "client"
    work.mkdir()
    (work / "heimdall.toml").write_text('[work]\nname = "client"\n', encoding="utf-8")
    monkeypatch.setenv(paths.WORK_VAR, str(work))
    monkeypatch.chdir(work)
    paths.reset()
    site = work / "sites" / "hpc"
    run = site / "records" / "P" / "c" / RUN
    (run / "points" / "p").mkdir(parents=True)
    (run / "points" / "p" / ".complete").write_text("k", encoding="utf-8")
    (run / "points" / "p" / "provenance.json").write_text(json.dumps({"run": f"P/c/{RUN}"}), encoding="utf-8")
    (run / "logs").mkdir()
    (run / "logs" / "attempts.jsonl").write_text('{"kind": "begin", "attempt": 1}\n{"kind": "end", "attempt": 1, '
                                                 '"verdict": "done"}\n', encoding="utf-8")
    (run / "live").mkdir()
    conn = workdb.open_db(run / "live" / "work.db", create=True)
    workdb.set_meta(conn, aer=f"P/c/{RUN}")
    conn.close()
    (site / "results" / "P" / "c" / RUN).mkdir(parents=True)
    (site / "sync.toml").write_text('site = "hpc"\nheimdall = "abc"\n', encoding="utf-8")
    yield SimpleNamespace(root=work, run=run)
    paths.reset()


def _aer_of(record_folder):
    conn = workdb.read_only(record_folder / "live" / "work.db")
    try:
        return workdb.meta(conn)["aer"]
    finally:
        conn.close()


def test_unify_copies_the_run_under_the_next_number_and_its_work_db_names_it(client):
    (client.root / "records" / "P" / "c" / RUN).mkdir(parents=True)              # this client's own 01
    (client.root / "records" / "P" / "c" / RUN / "x").write_text("", encoding="utf-8")
    new = RUN.replace("01", "02")
    made = fetched.unify("hpc", f"P/c/{RUN}", out=lambda line: None)
    assert made == client.root / "records" / "P" / "c" / new
    unified = tomllib.loads((made / "unified.toml").read_text(encoding="utf-8"))
    assert unified["unified_from"] == f"hpc:P/c/{RUN}" and unified["heimdall"] == "abc"
    assert (made / "points" / "p" / ".complete").is_file() and (made / "logs" / "attempts.jsonl").is_file()
    assert json.loads((made / "points" / "p" / "provenance.json").read_text(encoding="utf-8"))["run"] == f"P/c/{new}"
    assert _aer_of(made) == f"P/c/{new}" and _aer_of(client.run) == f"P/c/{RUN}"     # the fetched copy untouched
    with pytest.raises(HeimdallError, match="already holds a Run"):
        fetched.unify("hpc", f"P/c/{RUN}", f"P/c/{new}")
    assert fetched.unify("hpc", f"P/c/{RUN}", "P/c/07_three", out=lambda line: None).name == "07_three"


def test_unify_copies_no_key_nor_live_state_of_an_older_fetch(client):
    for name in ("run/keys/server.key_secret", "live/endpoint", "logs/001/staff/overseer.std"):
        (client.run / name).parent.mkdir(parents=True, exist_ok=True)
        (client.run / name).write_text("x", encoding="utf-8")
    made = fetched.unify("hpc", f"P/c/{RUN}", out=lambda line: None)
    assert not (made / "run" / "keys").exists() and [p.name for p in (made / "live").iterdir()] == ["work.db"]
    assert (made / "logs/001/staff/overseer.std").is_file()                      # logs it fetched are kept


def test_unify_refuses_a_run_never_fetched_or_going_when_fetched(client):
    with pytest.raises(HeimdallError, match="is no fetched Run"):
        fetched.unify("hpc", "P/c/09_x")
    (client.run / "logs" / "attempts.jsonl").write_text('{"kind": "begin", "attempt": 1}\n{"kind": "end", "attempt": 1}\n'
                                                        '{"kind": "begin", "attempt": 2}\n', encoding="utf-8")
    with pytest.raises(HeimdallError, match="was going when it was fetched"):
        fetched.unify("hpc", f"P/c/{RUN}")
    assert not (client.root / "records" / "P").exists()


def test_a_site_run_is_read_in_place(client, monkeypatch):
    args = SimpleNamespace(config=f"hpc:P/c/{RUN}", runs=["hpc:P/c/x", "plain"], other=None)
    fetched.read_in_place(args)
    assert args.config == f"P/c/{RUN}" and args.runs == ["P/c/x", "plain"]
    assert paths.records_root() == client.root / "sites" / "hpc" / "records"
    with pytest.raises(HeimdallError, match="one site's snapshot a command"):
        (client.root / "sites" / "other").mkdir()
        fetched.read_in_place(SimpleNamespace(a="hpc:P/c/x", b="other:P/c/y"))
