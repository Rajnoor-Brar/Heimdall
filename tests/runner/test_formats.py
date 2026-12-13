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


# ── P3.1: HEPData's submission format ─────────────────────────────────────────────────────────────────────────

SUBMISSION = """\
---
comment: a test record
---
name: Table 1
description: a spectrum
keywords: []
data_file: data1.yaml
---
name: Table 2
description: a map
keywords: []
data_file: data2.yaml
---
name: Table 3
description: a second spectrum
keywords: []
data_file: data3.yaml
"""

DATA1 = """\
independent_variables:
- header: {name: E_T, units: GeV}
  values:
  - {low: 0, high: 1}
  - {low: 1, high: 2}
  - {low: 3, high: 4}
  - {low: 4, high: .inf}
dependent_variables:
- header: {name: sigma}
  values:
  - value: 10
    errors:
    - {symerror: 1, label: stat}
    - {asymerror: {plus: 0.5, minus: -0.25}, label: sys}
  - value: '-'
  - value: 20
    errors:
    - {symerror: 10%, label: stat}
    - {asymerror: {plus: '', minus: -2}, label: sys}
  - value: 1
- header: {name: other}
  qualifiers:
  - {name: Custom Rivet identifier, value: d09-x01-y01}
  values:
  - {value: 1}
  - {value: 2}
  - {value: 3}
  - {value: 4}
"""

DATA2 = """\
independent_variables:
- header: {name: x}
  values: [{low: 0, high: 1}]
- header: {name: y}
  values: [{low: 0, high: 1}]
dependent_variables:
- header: {name: z}
  values: [{value: 1}]
"""

DATA3 = """\
independent_variables:
- header: {name: x}
  values: [{value: 0.5}]
dependent_variables:
- header: {name: z}
  values: [{value: 1}]
"""


def _submission(folder):
    folder.mkdir(parents=True)
    for name, text in [("submission.yaml", SUBMISSION), ("data1.yaml", DATA1), ("data2.yaml", DATA2),
                       ("data3.yaml", DATA3)]:
        (folder / name).write_text(text, encoding="utf-8")
    return folder


def _check(objects, skipped, record):
    by = {o.path(): o for o in objects}
    assert list(by) == [f"/REF/{record}/d01-x01-y01", f"/REF/{record}/d09-x01-y01"]
    e = by[f"/REF/{record}/d01-x01-y01"]
    assert [(b.xMin(), b.xMax()) for b in e.bins()] == [(0, 1), (1, 2), (2, 3), (3, 4)]
    assert e.bin(1).val() == 10 and math.isnan(e.bin(2).val()) and math.isnan(e.bin(3).val()) and e.bin(4).val() == 20
    assert tuple(abs(x) for x in e.bin(1).errDownUp("sys")) == (0.25, 0.5)
    assert tuple(abs(x) for x in e.bin(4).errDownUp("stat")) == pytest.approx((2.0, 2.0))     # 10% of 20
    assert tuple(abs(x) for x in e.bin(4).errDownUp("sys")) == (2.0, 0.0)                     # '' a missing side
    assert all(b.hasSource("stat") for b in e.bins())                                         # the split stays
    assert any("Table 2" in s and "2 independent" in s for s in skipped)
    assert any("Table 3" in s and "points" in s for s in skipped)
    assert any("infinite edge" in s for s in skipped)


def test_a_hepdata_folder_is_read(scratch):
    folder = _submission(scratch / "ins1v2")
    assert formats.is_hepdata(folder) and formats.record_of(folder) == "ins1v2"
    _check(*formats.hepdata_objects(folder), "ins1v2")


def test_a_hepdata_archive_is_read_in_place(scratch):
    import tarfile
    import zipfile
    folder = _submission(scratch / "src")
    with zipfile.ZipFile(scratch / "ins1v2.zip", "w") as z:
        for p in folder.iterdir():
            z.write(p, f"HEPData-ins1-v2-yaml/{p.name}")
    _check(*formats.hepdata_objects(scratch / "ins1v2.zip"), "ins1v2")
    with tarfile.open(scratch / "ins1v3.tar.gz", "w:gz") as t:
        for p in folder.iterdir():
            t.add(p, p.name)
    _check(*formats.hepdata_objects(scratch / "ins1v3.tar.gz"), "ins1v3")
    assert sorted(p.name for p in scratch.iterdir()) == ["ins1v2.zip", "ins1v3.tar.gz", "src"]   # nothing unpacked


