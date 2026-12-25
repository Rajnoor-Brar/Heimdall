"""`heimdall library archive` and `reinstate` (V488; round 64 P10b: today's tests over the new records, a Run's logs its
logstreams and its account `logs/attempts.jsonl`): an assignment packed into `archives/<A>-<date>.tar.gz`, read back
whole before anything is cleared, and unpacked into the same or another work dir, every member checked first."""

from __future__ import annotations

import hashlib
import io
import json
import os
import tarfile
from argparse import Namespace
from pathlib import Path

import pytest

from types import SimpleNamespace

from core.cli import lib, rec
from core.primitives import paths
from core.primitives.errors import HeimdallError
from utilities.archive import archive


def _work(root: Path, name: str) -> Path:
    work = root / name
    work.mkdir()
    (work / "heimdall.toml").write_text(f'[work]\nname = "{name}"\n', encoding="utf-8")
    return work


def _fill(work: Path) -> None:
    """An assignment A: a Run with a point of its own and one linked from the library, its working folder, a page,
    a report, its configs, modules, a cache entry and a `.partial` leftover."""
    run = work / "records/A/E/R"
    (run / "points/p1").mkdir(parents=True)
    (run / "points/p1/provenance.json").write_text('{"p": 1}', encoding="utf-8")
    (work / "records/A/library/k1").mkdir(parents=True)
    (work / "records/A/library/k1/provenance.json").write_text('{"p": 2}', encoding="utf-8")
    os.symlink("../../../library/k1", run / "points/p2")
    (run / "logs/001/points/p1").mkdir(parents=True)
    (run / "logs/001/points/p1/gen.1.avro").write_text("log", encoding="utf-8")
    (run / "logs/attempts.jsonl").write_text('{"format": 1, "kind": "begin", "attempt": 1}\n', encoding="utf-8")
    (run / "live").mkdir()
    (run / "live/work.db").write_bytes(b"db")
    (run / "run/keys").mkdir(parents=True)
    (run / "run/keys/client.key_secret").write_text("secret", encoding="utf-8")
    (run / "run/slurm.json").write_text("{}", encoding="utf-8")
    (work / "results/A/E/R").mkdir(parents=True)
    (work / "results/A/E/R/page.pdf").write_bytes(os.urandom(5000))
    (work / "results/A/E/R/page.pdf.partial").write_bytes(b"half")
    (work / "results/A/library/k1").mkdir(parents=True)
    (work / "results/A/library/k1/out.yoda").write_text("yoda", encoding="utf-8")
    os.symlink("../library/k1", work / "results/A/E/p2")
    (work / "reports/A").mkdir(parents=True)
    (work / "reports/A/r.pdf").write_bytes(b"report")
    (work / "configs/A").mkdir(parents=True)
    (work / "configs/A/E.toml").write_text("[errand]\n", encoding="utf-8")
    (work / "modules/A").mkdir(parents=True)
    (work / "modules/A/x.cc").write_text("int main(){}\n", encoding="utf-8")
    (work / ".cache/A").mkdir(parents=True)
    (work / ".cache/A/c.bin").write_bytes(b"cache")


def _files(work: Path) -> dict[str, str]:
    """Every file and link under the assignment's folders: a file's sha256, a link's target."""
    out = {}
    for name in ("records", "results", "reports", "configs", "modules"):
        for item in sorted((work / name / "A").rglob("*")) if (work / name / "A").exists() else ():
            rel = item.relative_to(work).as_posix()
            if item.is_symlink():
                out[rel] = "link:" + os.readlink(item)
            elif item.is_file():
                out[rel] = hashlib.sha256(item.read_bytes()).hexdigest()
    return out


@pytest.fixture
def works(scratch, monkeypatch):
    """Two work dirs, the first this shell's and holding A; their roots their own folders."""
    for var in (paths.RESULTS_VAR, paths.RECORDS_VAR, paths.CACHE_VAR, paths.REPORTS_VAR, paths.CONFIGS_VAR):
        monkeypatch.delenv(var, raising=False)
    first, second = _work(scratch, "one"), _work(scratch, "two")
    monkeypatch.setenv(paths.WORK_VAR, str(first))
    monkeypatch.chdir(first)
    monkeypatch.setattr(rec, "going_here", lambda work=None: [])
    paths.reset()
    _fill(first)
    yield first, second
    paths.reset()


def _archive(**given) -> int:
    return lib.cmd_archive(Namespace(**{"assignment": "A", "plan": False, "no_logs": False, "keep": False,
                                              "yes": True, **given}))


def _reinstate(file, **given) -> int:
    return lib.cmd_reinstate(Namespace(**{"file": str(file), "into": None, "plan": False, "yes": True, **given}))


