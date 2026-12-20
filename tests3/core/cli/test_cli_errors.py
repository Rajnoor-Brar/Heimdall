"""`cli._main`'s errors: a full disk is one line (V442), any other OSError raised as before."""

from __future__ import annotations

import errno

import pytest

from core.cli import commands as cli


def raising(monkeypatch, error: BaseException) -> None:
    def handler(args):
        raise error
    monkeypatch.setitem(cli.HANDLERS, "where", handler)


@pytest.mark.parametrize("code", [errno.ENOSPC, errno.EDQUOT])
def test_a_full_disk_is_one_line_and_exit_2(monkeypatch, capsys, tmp_path, code):
    lock = tmp_path / ".drawing.lock"
    raising(monkeypatch, OSError(code, "No space left on device", str(lock)))
    assert cli.main(["u-env", "where"]) == 2
    err = capsys.readouterr().err
    assert "Traceback" not in err
    assert [line for line in err.splitlines() if line.startswith("heimdall:")] == \
        [f"heimdall: no space left on the device: could not write {lock}"]
    assert f"where: {tmp_path}" in err and " GB free" in err and "clear space and run again" in err


def test_a_full_disk_with_no_filename_still_says_it(monkeypatch, capsys):
    raising(monkeypatch, OSError(errno.ENOSPC, "No space left on device"))
    assert cli.main(["u-env", "where"]) == 2
    assert "heimdall: no space left on the device" in capsys.readouterr().err


def test_any_other_os_error_is_raised_as_before(monkeypatch):
    raising(monkeypatch, OSError(errno.EACCES, "Permission denied", "/x"))
    with pytest.raises(PermissionError):
        cli.main(["u-env", "where"])
