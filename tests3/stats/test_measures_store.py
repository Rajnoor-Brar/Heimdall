"""runner/measures.py (round 42 P2.1, S-4, S-5): every (point, observable, lens) measured once, as one pool job a
point: a rerun measures nothing, a new point only itself, a changed measure code every point, and one worker or six
write the same bytes."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from painter.draw import pool
from painter.draw.graph import Graph
from plots import measures
from core.primitives.errors import HeimdallError
from stats.lens import Lens

EDGES = [0.0, 1.0, 2.0, 3.0, 4.0]


def a_yoda(where: Path, name: str, values: list[float], path: str = "/ana/d01-x01-y01", also: str = "") -> Path:
    """A YODA text file holding `path` (and `also`) on EDGES with `values`, as Rivet writes an Estimate1D."""
    def block(obj: str) -> str:
        rows = "".join(f"{v:.6e}\t-{0.1 * v:.6e}\t{0.1 * v:.6e}\t\n" for v in values)
        return (f"BEGIN YODA_ESTIMATE1D_V3 {obj}\nPath: {obj}\nType: Estimate1D\n---\n"
                f"Edges(A1): [{', '.join(f'{e:.6e}' for e in EDGES)}]\nErrorLabels: [\"\"]\n"
                f"nan\t---\t---\t\n{rows}nan\t---\t---\t\nEND YODA_ESTIMATE1D_V3\n")
    out = where / f"{name}.yoda"
    out.write_text(block(path) + (block(also) if also else ""), encoding="utf-8")
    return out


@pytest.fixture
def run(scratch):
    folder = scratch / "yodas"
    folder.mkdir()
    data = a_yoda(folder, "data", [2.0, 3.0, 4.0, 5.0], path="/REF/ana/d01-x01-y01")
    points = {f"p{i}": a_yoda(folder, f"p{i}", [1.0 + i, 2.0, 3.0 + i, 4.0], also="/ana/d02-x01-y01") for i in range(4)}
    return measures.Run(points, scratch / "cache", data=lambda short: (str(data), f"/REF/ana/{short}")
                        if short == "d01-x01-y01" else None)


def measured(run, lenses=(Lens(),), stats=None, workers=2):
    chosen = measures.observables(run, stats)
    listed = measures.listed(run, list(lenses), chosen)
    outcome = pool.run(Graph(listed.jobs), workers=workers, stamps=listed.stamps)
    assert listed.finish(outcome) == 0, outcome
    return outcome


def ran(outcome) -> set:
    """The jobs measured: done, not kept."""
    return set(outcome.done) - set(outcome.kept)


def files(run) -> dict:
    root = measures.folder_of(run)
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(root.rglob("*.json"))
            if p.name not in ("stamps.json", "yoda.json")}


def test_a_point_is_measured_against_data_and_without_where_there_is_none(run):
    measured(run)
    entries = measures.read(run, Lens(), "p1")
    d01, d02 = entries["ana/d01-x01-y01"], entries["ana/d02-x01-y01"]
    assert d01["reference"] == f"data:{run.data('d01-x01-y01')[0]}#/REF/ana/d01-x01-y01" and d01["compared"] == 4
    assert d01["chi2"] > 0 and len(d01["measured"]) == 4 and len(d01["key"]) == 64
    assert d02["reference"] == "ensemble:all" and d02["set_level"] and "measured" not in d02
    assert [row[:2] for row in d02["curve"]] == [[0.0, 1.0], [1.0, 2.0], [2.0, 3.0], [3.0, 4.0]] and d02["bins"] == 4


def test_a_rerun_measures_nothing_and_a_new_point_only_itself(run):
    first = measured(run)
    assert len(ran(first)) == 4
    before = files(run)
    again = measured(run)
    assert (len(ran(again)), len(again.kept)) == (0, 4) and files(run) == before
    run.points["p9"] = a_yoda(Path(run.points["p0"]).parent, "p9", [9.0, 2.0, 3.0, 4.0], also="/ana/d02-x01-y01")
    grown = measured(run)
    assert ran(grown) == {"measure:p9"} and len(grown.kept) == 4
    del run.points["p9"]
    measured(run)
    assert not any("p9" in name for name in files(run))


def test_a_changed_yoda_or_lens_measures_again_and_a_changed_code_measures_all(run, monkeypatch):
    measured(run)
    a_yoda(Path(run.points["p2"]).parent, "p2", [7.0, 7.0, 7.0, 7.0], also="/ana/d02-x01-y01")
    assert ran(measured(run)) == {"measure:p2"}
    shape = Lens(name="shape", normalise="area")
    both = measured(run, lenses=(Lens(), shape))
    assert len(ran(both)) == 4 and any(name.startswith(shape.key[:16]) for name in files(run))
    monkeypatch.setattr(measures, "code_hash", lambda: "another")
    assert len(ran(measured(run, lenses=(Lens(), shape)))) == 4


def test_one_worker_or_six_write_the_same_bytes(run, scratch):
    measured(run, workers=1)
    one = files(run)
    for path in measures.folder_of(run).rglob("*"):
        if path.is_file():
            path.unlink()
    measured(run, workers=6)
    assert files(run) == one and one


def test_its_numbers_are_17_digits_and_the_key_moves_with_the_reference(run):
    measured(run)
    text = (measures.folder_of(run) / Lens().key[:16] / "p0.json").read_text(encoding="utf-8")
    body = json.loads(text)
    assert body["lens"]["name"] == "drawn" and body["lens_key"] == Lens().key
    key = body["observables"]["ana/d01-x01-y01"]["key"]
    none = measured(run, lenses=(Lens(reference="none"),))
    assert len(ran(none)) == 4
    other = measures.read(run, Lens(reference="none"), "p0")["ana/d01-x01-y01"]
    assert other["key"] != key and other["reference"] == "" and other["compared"] == 0


def test_a_region_is_an_observable_of_its_own_and_a_wrong_one_is_refused(run):
    stats = {"objects": ["d01-*"], "observables": {"d01@low": {"object": "d01-x01-y01", "window": [0.0, 2.0]}}}
    chosen = measures.observables(run, stats)
    assert [o.name for o in chosen] == ["ana/d01-x01-y01", "d01@low"] and chosen[1].window == (0.0, 2.0)
    measured(run, stats=stats)
    entries = measures.read(run, Lens(), "p0")
    assert entries["d01@low"]["compared"] == 2 and entries["ana/d01-x01-y01"]["compared"] == 4
    with pytest.raises(HeimdallError, match="names 0 object"):
        measures.observables(run, {"observables": {"x@a": {"object": "d09-x01-y01", "window": [0.0, 1.0]}}})
    with pytest.raises(HeimdallError, match="lo < hi"):
        measures.observables(run, {"observables": {"x@a": {"object": "d01-x01-y01", "window": [2.0, 1.0]}}})


def test_an_errand_file_holds_regions(scratch):
    from helpers import parse, raw
    data = raw()
    data["stats"] = {"observables": {"d01@low": {"object": "d01-x01-y01", "window": [0.0, 5.0]}}}
    assert parse(data, scratch).stats["observables"]["d01@low"]["window"] == [0.0, 5.0]


def test_the_job_that_shapes_an_entry_is_in_its_key_and_the_listing_is_not(run, scratch, monkeypatch):
    """Round 44 P0.2: measure_job.py (measure_point, _numbers, _exact) is in measures.CODE, so a change to it measures
    every point again; measures.py (the listing and the sets) is not, so a change to it measures none."""
    from core.primitives.paths import heimdall_root
    root = scratch / "checkout"
    for rel in (*measures.CODE, "plots/measures.py"):
        (root / "framework3" / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / "framework3" / rel).write_bytes((heimdall_root() / "framework3" / rel).read_bytes())
    monkeypatch.setattr(measures, "heimdall_root", lambda: root)
    measured(run)
    job, listing = root / "framework3" / "plots" / "measure_job.py", root / "framework3" / "plots" / "measures.py"
    listing.write_text(listing.read_text(encoding="utf-8") + "\n# moved\n", encoding="utf-8")
    assert ran(measured(run)) == set()
    job.write_text(job.read_text(encoding="utf-8") + "\n# moved\n", encoding="utf-8")
    assert ran(measured(run)) == {f"measure:p{i}" for i in range(4)}
