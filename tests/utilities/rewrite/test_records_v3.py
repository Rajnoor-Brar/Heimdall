"""`utilities.rewrite.records_v3`: a work dir of Heimdall 2's records rewritten for this one. Each form an old Run's
folder has is built here from what the planner says of a fixture errand, so its identities are real ones."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys
import tomllib
from pathlib import Path

import pytest
import tomli_w

from core.execution import workdb
from core.primitives import paths, processes
from core.primitives.errors import HeimdallError
from core.tools import identity, planning, record_snapshot
from core.tools.request import RunRequest
from core.watcher import record as recorded
from core.watcher import runs
from utilities.rewrite import records_v3

FORMS = (
    "config logs points points.json run.jsonl",
    "config launches logs points points.json",
    "config log logs points points.json run.jsonl",
    "config launches logs points",
    "config points points.json run.jsonl",
    "config",
    "config log logs points points.json",
    "config logs points points.json points.json.4242.1.tmp run.jsonl",
    "config launches",
    "cluster config log points points.json run.jsonl unified.toml",
)
RUN = "Demo/jets/01_pdf"


@pytest.fixture
def work(scratch, monkeypatch):
    """A work dir of its own: the fixture's configs copied, what it built linked."""
    built = paths.work_root()
    here = scratch / "work"
    here.mkdir()
    for name in ("build", "modules"):
        if (built / name).exists():
            (here / name).symlink_to((built / name).resolve())
    shutil.copytree(paths.configs_root(), here / "configs")
    shutil.copy2(built / "heimdall.toml", here / "heimdall.toml")
    for var in (paths.RECORDS_VAR, paths.CONFIGS_VAR, paths.RESULTS_VAR, paths.CACHE_VAR):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("HEIMDALL_WORK", str(here))
    monkeypatch.setenv(paths.RUNS_VAR, str(scratch / "runs"))
    monkeypatch.setenv(records_v3.REPORTS_VAR, str(scratch / "rewrites"))
    paths.reset()
    paths.forget_work()
    yield here
    paths.reset()
    paths.forget_work()


def attempt(n: int, verdict: str, sha: str, cause: str = "", **more) -> dict:
    return {"v": 1, "n": n, "started": f"2026-12-01T11:0{n}:00+00:00", "finished": f"2026-12-01T11:0{n}:30+00:00",
            "identity": sha, "cards": {}, "verdict": verdict, "cause": cause, "blamed": "pythia" if cause else "",
            "message": "it stopped" if cause else "", "tools": {"pythia": {"exit": 0 if verdict == "ok" else -9, "seconds": 28.5}},
            **more}


