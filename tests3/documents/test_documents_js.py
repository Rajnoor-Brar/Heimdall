"""heimdall.js's logic by Node's own tests (round 43 P3.3, W3, D20): `node --test tests/js/`, run when node is on PATH
(the base has it) and skipped, naming it, otherwise. Round 57 P6: the explorer's chain held to Python's, its fixtures
made here from chains ranked now (`explorer_fixtures`) and read by tests/js/explorer.test.js."""

from __future__ import annotations

import json
import math
import os
import shutil
import subprocess

import pytest

from support import REPO
from test_chain import OBSERVABLES, cube_rows

NODE = pytest.mark.skipif(shutil.which("node") is None, reason="node is not on PATH: heimdall.js's tests need it")


def node(test: str, env: dict | None = None) -> str:
    run = subprocess.run(["node", "--test", "--test-reporter=tap", str(REPO / "tests" / "js" / test)], capture_output=True,
                         text=True, encoding="utf-8", timeout=120, env={**os.environ, **(env or {})})
    assert run.returncode == 0, run.stdout + run.stderr
    return run.stdout


@NODE
def test_heimdall_js_passes_its_node_tests():
    out = node("heimdall.test.js")
    assert "# fail 0" in out and "# pass 10" in out, out


#: Each fixture: the set's [ranking], its recorded observable weights, and the weight changes the page is held to:
#: (category weights, observable weights), None keeping the recorded ones. The D5 means each appear.
CASES = {
    "default": ({}, None, [({"compatibility": 3.0}, None), ({"accuracy": 0.0, "normalisation": 2.0}, None),
                           (None, {OBSERVABLES[0]: 4.0, OBSERVABLES[2]: 0.0}), ({"compatibility": 0.5}, {OBSERVABLES[1]: 0.1})]),
    "weighted": ({"category_weights": {"compatibility": 2.0}}, {OBSERVABLES[3]: 3.0},
                 [({"compatibility": 1.0}, None), (None, {OBSERVABLES[3]: 1.0, OBSERVABLES[4]: 5.0})]),
    "linear-cubic": ({"over_categories": "linear", "over_objects": "cubic"}, None,
                     [({"accuracy": 3.0}, {OBSERVABLES[0]: 2.0})]),
    "max-linear": ({"over_categories": "max", "over_objects": "linear"}, None, [({"accuracy": 0.0}, {OBSERVABLES[4]: 0.0})]),
    "geometric-harmonic": ({"cost": "mad", "over_categories": "geometric", "over_objects": "harmonic"}, None,
                           [({"compatibility": 4.0}, {OBSERVABLES[1]: 3.0})]),
    "power-min": ({"cost": "mad", "over_categories": "power", "over_objects": "min"}, None,
                  [({"normalisation": 0.2}, {OBSERVABLES[0]: 0.0})]),
    "rms-max": ({"over_objects": "max"}, None, [({"compatibility": 2.0}, None)]),
    "veto": ({"gates": True}, None, [({"compatibility": 3.0}, {OBSERVABLES[2]: 2.0})]),
}


def _points(ranked) -> list[dict]:
    return [{"stratum": p.stratum, "point": p.point, "loss": None if p.loss != p.loss else p.loss, "rank": p.rank,
             "vetoed": p.vetoed} for p in ranked.points]


def explorer_fixtures(folder) -> list:
    """explorer-<case>.json under `folder`: the set's explorer.json and costs.csv rows as the stats stage writes them,
    and for each weight change the order and losses the chain itself gives (ranked again with those weights)."""
    from stats import chain, explorer, ranking
    rows, values = cube_rows()
    made = []
    for name, (table, weights, changes) in CASES.items():
        ranked = chain.rank(rows, ranking.settings_of(table), weights, values)
        explorer.write(folder, ranked)
        data = json.loads((folder / explorer.EXPLORER).read_text(encoding="utf-8"))
        assert data["follows"], (name, data["why"])
        cases = []
        for category_weights, observable_weights in changes:
            moved_c = {**data["category_weights"], **(category_weights or {})}
            moved_w = {**data["weights"], **(observable_weights or {})}
            truth = chain.rank(rows, ranking.settings_of({**table, "category_weights": moved_c}), moved_w, values)
            cases.append({"category_weights": moved_c, "weights": moved_w, "expect": _points(truth)})
        fixture = folder / f"explorer-{name}.json"
        fixture.write_text(json.dumps({"name": name, "data": data, "costs": explorer.read_costs(folder / explorer.COSTS),
                                       "recorded": _points(ranked), "cases": cases}), encoding="utf-8")
        made.append(fixture)
    return made