def test_a_single_file_submission_is_read(scratch):
    import yaml
    tables = [yaml.safe_load(t) for t in (DATA1, DATA2, DATA3)]
    docs = [{"comment": "one file"}] + [{"name": f"Table {i}", **t} for i, t in enumerate(tables, 1)]
    path = scratch / "ins1v1.yaml"
    path.write_text(yaml.safe_dump_all(docs), encoding="utf-8")
    _check(*formats.hepdata_objects(path), "ins1v1")


def test_a_hepdata_submission_that_cannot_be_read_is_refused(scratch):
    from runner.errors import HeimdallError
    folder = _submission(scratch / "ins2")
    (folder / "data2.yaml").unlink()
    with pytest.raises(HeimdallError, match="'data2.yaml' is missing"):
        formats.hepdata_objects(folder)
    (folder / "data2.yaml").write_text(DATA2, encoding="utf-8")
    (folder / "data1.yaml").write_text(DATA1.replace("  - value: 1\n- header", "- header"), encoding="utf-8")
    with pytest.raises(HeimdallError, match=r"column 1 has 3 values for 4 bins \(table 'Table 1'\)"):
        formats.hepdata_objects(folder)


def test_a_hepdata_archive_is_converted_as_reference_data(scratch):
    import yoda
    folder = _submission(scratch / "ins1v2")
    made = formats.as_yoda(folder, scratch / "cache")
    assert list(yoda.read(str(made))) == ["/REF/ins1v2/d01-x01-y01", "/REF/ins1v2/d09-x01-y01"]


def test_a_record_rivet_has_takes_the_analysis_names(scratch, monkeypatch):
    """A record the stack's Rivet has an analysis of names its objects by the analysis, as HEPData's own YODA export
    does; the converted file follows; a record of two analyses keeps its own name, said."""
    import yoda
    from runner import hepfiles
    rivet = scratch / "rivet"
    rivet.mkdir()
    (rivet / "ZEUS_2012_I1.info").write_text("Name: ZEUS_2012_I1\nInspireID: 1\n", encoding="utf-8")
    (rivet / "H1_2000_I1.info").write_text("Name: H1_2000_I1\nInspireID: 10\n", encoding="utf-8")   # not record 1's
    monkeypatch.setattr(hepfiles, "rivet_dirs", lambda: (rivet,))
    folder = _submission(scratch / "ins1v2")
    assert formats.ref_name(folder) == "ZEUS_2012_I1" and formats.record_of(folder) == "ins1v2"
    _check(*formats.hepdata_objects(folder), "ZEUS_2012_I1")
    assert list(yoda.read(str(formats.as_yoda(folder, scratch / "cache")))) == [
        "/REF/ZEUS_2012_I1/d01-x01-y01", "/REF/ZEUS_2012_I1/d09-x01-y01"]
    (rivet / "ZEUS_2012_I1_B.info").write_text("Name: ZEUS_2012_I1_B\nInspireID: 1\n", encoding="utf-8")
    (rivet / "ZEUS_2012_I1_B.info").rename(rivet / "ZEUS_2013_I1.info")
    objects, skipped = formats.hepdata_objects(folder)
    assert objects[0].path() == "/REF/ins1v2/d01-x01-y01"
    assert "ins1v2 is Rivet's ZEUS_2012_I1, ZEUS_2013_I1: its objects keep the record's name" in skipped
    assert list(yoda.read(str(formats.as_yoda(folder, scratch / "cache"))))[0] == "/REF/ins1v2/d01-x01-y01"   # again


# ── P3.2: hepdata: map values ─────────────────────────────────────────────────────────────────────────────────

def test_a_hepdata_value_names_its_record_and_object():
    from runner import plot_data
    assert plot_data.hepdata_value("hepdata:ins1v2/d01-x01-y01") == ("ins1v2", "d01-x01-y01")
    assert plot_data.hepdata_value("hepdata:ins1v2") is None and plot_data.hepdata_value("/REF/A/d01") is None


def test_a_hepdata_record_is_found_under_datasets_or_refused_with_the_fetch(scratch, monkeypatch):
    from types import SimpleNamespace

    from runner import paths, plot_data
    from runner.errors import HeimdallError
    monkeypatch.setattr(paths, "datasets_root", lambda: scratch / "datasets")
    errand = SimpleNamespace(path=scratch / "e.toml", assignment="")
    with pytest.raises(HeimdallError, match="no HEPData record ins1v2") as refused:
        plot_data.hepdata_record("ins1v2", errand)
    assert refused.value.hint == "heimdall utils hepdata ins1v2 fetches it"
    folder = _submission(scratch / "datasets" / "hepdata" / "ins1v2")
    assert plot_data.hepdata_record("ins1v2", errand) == folder
    (scratch / "datasets" / "hepdata" / "ins1v2.zip").write_bytes(b"PK")
    assert plot_data.hepdata_record("ins1v2", errand).name == "ins1v2.zip"        # the archive first