def write_point(folder: Path, plan, *, tries=None, done: bool = True) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    parts = {"format": 3, **identity.identity_parts(plan)}
    (folder / "identity.json").write_text(json.dumps(parts, sort_keys=True, default=str), encoding="utf-8")
    (folder / "provenance.json").write_text("{}", encoding="utf-8")
    rows = tries or [attempt(1, "failed", plan.identity, "timeout"), attempt(2, "ok", plan.identity)]
    (folder / "attempts.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    if done:
        (folder / ".complete").write_text(plan.identity + "\n", encoding="utf-8")


def retire_back(config: Path, errand: str = "Demo/jets", line: str = "parallelism = 7   # points at once\n") -> None:
    """The errand file as Heimdall 2 read it."""
    path = config / f"{errand}.toml"
    path.write_text(path.read_text(encoding="utf-8").replace("[errand]\n", f"[errand]\n{line}", 1), encoding="utf-8")


def make_run(work: Path, form: str = FORMS[0], *, aer: str = RUN, pooled: bool = False) -> Path:
    """An old Run in `form`; `pooled`: each of its points a link into its assignment's library."""
    record = work / "records" / aer
    p = planning.build_plans(RunRequest(config="Demo/jets", into=record, as_configured=True), "pdf")
    record.mkdir(parents=True)
    names = form.split()
    record_snapshot.write_snapshot(p.errand, p.configuration, p.every, target=record / "config")
    retire_back(record / "config")
    for name in names:
        if name == "points":
            for plan in p.every:
                at = record / "points" / plan.point.name
                if pooled:
                    entry = record.parents[1] / "library" / plan.identity[:16]
                    write_point(entry, plan)
                    at.parent.mkdir(exist_ok=True)
                    at.symlink_to(os.path.relpath(entry, at.parent))
                else:
                    write_point(at, plan)
        elif name == "logs":
            for plan in p.every:
                at = record / "logs" / plan.point.name
                (at / "cards").mkdir(parents=True)
                (at / "cards" / "pythia.cmnd").write_text("a card\n", encoding="utf-8")
                (at / "pythia.log").write_text(f"what pythia said of {plan.point.name}\n", encoding="utf-8")
        elif name == "points.json":
            (record / name).write_text(json.dumps({"format": 3, "points": [{"name": q.point.name} for q in p.every]}), encoding="utf-8")
        elif name in ("launches", "cluster"):
            (record / name / "20261201-110000").mkdir(parents=True)
            (record / name / "20261201-110000" / "launch.json").write_text("{}", encoding="utf-8")
        elif name == "log":
            (record / name).mkdir()
            (record / name / "20261201-110000.jsonl").write_text("{}\n", encoding="utf-8")
        elif name != "config":
            (record / name).write_text("kept as it is\n", encoding="utf-8")
    return record


def tree(top: Path) -> dict[str, str]:
    """Every file, link and folder under `top`: its bytes' sha256, its target, or `dir`."""
    out = {}
    for path in sorted(top.rglob("*")):
        rel = path.relative_to(top).as_posix()
        out[rel] = (f"-> {os.readlink(path)}" if path.is_symlink() else "dir" if path.is_dir()
                    else hashlib.sha256(path.read_bytes()).hexdigest())
    return out


def go(work: Path, *more: str) -> int:
    return records_v3.main([str(work), *more])


# ── the forms ───────────────────────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("form", FORMS)
def test_each_form_an_old_run_has_maps(work, form, capsys):
    record = make_run(work, form)
    before = tree(record)
    names = form.split()
    assert go(work) == 0, capsys.readouterr().out
    after = tree(record)
    assert not (record / "config").exists() and (record / "configs" / "snapshot.toml").is_file()
    assert {k for k in after if k.startswith("configs/")} == {k.replace("config/", "configs/", 1) for k in before
                                                              if k.startswith("config/")}
    imported = "logs/000-imported"
    for name in ("launches", "cluster", "run.jsonl", "log"):
        moved = {k: v for k, v in before.items() if k.split("/")[0] == name}
        assert all(after[f"{imported}/{k}"] == v and k not in after for k, v in moved.items())
    for name in names:                                     # these stay where they are
        if name in ("points.json", "unified.toml") or name.endswith(".tmp"):
            assert after[name] == before[name]
    if "points" in names and "logs" in names:              # one folder a point, its inside kept
        point = next(k for k in before if k.startswith("points/")).split("/")[1]
        assert after[f"points/{point}/pythia.log"] == before[f"logs/{point}/pythia.log"]
        assert after[f"points/{point}/cards/pythia.cmnd"] == before[f"logs/{point}/cards/pythia.cmnd"]
        assert not (record / "logs" / point).exists()
    if any(n.endswith(".tmp") for n in names):
        assert "points.json.4242.1.tmp" in capsys.readouterr().out
    assert (record / "live" / "work.db").is_file()


def test_an_unknown_form_is_refused_by_name_and_its_run_left(work, capsys):
    record = make_run(work)
    (record / "surprise").mkdir()
    other = make_run(work, "config", aer="Demo/jets/02_pdf")
    before = tree(record)
    assert go(work) == 1
    said = capsys.readouterr().out
    assert "surprise" in said and RUN in said
    assert tree(record) == before
    assert (other / "configs").is_dir()                    # the others go on


def test_a_run_with_both_folders_is_refused(work, capsys):
    record = make_run(work)
    (record / "configs").mkdir()
    before = tree(record)
    assert go(work) == 1 and tree(record) == before
    assert "configs" in capsys.readouterr().out


def test_a_dry_run_writes_nothing_there_and_each_keeps_its_own_record(work, scratch, capsys):
    make_run(work)
    before = tree(work)
    assert go(work, "--dry-run") == 0 and go(work, "--dry-run") == 0
    assert tree(work) == before
    reports = sorted((scratch / "rewrites").glob("*.json"))
    assert len(reports) == 2 and all("dry" in r.name for r in reports)
    data = json.loads(reports[0].read_text(encoding="utf-8"))
    assert list(data["runs"]) == [RUN] and data["runs"][RUN]["points"]["equal"] > 0


# ── the library ─────────────────────────────────────────────────────────────────────────────────────────────

def test_a_pooled_point_stays_its_link_and_the_library_is_not_touched(work):
    record = make_run(work, pooled=True)
    library = work / "records" / "Demo" / "library"
    before, links = tree(library), {p.name: os.readlink(p) for p in (record / "points").iterdir()}
    assert links and go(work) == 0
    assert tree(library) == before
    assert {p.name: os.readlink(p) for p in (record / "points").iterdir()} == links
    for name in links:                                     # its old working folder is history, apart from the entry
        at = record / "logs" / "000-imported" / "work" / name
        assert (at / "pythia.log").is_file() and (at / "cards" / "pythia.cmnd").is_file()
        assert [row["verdict"] for row in recorded.attempts(record, name)] == ["failed", "ok"]


def test_a_merged_points_pooled_shards_stay_links_too(work):
    record = make_run(work, "config")
    entry = work / "records" / "Demo" / "library" / "0123456789abcdef"
    entry.mkdir(parents=True)
    (entry / "attempts.jsonl").write_text(json.dumps(attempt(1, "ok", "ab")) + "\n", encoding="utf-8")
    (entry / ".complete").write_text("ab\n", encoding="utf-8")
    shards = record / "points" / "big" / "shards"
    shards.mkdir(parents=True)
    (shards / "s1").symlink_to(os.path.relpath(entry, shards))
    log = record / "logs" / "big" / "shards" / "s1"
    log.mkdir(parents=True)
    (log / "pythia.log").write_text("the shard's\n", encoding="utf-8")
    (record / "logs" / "big" / "rivet.append.log").write_text("the merge's\n", encoding="utf-8")
    before = tree(entry)
    assert go(work) == 0
    assert tree(entry) == before and (shards / "s1").is_symlink()
    assert (record / "logs/000-imported/work/big/shards/s1/pythia.log").read_text(encoding="utf-8") == "the shard's\n"
    assert (record / "points/big/rivet.append.log").is_file()


def test_a_name_both_folders_have_is_never_written_over(work, capsys):
    record = make_run(work)
    point = next((record / "points").iterdir()).name
    (record / "logs" / point / "provenance.json").write_text("another", encoding="utf-8")
    assert go(work) == 0
    assert (record / "points" / point / "provenance.json").read_text(encoding="utf-8") == "{}"
    assert (record / "logs/000-imported/work" / point / "provenance.json").read_text(encoding="utf-8") == "another"
    assert "provenance.json" in capsys.readouterr().out


# ── its tries ───────────────────────────────────────────────────────────────────────────────────────────────

def test_a_points_attempts_become_its_tries_and_the_run_is_listed(work, monkeypatch):
    record = make_run(work)
    monkeypatch.setenv(paths.RECORDS_VAR, str(work / "records"))
    assert go(work) == 0
    point = next((record / "points").iterdir()).name
    first, second = recorded.attempts(record, point)
    assert (first["verdict"], first["cause"], first["blamed"], first["message"]) == ("failed", "timeout", "pythia", "it stopped")
    assert first["tools"]["pythia"] == {"exit": -9, "seconds": 28.5}
    assert (second["verdict"], second["launch"]) == ("ok", 0) and second["finished"].startswith("2026-12-01T11:02:30")
    (entry,) = [e for e in runs.scan() if e.aer == RUN]
    assert (entry.attempt, entry.state) == (0, "done") and entry.at.startswith("2026-12-01T11:02:30")
    conn = workdb.open_db(record / "live" / "work.db")     # the next launch is the first of this Heimdall's
    assert conn.execute("SELECT holder FROM tries").fetchall() == [("imported",)] * len(conn.execute("SELECT 1 FROM tries").fetchall())
    assert workdb.add_launch(conn, scheduler="direct", argv=[], intensity=2, packaging="normal", began=1) == 1
    conn.close()


def test_a_run_with_a_point_failed_is_imported_failed(work, monkeypatch):
    record = make_run(work)
    point = next((record / "points").iterdir())
    (point / ".complete").unlink()
    (point / "attempts.jsonl").write_text(json.dumps(attempt(1, "failed", "x", "count")) + "\n", encoding="utf-8")
    monkeypatch.setenv(paths.RECORDS_VAR, str(work / "records"))
    assert go(work) == 0
    assert next(e for e in runs.scan() if e.aer == RUN).state == "failed"


# ── the retired key ─────────────────────────────────────────────────────────────────────────────────────────

def test_parallelism_becomes_workers_and_the_rest_of_the_text_is_kept():
    text = '# a study\n[errand]\nevents = 10\nparallelism = 20   # points at once\nname = "x"\n\n[plot]\n# how it looks\nsize = 3\n'
    new, notes = records_v3.retire(text, "x.toml")
    assert new == ('# a study\n[errand]\nevents = 10\nname = "x"\n\n[plot]\n# how it looks\nsize = 3\n'
                   '\n[local]\nworkers = 20   # points at once\n')
    assert notes == []


@pytest.mark.parametrize("text, wanted", [
    ('[errand]\nparallelism = "auto"\n', {"errand": {}, "local": {"workers": "auto"}}),
    ('[cfgs.a]\nparallelism = 3\npoints = "p"\n', {"cfgs": {"a": {"points": "p", "local": {"workers": 3}}}}),
    ('[cfgs.a]\nparallelism=3\n[cfgs.a.local]\ncores = 4\n', {"cfgs": {"a": {"local": {"cores": 4, "workers": 3}}}}),
    ('[errand]\nparallelism=20\n[local]\nnice = 5\n[plot]\n', {"errand": {}, "local": {"nice": 5, "workers": 20}, "plot": {}}),
    ('[errand]\nparallelism = 2\n[cfgs.a]\nparallelism = 3\n[cfgs.b]\nparallelism = 4', {"errand": {}, "local": {"workers": 2},
        "cfgs": {"a": {"local": {"workers": 3}}, "b": {"local": {"workers": 4}}}}),
])
def test_the_key_moves_in_every_place_it_was_read(text, wanted):
    new, _ = records_v3.retire(text, "x.toml")
    assert tomllib.loads(new) == wanted


def test_a_string_that_says_parallelism_is_prose():
    text = '[errand]\nnote = """\nparallelism = 5\n"""\n# parallelism = 6\n'
    assert records_v3.retire(text, "x.toml") == (text, [])


def test_a_slurm_table_beside_it_is_named():
    _, notes = records_v3.retire('[errand]\nparallelism = 20\n[slurm]\npartition = "p"\n', "x.toml")
    assert len(notes) == 1 and "[slurm] sizes" in notes[0] and "x.toml" in notes[0]


@pytest.mark.parametrize("text", ["<<<<<<< HEAD\n[errand]\nparallelism = 3\n", 'errand = { parallelism = 3 }\n'])
def test_what_cannot_be_read_or_moved_safely_is_refused(text):
    with pytest.raises(HeimdallError, match="x.toml"):
        records_v3.retire(text, "x.toml")


def test_a_runs_own_file_moves_its_key_and_the_file_as_it_was_is_kept(work):
    record = make_run(work)
    was = (record / "config/Demo/jets.toml").read_bytes()
    baseline = (record / "config/baseline.toml").read_bytes()
    snap = record / "config/snapshot.toml"
    data = tomllib.loads(snap.read_text(encoding="utf-8"))
    data["snapshot"]["sets"] = ["errand.parallelism=4", "errand.events=1000000"]
    data["files"]["Demo/jets.toml"] = hashlib.sha256(was).hexdigest()
    snap.write_text(tomli_w.dumps(data), encoding="utf-8")
    assert go(work) == 0
    now = (record / "configs/Demo/jets.toml").read_bytes()
    assert tomllib.loads(now.decode())["local"]["workers"] == 7
    assert (record / "logs/000-imported/config/Demo/jets.toml").read_bytes() == was
    assert (record / "configs/baseline.toml").read_bytes() == baseline
    snapped = tomllib.loads((record / "configs/snapshot.toml").read_text(encoding="utf-8"))
    assert snapped["snapshot"]["sets"] == ["local.workers=4", "errand.events=1000000"]
    assert snapped["files"]["Demo/jets.toml"] == hashlib.sha256(now).hexdigest()


# ── its identities ──────────────────────────────────────────────────────────────────────────────────────────

def edited(point: Path, change) -> None:
    """The point as made from other inputs: its identity.json changed, its marker holding it."""
    parts = json.loads((point / "identity.json").read_text(encoding="utf-8"))
    parts.pop("format")
    change(parts)
    (point / "identity.json").write_text(json.dumps({"format": 3, **parts}), encoding="utf-8")
    (point / ".complete").write_text(hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest() + "\n", encoding="utf-8")


def pythia(parts: dict) -> dict:
    return next(t for t in parts["tools"] if t["tool"] == "pythia")


def test_a_difference_stops_that_run_alone_and_names_the_point(work, capsys):
    """The files plan another point than the one recorded and than the one the Run was configured with."""
    record = make_run(work)
    other = make_run(work, aer="Demo/jets/02_pdf")
    path = record / "config/Demo/jets.toml"
    path.write_text(path.read_text(encoding="utf-8").replace("events        = 1_000_000", "events        = 1_000_001"), encoding="utf-8")
    point = next((record / "points").iterdir()).name
    before = tree(record)
    assert go(work) == 1
    said = capsys.readouterr().out
    assert point in said and "events" in said and tree(record) == before and (other / "configs").is_dir()


@pytest.mark.parametrize("change", [
    lambda parts: pythia(parts)["card"].append("Next:numberShowEvent = 0"),
    lambda parts: pythia(parts).update(exe_sha256="0" * 64),
    lambda parts: parts.update(events=12),
], ids=["an earlier card", "another executable", "an earlier configuration"])
def test_a_point_stale_before_the_rewrite_is_no_difference(work, capsys, change):
    record = make_run(work)
    edited(next((record / "points").iterdir()), change)
    assert go(work) == 0
    assert "1 stale before" in capsys.readouterr().out
    assert go(work, "--verify", "all") == 0


def test_a_card_hashed_with_its_display_settings_is_known_for_what_it_was(work, capsys):
    """Every identity of the Run from when `[card] inert` was not: its point.toml's too, so nothing else explains it."""
    record = make_run(work)
    for point in (record / "points").iterdir():
        card = (record / "config" / point.name / "pythia.cmnd").read_text(encoding="utf-8").splitlines()     # as pythia read it
        assert any(line.startswith("Next:") for line in card)
        edited(point, lambda parts: pythia(parts).update(card=[line for line in card if not line.startswith(("Random:", "Parallelism:seeds"))]))
        (record / "config" / point.name / "point.toml").unlink()
    count = len(list((record / "points").iterdir()))
    assert go(work) == 0, capsys.readouterr().out
    assert f"{count} stale before" in capsys.readouterr().out


def test_a_run_accepted_by_name_is_rewritten_with_its_differences_kept_and_said(work, capsys):
    record = make_run(work)
    path = record / "config/Demo/ep.cmnd"
    path.write_text(path.read_text(encoding="utf-8") + "\nPhaseSpace:pTHatMax = 77\n", encoding="utf-8")
    assert go(work) == 1
    assert "PhaseSpace:pTHatMax = 77" in capsys.readouterr().out          # which setting, not only that one does
    with pytest.raises(HeimdallError, match="Demo/jets/09_no"):
        go(work, "--accept", "Demo/jets/09_no")
    assert go(work, "--accept", RUN) == 0
    assert "accepted" in capsys.readouterr().out and (record / "configs").is_dir()
    assert go(work, "--verify", "all") == 0                                # what was accepted, no more than it
    point = next((record / "points").iterdir())
    edited(point, lambda parts: parts.update(events=3))
    assert go(work, "--verify", "all") == 1


def test_a_marker_that_does_not_hold_its_identity_stops_it_too(work, capsys):
    record = make_run(work)
    point = next((record / "points").iterdir())
    (point / ".complete").write_text("f" * 64 + "\n", encoding="utf-8")
    assert go(work) == 1 and (record / "config").is_dir()
    assert point.name in capsys.readouterr().out


def test_a_run_no_heimdall_plans_any_more_is_moved_and_said(work, capsys):
    record = make_run(work)
    (record / "config/Demo/ep.cmnd").unlink()
    assert go(work) == 0
    said = capsys.readouterr().out
    assert "cannot be planned again" in said and "base config not found" in said
    assert (record / "configs").is_dir()


def test_verify_reads_a_moved_run_again(work, capsys):
    record = make_run(work)
    assert go(work) == 0 and go(work, "--verify", RUN) == 0
    path = record / "configs/Demo/jets.toml"
    path.write_text(path.read_text(encoding="utf-8").replace("events        = 1_000_000", "events        = 1_000_001"), encoding="utf-8")
    capsys.readouterr()
    assert go(work, "--verify", "all") == 1
    assert RUN in capsys.readouterr().out


# ── what it refuses, and an interruption ────────────────────────────────────────────────────────────────────

def test_a_work_dir_with_a_live_run_is_refused(work, scratch):
    record = make_run(work)
    entries = scratch / "runs"
    entries.mkdir()
    pid = os.getpid()
    entry = {"v": 2, "id": "a", "host": __import__("socket").gethostname(), "pid": pid, "work": str(work), "records": [str(record)]}
    (entries / "a.json").write_text(json.dumps(entry), encoding="utf-8")
    before = tree(record)
    with pytest.raises(HeimdallError, match="live"):
        go(work)
    assert tree(record) == before
    (entries / "a.json").write_text(json.dumps({**entry, "finished": 1.0, "verdict": "done"}), encoding="utf-8")
    assert go(work) == 0


def test_a_live_run_of_this_heimdall_is_refused_too(work):
    make_run(work)
    live = work / "records/Demo/jets/05_new"
    (live / "live").mkdir(parents=True)
    (live / "logs").mkdir()
    (live / "live" / "endpoint").write_text("{}", encoding="utf-8")
    (live / "logs" / "attempts.jsonl").write_text('{"kind": "begin", "attempt": 1, "at": "2026-12-01T00:00:00+00:00"}\n', encoding="utf-8")
    with pytest.raises(HeimdallError, match="05_new"):
        go(work)


@pytest.mark.parametrize("pid, live", ((None, True), (2 ** 22 + 7, False)))
def test_a_run_waiting_for_its_turn_in_a_chain_is_live_while_its_chain_is(work, pid, live):
    import socket
    from core.primitives import processes
    make_run(work)
    logs = work / "records/Demo/jets/06_next/logs"
    logs.mkdir(parents=True)
    begin = {"kind": "begin", "attempt": 1, "host": socket.gethostname(), "chain_pid": pid or os.getpid(),
             "chain_started": processes.started(pid or os.getpid()) or ""}
    (logs / "attempts.jsonl").write_text(json.dumps(begin) + "\n", encoding="utf-8")
    if live:
        with pytest.raises(HeimdallError, match="06_next"):
            go(work)
    else:
        assert go(work) == 0


def test_an_interrupted_rewrite_is_finished_by_the_next(work, monkeypatch):
    record, whole = make_run(work), make_run(work, aer="Demo/jets/02_pdf")
    real, moves = records_v3.move, []

    def third(*args):
        moves.append(args)
        if len(moves) == 3:
            raise KeyboardInterrupt
        real(*args)
    monkeypatch.setattr(records_v3, "move", third)
    with pytest.raises(KeyboardInterrupt):
        go(work)
    assert (record / "config").is_dir()                    # still an old Run: no reader takes it for a new one
    monkeypatch.setattr(records_v3, "move", real)
    assert go(work) == 0 and go(work, "--verify", "all") == 0
    drop = lambda t: {k for k in t if "work.db" not in k}
    assert drop(tree(record)) == drop(tree(whole))


def test_a_run_whose_files_need_no_change_is_moved_too(work, monkeypatch):
    monkeypatch.setattr(sys.modules[__name__], "retire_back", lambda config: None)      # its errand file never set parallelism
    record = make_run(work, "logs points")
    assert go(work) == 0 and go(work, "--verify", "all") == 0
    assert (record / "configs").is_dir() and not (record / "logs" / "000-imported" / "config").exists()


@pytest.mark.parametrize("pooled", (False, True))
def test_its_manifest_names_the_folders_where_they_are_now(work, pooled):
    record = make_run(work, "logs points points.json", pooled=pooled)
    names = [p.name for p in (record / "points").iterdir()]
    was = json.dumps({"format": 3, "config_file": f"{{work}}/records/{RUN}/config/Demo/jets.toml", "points": [
        {"name": n, "output": str(record / "logs" / n), "results": f"/elsewhere/results/{RUN}/{n}"} for n in names]}, indent=1)
    (record / "points.json").write_text(was, encoding="utf-8")
    assert go(work) == 0
    data = json.loads((record / "points.json").read_text(encoding="utf-8"))
    assert data["config_file"] == f"{{work}}/records/{RUN}/configs/Demo/jets.toml"
    for point in data["points"]:
        here = Path(point["output"])
        assert (here / "pythia.log").is_file() and (here.parent.name == "points") is not pooled
        assert point["results"] == f"/elsewhere/results/{RUN}/{point['name']}"
    assert (record / "logs" / "000-imported" / "points.json").read_text(encoding="utf-8") == was


def test_a_second_run_of_it_changes_nothing(work):
    make_run(work)
    assert go(work) == 0
    before = tree(work / "records")
    assert go(work) == 0 and tree(work / "records") == before


# ── the errand files ────────────────────────────────────────────────────────────────────────────────────────

def test_configs_changes_the_work_dirs_own_files_with_a_diff_and_a_backup(work, scratch, capsys):
    retire_back(work / "configs")
    legacy = work / "configs" / "legacy"
    legacy.mkdir()
    (legacy / "old.toml").write_text("[errand]\nparallelism = 3\n", encoding="utf-8")
    was = (work / "configs/Demo/jets.toml").read_bytes()
    before = tree(work)
    assert go(work, "--configs", "--dry-run") == 0
    said = capsys.readouterr().out
    assert "-parallelism = 7" in said and "+workers = 7" in said and tree(work) == before
    assert go(work, "--configs") == 0
    assert tomllib.loads((work / "configs/Demo/jets.toml").read_text(encoding="utf-8"))["local"]["workers"] == 7
    assert (legacy / "old.toml").read_text(encoding="utf-8") == "[errand]\nparallelism = 3\n"
    kept = list((scratch / "rewrites").rglob("Demo/jets.toml"))
    assert len(kept) == 1 and kept[0].read_bytes() == was
    changed = {k for k, v in tree(work).items() if before.get(k) != v}
    assert changed == {"configs/Demo/jets.toml"}


def test_configs_says_which_errand_does_not_plan_after(work, capsys):
    retire_back(work / "configs")
    path = work / "configs/Demo/jets.toml"
    path.write_text(path.read_text(encoding="utf-8") + "\n[cfgs.odd]\nnosuchkey = 1\n", encoding="utf-8")
    assert go(work, "--configs") == 1
    assert "nosuchkey" in capsys.readouterr().out


def test_configs_plans_a_point_a_configuration_and_starts_no_generator(work, monkeypatch, capsys):
    """The key's move changes no card and no point: every configuration is read, one point of it planned."""
    from core.tools import tools, tools_check
    retire_back(work / "configs")
    seen, real = [], tools.plan_point

    def one(errand, configuration, *given, **more):
        if "post" not in more and not tools.sharded(configuration):      # not the pre stage's, nor a merged point's shards
            seen.append((str(errand.path), configuration.key))
        return real(errand, configuration, *given, **more)
    monkeypatch.setattr(tools_check, "check_cards", lambda plan: pytest.fail("a generator was asked about its card"))
    monkeypatch.setattr(tools, "plan_point", one)
    assert go(work, "--configs", "--dry-run") == 0, capsys.readouterr().out
    assert seen and len(seen) == len(set(seen))
    path = work / "configs/Demo/jets.toml"
    path.write_text(path.read_text(encoding="utf-8").replace("ep.cmnd", "gone.cmnd"), encoding="utf-8")
    capsys.readouterr()
    assert go(work, "--configs", "--dry-run") == 1 and "gone.cmnd" in capsys.readouterr().out


def test_an_import_that_takes_only_errand_is_named(work, capsys):
    retire_back(work / "configs")
    (work / "configs/Demo/taker.toml").write_text(
        '[file]\nimport = [{ from = "jets", only = ["errand", "cfgs"] }]\n[errand]\nname = "taker"\nassignment = "Demo"\n', encoding="utf-8")
    go(work, "--configs", "--dry-run")
    said = capsys.readouterr().out
    assert "taker.toml" in said and '"local"' in said
