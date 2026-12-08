"""The files plot reads, by their ending (round 51, runner/formats.py, doc:live-formats)."""

from __future__ import annotations

import math
import re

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


# ── P2.1: CSV and TSV tables ───────────────────────────────────────────────────────────────────────────────────

def _table(scratch, name, text):
    path = scratch / name
    path.write_text(text, encoding="utf-8")
    return path


def _bins(estimate):
    return [(b.xMin(), b.xMax(), b.val(), b.errDownUp("")) for b in estimate.bins()]


def test_a_csv_with_one_error_is_one_object_named_by_its_stem(scratch):
    path = _table(scratch, "nnlo.csv", "# theory\nxlow,xhigh,y,err\n0,1,2.0,0.5\n1,3,4.0,1\n")
    [e] = formats.table_objects(path)
    assert e.path() == "/nnlo"
    assert [(lo, hi, y) for lo, hi, y, _ in _bins(e)] == [(0, 1, 2.0), (1, 3, 4.0)]
    assert [tuple(abs(x) for x in b.errDownUp("")) for b in e.bins()] == [(0.5, 0.5), (1.0, 1.0)]


def test_a_tsv_splits_on_tabs_with_asymmetric_errors_and_sources(scratch):
    path = _table(scratch, "a.tsv", "xlow\txhigh\ty\terr_stat\terr_sys+\terr_sys-\n0\t1\t2\t0.1\t0.4\t0.3\n")
    [e] = formats.table_objects(path)
    b = e.bin(1)
    assert tuple(abs(x) for x in b.errDownUp("stat")) == (0.1, 0.1)
    assert tuple(abs(x) for x in b.errDownUp("sys")) == (0.3, 0.4)
    assert b.hasSource("stat")


def test_a_path_column_makes_several_objects_and_a_gap_is_an_unset_bin(scratch):
    path = _table(scratch, "t.csv", "path,xlow,xhigh,y,err+,err-\n/A/x,0,1,1,0.2,0.1\nB,0,1,5,1,1\n/A/x,2,3,3,0.2,0.1\n")
    a, b = formats.table_objects(path)
    assert (a.path(), b.path()) == ("/A/x", "/B")
    assert [(lo, hi) for lo, hi, _, _ in _bins(a)] == [(0, 1), (1, 2), (2, 3)]
    assert a.bin(1).val() == 1 and a.bin(3).val() == 3 and math.isnan(a.bin(2).val())
    assert a.bin(2).errDownUp("") == (0.0, 0.0)


@pytest.mark.parametrize("text,said", [
    ("0,1,2\n", "no header row naming xlow, xhigh, y"),
    ("xlow,xhigh,y,width\n0,1,2,3\n", "unknown column 'width'"),
    ("xlow,xhigh,y\n0,,2\n", "no value in 'xhigh'"),
    ("xlow,xhigh,y\n0,1,two\n", "'two' in 'y' is not a number"),
    ("xlow,xhigh,y\n0,2,1\n1,3,1\n", "overlaps or precedes"),
    ("xlow,xhigh,y\n2,1,1\n", "is not above xlow"),
    ("xlow,xhigh,y,err+\n0,1,1,1\n", "'err+' without 'err-'"),
])
def test_a_table_that_cannot_be_read_is_refused_naming_its_line(scratch, text, said):
    from runner.errors import HeimdallError
    path = _table(scratch, "bad.csv", "# a comment\n" + text)
    with pytest.raises(HeimdallError, match=re.escape(said)) as refused:
        formats.table_objects(path)
    line = 2 if said.startswith(("no header", "unknown", "'err+'")) else (4 if "overlaps" in said else 3)
    assert refused.value.where == f"{path}:{line}"


def test_a_table_is_foreign():
    assert formats.kind("a.csv") == formats.kind("a.tsv") == "foreign"


# ── P2.2: converted once ───────────────────────────────────────────────────────────────────────────────────────

def test_a_yoda_file_is_read_as_it_is(scratch):
    path = scratch / "a.yoda"
    path.write_text("", encoding="utf-8")
    assert formats.as_yoda(path, scratch / "cache") == path.resolve()
    assert not (scratch / "cache").exists()


def test_a_table_is_converted_once_and_again_when_it_changes(scratch):
    import os

    import yoda
    path = _table(scratch, "nnlo.csv", "xlow,xhigh,y,err_stat\n0,1,2,0.5\n")
    made = formats.as_yoda(path, scratch / "cache")
    assert made.parent == scratch / "cache" and made.name.startswith("nnlo.") and made.suffix == ".yoda"
    [e] = yoda.read(str(made)).values()
    assert e.path() == "/nnlo" and e.bin(1).val() == 2 and e.bin(1).hasSource("stat")
    before = made.stat().st_mtime_ns
    assert formats.as_yoda(path, scratch / "cache") == made and made.stat().st_mtime_ns == before
    path.write_text("xlow,xhigh,y,err_stat\n0,1,7,0.5\n", encoding="utf-8")
    os.utime(path, ns=(before + 10**9, before + 10**9))
    assert formats.as_yoda(path, scratch / "cache") == made
    assert next(iter(yoda.read(str(made)).values())).bin(1).val() == 7


def test_two_tables_of_one_name_do_not_meet(scratch):
    (scratch / "x").mkdir(), (scratch / "y").mkdir()
    a = formats.as_yoda(_table(scratch / "x", "t.csv", "xlow,xhigh,y\n0,1,1\n"), scratch / "cache")
    b = formats.as_yoda(_table(scratch / "y", "t.csv", "xlow,xhigh,y\n0,1,2\n"), scratch / "cache")
    assert a != b


# ── P2.3: a table as reference data ───────────────────────────────────────────────────────────────────────────

def test_a_table_as_reference_data_is_read_through_its_conversion(scratch):
    from types import SimpleNamespace

    import yoda
    from runner import plot_data
    from runner.paths import cache_root
    path = _table(scratch, "nnlo.csv", "xlow,xhigh,y,err_stat\n0,1,2,0.5\n")
    errand = SimpleNamespace(path=scratch / "e.toml", assignment="")
    drawn = plot_data.data_source(str(path), errand)
    assert drawn.parent == cache_root() / "datasets" and list(yoda.read(str(drawn))) == ["/nnlo"]
    assert plot_data.data_source(str(path), errand, convert=False) == path        # what a plot document records


def test_reference_data_plot_cannot_read_is_refused(scratch):
    from types import SimpleNamespace

    from runner import plot_data
    from runner.errors import HeimdallError
    path = _table(scratch, "notes.txt", "x")
    with pytest.raises(HeimdallError, match="does not read this reference data file"):
        plot_data.data_source(str(path), SimpleNamespace(path=scratch / "e.toml", assignment=""))
