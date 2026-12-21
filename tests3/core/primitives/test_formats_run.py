"""The files plot reads, by their ending (round 51, runner/formats.py, doc:plots-data)."""

from __future__ import annotations

import math

import pytest

from core.primitives import formats


def test_rivets_reference_may_be_h5(scratch, monkeypatch):
    """P1.3: `rivet:<Analysis>` finds <analysis>.yoda.h5 where no .yoda or .yoda.gz is."""
    from plots import plot_data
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


# ── P2.2: converted once ───────────────────────────────────────────────────────────────────────────────────────


# ── P2.3: a table as reference data ───────────────────────────────────────────────────────────────────────────

def test_a_table_as_reference_data_is_read_through_its_conversion(scratch):
    from types import SimpleNamespace

    import yoda
    from plots import plot_data
    from core.primitives.paths import cache_root
    path = _table(scratch, "nnlo.csv", "xlow,xhigh,y,err_stat\n0,1,2,0.5\n")
    errand = SimpleNamespace(path=scratch / "e.toml", assignment="")
    drawn = plot_data.data_source(str(path), errand)
    assert drawn.parent == cache_root() / "datasets" and list(yoda.read(str(drawn))) == ["/nnlo"]
    assert plot_data.data_source(str(path), errand, convert=False) == path        # what a plot document records


def test_reference_data_plot_cannot_read_is_refused(scratch):
    from types import SimpleNamespace

    from plots import plot_data
    from core.primitives.errors import HeimdallError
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


# ── P3.2: hepdata: map values ─────────────────────────────────────────────────────────────────────────────────

def test_a_hepdata_value_names_its_record_and_object():
    from plots import plot_data
    assert plot_data.hepdata_value("hepdata:ins1v2/d01-x01-y01") == ("ins1v2", "d01-x01-y01")
    assert plot_data.hepdata_value("hepdata:ins1v2") is None and plot_data.hepdata_value("/REF/A/d01") is None


def test_a_hepdata_record_is_found_under_datasets_or_refused_with_the_fetch(scratch, monkeypatch):
    from types import SimpleNamespace

    from core.primitives import paths
    from plots import plot_data
    from core.primitives.errors import HeimdallError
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
    from plots import plot_checks
    from core.primitives.errors import HeimdallError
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


def test_heimdall_asks_as_itself(scratch, monkeypatch):
    """HEPData answers urllib's own User-Agent with 403: every fetch sends Heimdall's, by default."""
    import urllib.request
    from core.offices import setup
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


def test_a_fetched_record_is_listed_in_datasets_toml(scratch):
    import tomllib

    from core.offices import setup
    from core.primitives.errors import HeimdallError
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

    from core.primitives import paths
    from plots import plot_data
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


def test_a_root_member_is_its_estimates(scratch):
    pytest.importorskip("uproot")
    import yoda
    from plots import plot_data
    made = plot_data.assembled("A", [_root_file(scratch / "a.root")], scratch / "pages")
    assert yoda.read(str(made))["/ANA/d01"].type() == "Estimate1D"
