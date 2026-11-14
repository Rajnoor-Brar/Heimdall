# Phase 1 · `[plot.derived]`

Verified when: a plot document with `[plot.derived.beam1]` loads with a `beam1` quantity and each member's index into it; each refusal of R4 names its point and source; `[ranking].by = ["beam1"]` is refused.

### Step 1.1 · The schema and the loader (S)
- **Acceptance:**
  - R1, R2, R4. On the fixture's `energies` (`[E_p, E_e]`): `part = 1` gives values in first-appearance order with their tags and labels; `part = 0` the other beam; a member without the source gets no index.
  - Each refusal, including `{:02d}` on 27.5 and a non-list value, names the source and the value's tag.
  - `--style-sync` carries `[plot.derived]` into the Run's plot document (a test); the identity golden test passes.
  - `docs/live/derived-axes.md` begun.
- **Files:** `framework/schema/run.toml`, `framework/runner/config.py` (`Quantity` `:67`), `framework/runner/plotdoc.py` (after `_quantity_of` `:286` and the run-level quantities `:883-902`), `docs/live/derived-axes.md`, `docs/reference/` (regenerated); `tests/runner/test_derived_axes.py` (new).
- **Test seam:** `plotdoc.load` on a plot document written in the test's scratch from the fixture's quantities.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_derived_axes.py tests/runner/test_identity_golden.py tests/runner/test_docs.py`
- **Blocked by:** 0.1.

### Step 1.2 · Refused in `[ranking].by` (XS)
- **Acceptance:** R5.
- **Files:** `framework/stats/ranking.py` or `framework/runner/statstable.py` (R5 says how to choose); `tests/runner/test_ranking_settings.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_ranking_settings.py -k derived`
- **Blocked by:** 1.1.

## Log
- **1.1 done.** `framework/runner/derived.py` (new, rank 1): `axes(plot, quantities, where)` builds each derived axis (R2) and refuses (R4); `config.Quantity.derived_from`; `plotdoc.with_derived(doc, members)` at the end of `load` and `load_across`; `plot.validate` calls `derived.axes` on the errand (plan time; `heimdall run` validates before planning); `[plot.derived]` in `framework/schema/run.toml`; schema and reference regenerated (`run.schema.json`, `run.v3.schema.json`, `reference/settings/plot.md`, `keys.md`, `MAP.md`); `docs/live/derived-axes.md` begun (V356). `style_sync` checks the config's sets against the config's derived axes (a trial document without the old ones). Tests: `tests/runner/test_derived_axes.py` (11: the values, tags, labels and members' indices on the fixture's `energies`; shared parts; eight refusals; plan time and `--style-sync`); with `test_identity_golden.py`, `test_docs.py`, `test_imports.py`: 624 passed, the two baseline failures. Old code: `KeyError: 'beam2'`, then `DID NOT RAISE HeimdallError`.
- **1.2 done.** `derived.refuse_in_by(by, plot, where)`: R5's message, naming the source. R5's choice: the quantities are not to hand where `by` is read (`stats/ranking.py` `settings`, which takes the table alone), so the check is where `[plot]` is: `plot.validate` (the errand's `[ranking].by` and each set's own `ranking.by`, plan time), `statstable.ranking_of` (each set a drawing ranks) and `rankcmd.settings_for` (`heimdall rank --by` and a sidecar's `by`, with the Run's `[plot.derived]` read from its `plot.toml`). Tests: `test_ranking_settings.py -k derived` (4: a list, a string, a set's own; a drawing's and `heimdall rank`'s); with `test_rank_cli.py`, `test_statstable.py`, `test_imports.py`: 110 passed. Old code: `Failed: DID NOT RAISE HeimdallError`. The live doc says where.
