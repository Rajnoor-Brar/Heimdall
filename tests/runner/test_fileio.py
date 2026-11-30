"""The one writer and reader of records (doc:live-records): a file written whole, a JSON line appended whole, lines
read back with what was passed over counted."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from runner import fileio


def test_a_write_that_fails_halfway_leaves_the_old_file_and_no_temporary_one(scratch, monkeypatch):
    path = scratch / "f.json"
    path.write_text("old", encoding="utf-8")
    real = Path.write_text

    def halfway(self, text, *args, **kwargs):
        real(self, text[: len(text) // 2], *args, **kwargs)
        raise OSError("disk full")
    monkeypatch.setattr(Path, "write_text", halfway)
    with pytest.raises(OSError):
        fileio.write_atomic(path, "new text")
    monkeypatch.undo()
    assert path.read_text(encoding="utf-8") == "old" and list(scratch.glob("f.json*.tmp")) == []
    fileio.write_atomic(path, "new", mode=0o600)
    assert path.read_text(encoding="utf-8") == "new" and path.stat().st_mode & 0o777 == 0o600


def test_a_torn_last_line_is_not_counted_and_a_bad_middle_line_is(scratch):
    path = scratch / "a.jsonl"
    path.write_text('{"n": 1}\nnot json\n{"n": 2}\n[3]\n{"n": 4', encoding="utf-8")
    assert fileio.read_lines(path) == ([{"n": 1}, {"n": 2}], 2)


def test_a_path_encodes_as_text_and_a_line_is_appended_whole(scratch):
    path = scratch / "b.jsonl"
    fileio.append_line(path, {"at": Path("/x/y")}, lock=True)
    fileio.append_line(path, {"n": 2})
    assert fileio.encode({"at": Path("/x")}) == '{"at": "/x"}'
    assert [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] == [{"at": "/x/y"}, {"n": 2}]
