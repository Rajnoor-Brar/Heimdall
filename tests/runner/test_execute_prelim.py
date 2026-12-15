

def test_make_dir_makes_parents_and_refuses_a_file_or_a_dead_link_by_name(tmp_path, monkeypatch):
    """A folder two workers make at once, on a shared disk, is made; what is not a folder is named, never a traceback
    (a point that cannot be prepared fails alone)."""
    import os
    import pytest
    from runner import execute_prelim
    from runner.errors import HeimdallError
    monkeypatch.setattr(execute_prelim.time, "sleep", lambda s: None)
    execute_prelim.make_dir(tmp_path / "a" / "b")
    execute_prelim.make_dir(tmp_path / "a" / "b")
    (tmp_path / "file").write_text("x")
    with pytest.raises(HeimdallError, match="file is a file, not a folder"):
        execute_prelim.make_dir(tmp_path / "file")
    os.symlink(tmp_path / "gone", tmp_path / "dead")
    with pytest.raises(HeimdallError, match="a link to .*gone, which is not there"):
        execute_prelim.make_dir(tmp_path / "dead")