def test_a_map_of_hepdata_values_needs_no_file(scratch):
    from helpers import parse, raw
    from runner import plot_checks
    from runner.errors import HeimdallError
    plot_checks.validate(parse(raw(plot={"data": {"map": {"d01-x01-y01": "hepdata:ins1v2/d01-x01-y01"}}}), scratch))
    with pytest.raises(HeimdallError, match="a map but no file"):
        plot_checks.validate(parse(raw(plot={"data": {"map": {"d01": "hepdata:ins1v2/d01", "d02": "/REF/X/d02"}}}),
                                   scratch))


# ── P3.3: heimdall utils hepdata <record> ─────────────────────────────────────────────────────────────────────

def _served(body: bytes, name: str | None):
    """An answer as urllib's opener gives one (its real type, addinfourl), with HEPData's headers."""
    import email.message
    import io
    import urllib.response
    headers = email.message.Message()
    headers["Content-Length"] = str(len(body))
    if name:
        headers["Content-Disposition"] = f"attachment; filename={name}"
    return urllib.response.addinfourl(io.BytesIO(body), headers, "https://www.hepdata.net/x", 200)


def test_a_record_is_fetched_as_its_served_version(scratch):
    import hashlib
    asked, said = [], []

    def opener(url):
        asked.append(url)
        return _served(b"archive", "HEPData-ins1116258-v2-yaml.tar.gz")
    path, url, sha = formats.fetch_hepdata("ins1116258", scratch / "hepdata", opener=opener, out=said.append)
    assert asked == ["https://www.hepdata.net/record/ins1116258?format=yaml"]
    assert path == scratch / "hepdata" / "ins1116258v2.tar.gz" and path.read_bytes() == b"archive"
    assert url == "https://www.hepdata.net/record/ins1116258?format=yaml&version=2"
    assert sha == hashlib.sha256(b"archive").hexdigest()
    assert said == ["HEPData ins1116258: ins1116258v2.tar.gz, 0.0 kB"]
    assert formats.hepdata_url("ins1v3") == "https://www.hepdata.net/record/ins1?format=yaml&version=3"


def test_heimdall_asks_as_itself(scratch, monkeypatch):
    """HEPData answers urllib's own User-Agent with 403: every fetch sends Heimdall's, by default."""
    import urllib.request
    from runner import setup
    asked = []

    def urlopen(request, timeout):
        asked.append((request.full_url, request.get_header("User-agent"), timeout))
        return _served(b"archive", "HEPData-ins1116258-v1-yaml.tar.gz")
    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(setup, "revision", lambda root=None: "0123456789abcdef")
    formats.fetch_hepdata("ins1116258", scratch / "hepdata", opener=setup.open_url, out=lambda _: None)
    assert asked == [("https://www.hepdata.net/record/ins1116258?format=yaml", "Heimdall/0123456789ab", 60)]
    monkeypatch.setattr(setup, "revision", lambda root=None: "")
    assert setup.user_agent() == "Heimdall/local"


@pytest.mark.parametrize("record,name,said", [
    ("ins1116258", None, "is not its YAML archive"),
    ("ins1116258", "HEPData-ins999-v1-yaml.tar.gz", "is not its YAML archive"),
    ("1116258", "HEPData-ins1116258-v1-yaml.tar.gz", "is not a HEPData record"),
])
def test_an_answer_that_is_not_the_record_is_refused(scratch, record, name, said):
    from runner.errors import HeimdallError
    with pytest.raises(HeimdallError, match=said):
        formats.fetch_hepdata(record, scratch, opener=lambda url: _served(b"x", name), out=lambda _: None)
    assert not list(scratch.glob("*.tar.gz"))


def test_a_fetched_record_is_listed_in_datasets_toml(scratch):
    import tomllib

    from runner import setup
    from runner.errors import HeimdallError
    (scratch / "datasets.toml").write_text('# kept\n[files."a.yoda"]\nurl = "u"\nsha256 = "s"\n', encoding="utf-8")
    said = setup.list_dataset(scratch, "hepdata/ins1v2.tar.gz", "https://h/ins1?format=yaml&version=2", "ab")
    assert "lists datasets/hepdata/ins1v2.tar.gz" in said
    text = (scratch / "datasets.toml").read_text(encoding="utf-8")
    assert text.startswith("# kept\n") and tomllib.loads(text)["files"]["hepdata/ins1v2.tar.gz"]["sha256"] == "ab"
    assert "already" in setup.list_dataset(scratch, "hepdata/ins1v2.tar.gz", "u", "ab")
    with pytest.raises(HeimdallError, match="with another sha256"):
        setup.list_dataset(scratch, "hepdata/ins1v2.tar.gz", "u", "cd")


