"""The Run table (round 42 P2.3, S-6): statistics/table/<lens>.csv, a row per (point, observable) from the store,
its intrinsic metrics only, rewritten only when a measurement or the metric list moved."""

from __future__ import annotations

import math
import time

from painter.draw import pool
from painter.draw.graph import Graph
from plots import measures
from stats import metrics, run_table as table
from stats.lens import Lens
from test_measures_store import a_yoda, run  # noqa: F401  (the fixture)

NAMES = ["chi2_ndf", "log_dev_shrunk", "consensus_dev", "tilt"]


def stored(run, lenses=(Lens(),)):
    listed = measures.listed(run, list(lenses), measures.observables(run, None))
    assert listed.finish(pool.run(Graph(listed.jobs), workers=2, stamps=listed.stamps)) == 0


def test_its_rows_are_the_stores_with_its_intrinsic_metrics(run, scratch):
    stored(run)
    target = scratch / "statistics" / "table" / "drawn.csv"
    assert measures.table(run, Lens(), NAMES, target)
    rows = table.read_run(target)
    held = [(p, o, e) for p, o, e in measures.entries(run, Lens()) if "measured" in e]
    assert [(r["point"], r["observable"]) for r in rows] == [(p, o) for p, o, _ in held] and len(rows) == 4
    for row, (_, _, entry) in zip(rows, held):
        assert row["chi2"] == entry["chi2"] and row["compared"] == entry["compared"] and row["reference"] == entry["reference"]
        assert not math.isnan(row["log_dev_shrunk"])
    assert "consensus_dev" not in rows[0] and metrics.REGISTRY["consensus_dev"].pool
    assert {"page", "stratum"}.isdisjoint(rows[0])


def test_it_is_rewritten_only_on_a_change(run, scratch):
    stored(run)
    target = scratch / "t" / "drawn.csv"
    assert measures.table(run, Lens(), NAMES, target)
    before = target.stat().st_mtime_ns
    time.sleep(0.01)
    assert not measures.table(run, Lens(), NAMES, target) and target.stat().st_mtime_ns == before
    assert measures.table(run, Lens(), NAMES[:2], target)                       # the metric list moved
    a_yoda(run.points["p0"].parent, "p0", [5.0, 5.0, 5.0, 5.0], also="/ana/d02-x01-y01")
    stored(run)
    assert measures.table(run, Lens(), NAMES[:2], target)                       # a measurement moved
    assert table.read_run(target)[0]["chi2"] != 0


def test_its_numbers_read_back_exactly(run, scratch):
    stored(run)
    target = scratch / "t" / "drawn.csv"
    measures.table(run, Lens(), NAMES, target)
    entry = measures.read(run, Lens(), "p3")["ana/d01-x01-y01"]
    row = next(r for r in table.read_run(target) if r["point"] == "p3")
    assert (row["area"], row["chi2"], row["ratio_sum"]) == (entry["area"], entry["chi2"], entry["ratio_sum"])


def test_it_is_rewritten_when_a_metrics_code_moves(run, scratch, monkeypatch):
    """Round 44 P0.2: the sidecar holds the sha256 of the metrics' code (table.RUN_CODE): a change to metrics.py
    rewrites the table though no key moved; an unchanged code keeps it."""
    stored(run)
    target = scratch / "t" / "drawn.csv"
    assert measures.table(run, Lens(), NAMES, target)
    assert not measures.table(run, Lens(), NAMES, target)
    assert "metrics.py" in table.RUN_CODE
    monkeypatch.setattr(table, "run_code", lambda: "another")
    assert measures.table(run, Lens(), NAMES, target)
    assert not measures.table(run, Lens(), NAMES, target)