def test_an_archive_clears_what_it_packed_and_reinstates_whole_into_another_work_dir(works, capsys):
    first, second = works
    before = _files(first)
    assert _archive() == 0
    (packed,) = (first / "archives").glob("A-*.tar.gz")
    out = capsys.readouterr().out
    assert "written and read back" in out and f"heimdall library reinstate {packed.name}" in out
    assert not (first / "records/A").exists() and not (first / "results/A").exists()
    assert not (first / "reports/A").exists() and not (first / ".cache/A").exists()
    assert (first / "configs/A/E.toml").is_file() and (first / "modules/A/x.cc").is_file()     # copied, never cleared
    manifest = archive.read_manifest(packed)
    assert manifest["assignment"] == "A" and manifest["taken"] == ["records", "results", "reports", "configs", "modules"]
    assert any("/logs/001/points/p1/gen.1.avro" in e["path"] for e in manifest["files"])      # its logs with it
    assert not any("/run/keys/" in e["path"] or e["path"].endswith(".partial") for e in manifest["files"])
    assert any(e["path"] == "records/A/E/R/logs/attempts.jsonl" for e in manifest["files"])   # the Run's account stays
    assert _reinstate(packed, into=str(second)) == 0
    wanted = {k: v for k, v in before.items() if "/keys/" not in k and not k.endswith(".partial")}
    assert _files(second) == wanted
    assert (second / "records/A/E/R/points/p2/provenance.json").read_text(encoding="utf-8") == '{"p": 2}'   # links resolve
    assert (second / "results/A/E/p2/out.yoda").is_file()


def test_the_links_to_the_work_dirs_plugins_stay_out_and_the_archive_is_reinstated(works):
    """`run/plugins/<key>/` is links into this work dir's build/Rivet: a point makes it again as it starts, and
    `reinstate` refuses a link that leaves the archive."""
    here, there = works
    plugins = here / "records/A/E/R/run/plugins/51e3f9333d1e"
    plugins.mkdir(parents=True)
    (here / "build/Rivet").mkdir(parents=True)
    (here / "build/Rivet/RivetX.so").write_bytes(b"so")
    os.symlink(here / "build/Rivet/RivetX.so", plugins / "RivetX.so")
    p = archive.plan(here, "A")
    manifest = archive.pack(p)
    assert not [e["path"] for e in manifest["files"] if "/plugins" in e["path"]] and archive.check(p.path, manifest) == []
    archive.unpack(p.path, there, manifest, archive.members(p.path, manifest))
    assert (there / "records/A/E/R/run/slurm.json").is_file() and not (there / "records/A/E/R/run/plugins").exists()


def test_no_logs_leaves_the_working_folders_out_and_keep_clears_nothing(works):
    first, _ = works
    assert _archive(no_logs=True, keep=True) == 0
    (packed,) = (first / "archives").glob("A-*.tar.gz")
    assert not any("/logs/001/" in e["path"] for e in archive.read_manifest(packed)["files"])
    assert any(e["path"] == "records/A/E/R/logs/attempts.jsonl" for e in archive.read_manifest(packed)["files"])
    assert not any("/run/keys/" in e["path"] for e in archive.read_manifest(packed)["files"])      # a Run's secrets, never
    assert any(e["path"] == "records/A/E/R/run/slurm.json" for e in archive.read_manifest(packed)["files"])
    assert (first / "records/A/E/R/logs/001/points/p1/gen.1.avro").is_file() and (first / ".cache/A").is_dir()


def test_plan_writes_nothing_and_off_a_terminal_it_asks_for_yes(works, capsys):
    first, _ = works
    assert _archive(plan=True) == 0
    said = capsys.readouterr().out
    assert not (first / "archives").exists() and "then cleared:" in said and "what was left out with them" in said
    with pytest.raises(HeimdallError, match="not done"):
        _archive(yes=False)
    asked = []
    assert lib.cmd_archive(Namespace(assignment="A", plan=False, no_logs=True, keep=False, yes=False),
                           line_reader=lambda prompt: asked.append(prompt) or "no") == 0
    said = " ".join(asked) + capsys.readouterr().out
    assert "files left out" in said and "the Runs' logs among them" in said         # they go with the folder: said first
    assert not (first / "archives").exists() and (first / "records/A").is_dir()


