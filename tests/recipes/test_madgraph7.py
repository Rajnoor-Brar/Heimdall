"""recipes/madgraph7.py: a failed command at MadGraph 7's prompt fails the build, and an archive is used only when its
sha256 is the one named."""

import hashlib
import io
import tarfile
from pathlib import Path

import pytest

from core.primitives import plugins

REPO = Path(__file__).resolve().parents[2]
HELPER = plugins.load(REPO / "recipes" / "madgraph7.py", "madgraph7_helper")


def program(mg, said: str) -> None:
    (mg / "bin").mkdir(parents=True)
    (mg / "bin" / "madgraph").write_text(f"print({said!r})\n", encoding="utf-8")


@pytest.mark.parametrize("said", ["Error detected in sub-command install ninjars", "command not executed: install tirust"])
def test_a_failed_command_fails_the_step_though_the_prompt_exits_0(tmp_path, said):
    program(tmp_path, said)
    with pytest.raises(SystemExit, match="prompt failed"):
        HELPER.prompt(tmp_path, ["install ninjars"])


def test_a_command_that_worked_passes(tmp_path):
    program(tmp_path, "INFO: NinjaRS installed")
    HELPER.prompt(tmp_path, ["install ninjars"])


def test_an_extra_is_checked_and_replaces_what_is_there(tmp_path, monkeypatch):
    data = io.BytesIO()
    with tarfile.open(fileobj=data, mode="w:gz") as tar:
        entry = tarfile.TarInfo("Thing/new.f")
        entry.size = 2
        tar.addfile(entry, io.BytesIO(b"c\n"))
    source = tmp_path / "source.tgz"
    source.write_bytes(data.getvalue())
    good = hashlib.sha256(data.getvalue()).hexdigest()
    mg, stash = tmp_path / "mg", tmp_path / "stash"
    (mg / "PLUGIN" / "Thing").mkdir(parents=True)
    (mg / "PLUGIN" / "Thing" / "old.f").touch()
    stash.mkdir()

    monkeypatch.setattr(HELPER, "EXTRAS", (("t.tgz", [(source.as_uri(), "0" * 64)], "Thing", "PLUGIN/Thing"),))
    with pytest.raises(SystemExit, match="no mirror gave it"):
        HELPER.extras(mg, stash)
    assert not (stash / "t.tgz").exists()

    monkeypatch.setattr(HELPER, "EXTRAS", (("t.tgz", [(source.as_uri(), good)], "Thing", "PLUGIN/Thing"),))
    HELPER.extras(mg, stash)
    assert [f.name for f in (mg / "PLUGIN" / "Thing").iterdir()] == ["new.f"]
    assert (stash / "t.tgz").is_file()
