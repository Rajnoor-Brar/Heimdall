# P6 · The explorer's chain in JS, held to Python (A14, Q7, U3, D5)

**P6.1 The re-weighing** (M).
- In `documents/web/heimdall.js`, plain functions (testable by Node, as round 43's): `overCategories(costs, name, weights)`, `overObjects(losses, name, weights)`, `rank(points, vetoes)`, for D5's means (`rms` with weights, as `chain._rms` computes it; `mean`; the power means of `stats/means.py`).
- Ties and NaN as Python: a point without a cost on an observable leaves that observable out of its mean, as `chain.over_categories` does.
- Check: `pytest -q tests/runner/test_documents_js.py`.
- Blocked by: P5.1.

**P6.2 The parity test** (S).
- Python writes fixtures (`tests/js/fixtures/explorer-*.json`, made by a test helper from built cubes: the default chain, weighted categories, weighted observables, each D5 mean, a veto) and the order and losses the chain gives for a set of weight changes.
- `tests/js/explorer.test.js` re-weighs each and asserts the same order and the losses to 1e-12 relative (Not yet specified, planned); `test_documents_js.py` runs it with Node, skipped naming Node when it is absent.
- A mutation (the rms's weights dropped) fails the test.
- Check: `pytest -q tests/runner/test_documents_js.py`.
- Blocked by: P6.1.
