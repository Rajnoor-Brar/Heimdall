# P5 · The explorer's data (A14, D4)

**P5.1 `costs.csv` and `explorer.json`** (S).
- The stats stage writes, for each set, `numbers/costs.csv`: point, stratum, observable, category, cost (the chain's `o.categories`, `stats/chain.py:fill`), a row a (point, observable, category) with a cost.
- And `numbers/explorer.json`: the chain's `over_categories` and `over_objects` names, the category weights, each observable's recorded weight (groups split, `objects_by` applied, as the chain used it), each point's veto and why, the recorded order, and whether the page can follow the chain (U3: `aggregate` `rms`, no `debias`, no `trim`, strata not ranked apart, both means among D5's), with why not.
- The numbers stamp moves (the code in `stats/`): every set is measured once more when next run, saying so once.
- Acceptance: the loss the chain recorded for each point equals `over_objects` of `over_categories` over `costs.csv` with `explorer.json`'s weights, to 1e-12, in Python; a chain the page cannot follow names why.
- Check: `pytest -q tests/runner/test_stats_stage.py tests/runner/test_statstable.py tests/runner/test_chain.py tests/runner/test_analyses.py`.
- Files: `framework/stats/table.py` or a new `framework/stats/explorer.py` (the implementer's, said), `framework/runner/statstable.py`, tests, `docs/live/stats-folders.md`.
- Blocked by: P0.