def test_an_archive_that_does_not_read_back_whole_clears_nothing(works, monkeypatch):
    first, _ = works
    real = archive.pack

    def truncated(planned, heimdall=""):
        manifest = real(planned, heimdall=heimdall)
        data = planned.path.read_bytes()
        planned.path.write_bytes(data[:len(data) // 2])
        return manifest

    monkeypatch.setattr(archive, "pack", truncated)
    with pytest.raises(HeimdallError, match="does not read back whole: nothing cleared"):
        _archive()
    assert (first / "records/A/E/R/points/p1/provenance.json").is_file() and (first / "results/A").is_dir()


def test_a_job_of_the_work_dir_going_refuses_both(works, monkeypatch):
    first, second = works
    monkeypatch.setattr(rec, "going_here", lambda work=None: [SimpleNamespace(aer="A/E/R")])
    with pytest.raises(HeimdallError, match="a Run of this work dir is going"):
        _archive()
    assert (first / "records/A").is_dir() and not (first / "archives").exists()


def test_a_target_whose_assignment_holds_anything_is_refused(works):
    first, second = works
    assert _archive(keep=True) == 0
    (packed,) = (first / "archives").glob("A-*.tar.gz")
    with pytest.raises(HeimdallError, match="A is not empty"):
        _reinstate(packed)                                         # this work dir still holds it (--keep)
    with pytest.raises(HeimdallError, match="is no work dir"):
        _reinstate(packed, into=str(second / "records"))
    (second / "reports/A").mkdir(parents=True)
    (second / "reports/A/r.pdf").write_text("mine", encoding="utf-8")               # a report of A there: never merged into
    with pytest.raises(HeimdallError, match="A is not empty") as caught:
        _reinstate(packed, into=str(second))
    assert str(second / "reports/A") in str(caught.value) and (second / "reports/A/r.pdf").read_text(encoding="utf-8") == "mine"


def test_configs_that_differ_are_put_aside_and_the_same_are_not(works, capsys):
    first, _ = works
    assert _archive() == 0
    (packed,) = (first / "archives").glob("A-*.tar.gz")
    (first / "configs/A/E.toml").write_text("[errand]\nchanged = 1\n", encoding="utf-8")
    assert _reinstate(packed.name) == 0                            # by its name in archives/
    aside = first / "archives" / (packed.name.removesuffix(".tar.gz") + ".configs")
    assert (aside / "configs/A/E.toml").read_text(encoding="utf-8") == "[errand]\n"
    assert not (aside / "modules").exists()                        # the same as there: nothing kept aside
    assert (first / "configs/A/E.toml").read_text(encoding="utf-8") == "[errand]\nchanged = 1\n"
    assert "configs/A is there and differs" in capsys.readouterr().out
    assert (first / "records/A/E/R/points/p1/provenance.json").is_file()


def _crafted(path: Path, members: list[tuple[str, bytes | str]]) -> Path:
    """An archive with a manifest and these members: bytes a file, a str a link's target."""
    manifest = {"v": 1, "assignment": "A", "files": [], "taken": ["records"]}
    with tarfile.open(path, "w:gz") as tar:
        data = json.dumps(manifest).encode()
        info = tarfile.TarInfo(archive.MANIFEST)
        info.size = len(data)
        tar.addfile(info, io.BytesIO(data))
        for name, body in members:
            info = tarfile.TarInfo(name)
            if isinstance(body, str):
                info.type, info.linkname = tarfile.SYMTYPE, body
                tar.addfile(info)
            else:
                info.size = len(body)
                tar.addfile(info, io.BytesIO(body))
    return path


@pytest.mark.parametrize("members, refusal", [
    ([("records/A/ok", b"x"), ("records/A/../../escape", b"x")], "would land outside"),
    ([("/etc/passwd-heimdall-test", b"x")], "would land outside"),
    ([("records/B/other", b"x")], "would land outside"),
    ([("records/A/out", "../../../../outside")], "leaves records/A"),
    ([("records/A/abs", "/etc")], "leaves records/A"),
    ([("records/A/a/l", ".."), ("records/A/a/l/z", "../.."), ("records/A/a/l/z/ESCAPED", b"x")],
     "under one of the archive's links"),                        # each inside on paper; on disk z is the work dir
    ([("records/A/d/l", ".."), ("records/A/q", "d/l/../..")], "leaves records/A"),     # through the link l
])
def test_a_crafted_archive_is_refused_before_anything_is_written(works, members, refusal):
    _, second = works
    path = _crafted(second.parent / "crafted.tar.gz", members)
    with pytest.raises(HeimdallError, match=refusal):
        _reinstate(path, into=str(second))
    assert not (second / "records").exists()


def test_nothing_is_written_through_a_link_the_target_already_holds(works):
    _, second = works
    outside = second.parent / "outside"
    outside.mkdir()
    (second / "reports/A").mkdir(parents=True)
    os.symlink(outside, second / "reports/A/s")
    path = _crafted(second.parent / "crafted.tar.gz", [("reports/A/s/f", b"x")])
    with pytest.raises(HeimdallError, match="A is not empty"):                     # the link is something there: refused first
        _reinstate(path, into=str(second))
    assert not any(outside.iterdir())


def test_a_file_that_is_not_an_archive_is_refused(works):
    _, second = works
    bad = second.parent / "bad.tar.gz"
    bad.write_bytes(b"not gzip")
    with pytest.raises(HeimdallError, match="cannot be read as an archive"):
        _reinstate(bad, into=str(second))