def test_a_record_named_without_its_version_is_its_latest_saved(scratch, monkeypatch):
    from types import SimpleNamespace

    from runner import paths, plot_data
    monkeypatch.setattr(paths, "datasets_root", lambda: scratch / "datasets")
    (scratch / "datasets" / "hepdata").mkdir(parents=True)
    for v in (2, 10):
        (scratch / "datasets" / "hepdata" / f"ins1v{v}.tar.gz").write_bytes(b"")
    errand = SimpleNamespace(path=scratch / "e.toml", assignment="")
    assert plot_data.hepdata_record("ins1", errand).name == "ins1v10.tar.gz"
    assert plot_data.hepdata_record("ins1v2", errand).name == "ins1v2.tar.gz"


# ── P4.1: ROOT's classes ──────────────────────────────────────────────────────────────────────────────────────

def _root_file(path):
    import numpy as np
    import uproot
    from uproot.writing.identify import to_TAxis, to_TProfile
    with uproot.recreate(path) as file:
        file["ANA/d01"] = (np.array([4.0, 9.0]), np.array([0.0, 1.0, 3.0]))
        file["ANA/map"] = (np.array([[1.0, 2.0], [3.0, 4.0]]), np.array([0.0, 1.0, 2.0]), np.array([0.0, 10.0, 20.0]))
        file["RAW/ANA/d01"] = (np.array([4.0, 9.0]), np.array([0.0, 1.0, 3.0]))
        axis = to_TAxis("xaxis", "", 2, 0.0, 2.0)
        file["ANA/prof"] = to_TProfile(               # bins 1, 2: sumw 2, 4; sumwy 4, 20; sumwy2 10, 104
            "prof", "", data=np.array([0, 2, 4, 0], "f8"), fEntries=6.0, fTsumw=6.0, fTsumw2=6.0, fTsumwx=6.0,
            fTsumwx2=8.0, fTsumwy=24.0, fTsumwy2=114.0, fSumw2=np.array([0, 10, 104, 0], "f8"), fXaxis=axis,
            fBinEntries=np.array([0, 2, 4, 0], "f8"), fBinSumw2=np.array([0, 2, 4, 0], "f8"))
        file["note"] = "a string"
    return path


def test_a_root_files_classes_are_yodas(scratch):
    pytest.importorskip("uproot")
    objects, skipped = formats.root_objects(_root_file(scratch / "a.root"))
    by = {o.path(): o for o in objects}
    assert sorted(by) == ["/ANA/d01", "/ANA/map", "/ANA/prof"]                    # /RAW left out
    h = by["/ANA/d01"]
    assert h.type() == "Estimate1D" and [b.val() for b in h.bins()] == [4.0, 9.0]
    assert tuple(abs(x) for x in h.bin(1).errDownUp("stat")) == (2.0, 2.0)
    assert by["/ANA/map"].type() == "Estimate2D" and by["/ANA/map"].binAt(1.5, 5.0).val() == 3.0
    assert by["/ANA/prof"].type() == "Estimate1D"
    assert skipped == ["/note is a TObjString: not converted"]
    [wide] = [o for o in formats.root_objects(scratch / "a.root", divide_width=True, select=["d01"])[0]]
    assert [b.val() for b in wide.bins()] == [4.0, 4.5]                         # the second bin is 2 wide


def test_a_root_member_is_its_estimates(scratch):
    pytest.importorskip("uproot")
    import yoda
    from runner import plot_data
    made = plot_data.assembled("A", [_root_file(scratch / "a.root")], scratch / "pages")
    assert yoda.read(str(made))["/ANA/d01"].type() == "Estimate1D"


def test_a_root_graph_is_a_scatter(scratch):
    import numpy as np
    ROOT = pytest.importorskip("ROOT")
    made = scratch / "graph.root"
    file = ROOT.TFile(str(made), "RECREATE")
    graph = ROOT.TGraphAsymmErrors(2, np.array([1.0, 3.0]), np.array([5.0, 7.0]), np.array([0.5, 1.0]),
                                   np.array([0.5, 1.0]), np.array([0.1, 0.2]), np.array([0.3, 0.4]))
    graph.Write("curve")
    file.Close()
    [scatter], _ = formats.root_objects(made)
    assert [(p.x(), *p.xErrs(), p.y(), *p.yErrs()) for p in scatter.points()] == \
        [(1.0, 0.5, 0.5, 5.0, 0.1, 0.3), (3.0, 1.0, 1.0, 7.0, 0.2, 0.4)]
