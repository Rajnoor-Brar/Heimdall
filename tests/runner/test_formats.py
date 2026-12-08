"""The files plot reads, by their ending (round 51, runner/formats.py, doc:live-formats)."""

from __future__ import annotations

import pytest

from runner import formats


@pytest.mark.parametrize("name,kind", [
    ("a.yoda", "yoda"), ("dir/a.yoda.gz", "yoda"), ("a.root", "foreign"),
    ("a.txt", None), (".yoda", None), ("a.yoda.bak", None),
])
def test_a_file_has_the_kind_its_ending_gives(name, kind):
    assert formats.kind(name) == kind
    assert formats.readable(name) is (kind is not None)
    assert formats.is_yoda(name) is (kind == "yoda")


def test_the_table_says_its_endings():
    assert formats.YODA_ENDINGS == tuple(e for e, k in formats.ENDINGS.items() if k == "yoda")
    assert formats.said().endswith(f" or {list(formats.ENDINGS)[-1]}")
    assert formats.glob() == "@(" + "|".join(f"*{e}" for e in formats.ENDINGS) + ")"


def test_an_h5_file_is_yoda_read_as_it_is():
    assert formats.is_yoda("a.yoda.h5") and ".yoda.h5" in formats.YODA_ENDINGS


def test_an_h5_files_text_is_yodas(scratch):
    """P1.3: the runner's questions of text are asked of a .yoda.h5 file through YODA."""
    import yoda
    from runner import hepfiles
    h = yoda.Histo1D(2, 0.0, 2.0, "/A/d01-x01-y01")
    h.fill(0.5)
    path = scratch / "a.yoda.h5"
    yoda.write([h], str(path))
    assert hepfiles.objects(path) == ["/A/d01-x01-y01"]


def test_an_h5_file_yoda_cannot_read_is_refused_with_its_words(scratch, monkeypatch):
    """P1.4: a YODA without HDF5 (here, YODA's reader raising as such a build does) is refused, the option named."""
    import yoda
    from runner import hepfiles
    from runner.errors import HeimdallError

    def unreadable(path, *args, **kwargs):
        raise RuntimeError(f"cannot read {path}: no HDF5 support")
    monkeypatch.setattr(yoda, "read", unreadable)
    path = scratch / "b.yoda.h5"
    path.write_bytes(b"\x89HDF")
    with pytest.raises(HeimdallError, match="YODA cannot read this .yoda.h5: cannot read") as said:
        hepfiles.yoda_text(path)
    assert "HAVE_HDF5" in said.value.hint and "hdf5" in said.value.hint


def test_rivets_reference_may_be_h5(scratch, monkeypatch):
    """P1.3: `rivet:<Analysis>` finds <analysis>.yoda.h5 where no .yoda or .yoda.gz is."""
    from runner import plot_data
    (scratch / "ref").mkdir()
    (scratch / "ref" / "X_2020_I1.yoda.h5").write_bytes(b"")
    monkeypatch.setenv("RIVET_DATA_PATH", str(scratch / "ref"))
    assert plot_data.rivet_reference("X_2020_I1") == scratch / "ref" / "X_2020_I1.yoda.h5"
