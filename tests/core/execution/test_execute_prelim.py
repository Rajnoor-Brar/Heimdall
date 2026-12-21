

def test_make_dir_makes_parents_replaces_a_dead_link_and_names_a_file(tmp_path, monkeypatch):
    """A folder two workers make at once is made; a link to nothing (a pooled point's link into an emptied library) is
    replaced by a folder; a file is named, never a traceback (a point that cannot be prepared fails alone)."""
    import os
    import pytest
    from core.execution import point as execute_prelim
    from core.primitives.errors import HeimdallError
    monkeypatch.setattr(execute_prelim.time, "sleep", lambda s: None)
    execute_prelim.make_dir(tmp_path / "a" / "b")
    execute_prelim.make_dir(tmp_path / "a" / "b")
    (tmp_path / "file").write_text("x")
    with pytest.raises(HeimdallError, match="file is a file, not a folder"):
        execute_prelim.make_dir(tmp_path / "file")
    os.symlink("../library/abc", tmp_path / "dead")
    execute_prelim.make_dir(tmp_path / "dead")
    assert (tmp_path / "dead").is_dir() and not (tmp_path / "dead").is_symlink()
    (tmp_path / "real").mkdir()
    os.symlink("real", tmp_path / "live")                 # a link to a folder stays: what it names is written through
    execute_prelim.make_dir(tmp_path / "live")
    assert (tmp_path / "live").is_symlink()