@NODE
def test_the_explorers_chain_is_pythons_to_1e_12(scratch):
    """P6.2: each fixture's set re-weighed by heimdall.js gives the chain's order and losses (1e-12 relative)."""
    folder = scratch / "explorer"
    folder.mkdir()
    made = explorer_fixtures(folder)
    assert any(p["vetoed"] for p in json.loads(made[-1].read_text(encoding="utf-8"))["recorded"])     # a veto held
    out = node("explorer.test.js", {"HEIMDALL_EXPLORER_FIXTURES": str(folder)})
    assert "# fail 0" in out and f"# pass {len(CASES) + 2}" in out, out


GROUP = {"pair": [OBSERVABLES[0], OBSERVABLES[1]]}


@NODE
def test_the_explorers_views_and_snippet_are_the_chains(scratch):
    """P7.2, P7.3: from a page's own data, Node's standing at the recorded weights is the recorded order; the duet's
    cells, an observable's board and a brushed parallel axis are Python's; and the snippet for a weight change (a
    category, a group, an observable), read as [stats.sets.s] reads it, ranks as the page does."""
    import tomllib
    from documents import explorer as dexplorer
    from stats import chain, explorer, ranking, spec
    rows, values = cube_rows()
    folder = scratch / "explorer-page"
    numbers = folder / "numbers"
    numbers.mkdir(parents=True)
    weights = spec.group_weights(spec.StatSet("s", groups=tuple((g, tuple(m)) for g, m in GROUP.items())), OBSERVABLES)
    ranked = chain.rank(rows, ranking.settings_of({"gates": True}), weights, values)
    explorer.write(numbers, ranked, GROUP)
    data = dexplorer.payload(numbers, "s", "", values, {}, [])
    (folder / "page.json").write_text(json.dumps(data), encoding="utf-8")
    shown = [p for p in ranked.points if not p.vetoed and p.loss == p.loss]
    best = {}
    for p in shown:
        key = f"{values[p.point]['generator']}|{values[p.point]['pdf']}"
        best[key] = min(best.get(key, math.inf), p.loss)
    board = sorted(((o.loss, o.point) for o in ranked.observations if o.page == OBSERVABLES[2] and o.loss == o.loss))
    pdfs = sorted({v["pdf"] for v in values.values()})
    (folder / "expect.json").write_text(json.dumps({
        "duet": best, "board": [p for _, p in board],
        "brushed": sorted(p.point for p in ranked.points if p.loss == p.loss and pdfs.index(values[p.point]["pdf"]) <= 1)}),
        encoding="utf-8")
    out = node("explorer_page.test.js", {"HEIMDALL_EXPLORER_PAGE": str(folder)})
    assert "# fail 0" in out and "# pass 5" in out, out
    made = json.loads((folder / "made.json").read_text(encoding="utf-8"))
    stats = tomllib.loads(made["snippet"])["stats"]
    stats["sets"]["s"]["groups"] = GROUP                          # the set's own, which the snippet leaves as they are
    sets, _ = spec.sets_of(stats)
    one = sets["s"]
    again = chain.rank(rows, ranking.settings_of({"gates": True, **one.ranking}), spec.group_weights(one, OBSERVABLES), values)
    assert [p.point for p in again.points] == made["order"]
    assert all(abs(p.loss - loss) <= 1e-12 * abs(loss) for p, loss in zip(again.points, made["losses"]) if loss is not None)
