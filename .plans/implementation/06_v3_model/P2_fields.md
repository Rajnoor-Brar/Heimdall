# P2: the model's fields in v3's names

Verified when every field in [the name table](00_Plan.md#the-name-table) has its v3 name, no read of an old name is left, and the golden file is unchanged. `v3.translate` still runs in this phase. `config.parse` maps its v2 tables into the renamed fields, and P3 removes the translation.

## P2.1 Slots first · XS
- **Acceptance:**
  - `Errand`, `Configuration`, `Tool` and `Quantity` are `@dataclass(slots=True)`;
  - any attribute set on them outside their fields (`grep -rnE "(errand|conf|configuration|tool|quantity|q|c|t)\.[a-z_]+ = " framework/runner/` and the suite's `AttributeError`s) becomes a declared field, with its type and default. Each one is named in the log.
- **Files:** `framework/runner/config.py`, and each file that set an undeclared attribute.
- **Check:** the round's identity checks (the index's "How a step is done", this round's addition), then `taskset -c 0-5 nice -n 10 python -m pytest -q -m "not slow"`.
- **Seam:** a test that sets `Configuration(...).event_count_typo = 1` and gets `AttributeError`.
- **Blocked by:** P1.1.
- **Log:** done (a98d698). The seam failed first (no AttributeError). No attribute is set outside the fields: the grep's hits are all declared; no setattr, vars() or cached_property on the four. Fast suite 2784 passed.

## P2.2 `Configuration` · M
- **Acceptance:**
  - `label` → `folder`, `event_count` → `events`, `sweeps` → `vary`, `tools` → `chain`, `static` → `fixed`;
  - `seed_type` and `manual_seed` → `seed` (`"identity"`, `"random"` or an int). `tools.plan_point` sets `PointPlan.seed_type` and `manual_seed` from it, as `v3._seed` maps them (`"identity"` stays `"identity"`; an int is `"manual"` with that seed). `seed_rule`'s output is unchanged;
  - every reader in `framework/runner/` and `tests/` reads the new name. **One field a commit**, each with the golden test before it is committed;
  - `.tools` and `.label` are names other objects also have, so they are renamed by reading each hit. A `grep` can only list the candidates (`grep -rn "\.tools\b\|\.label\b" framework/runner/ tests/`), and each hit's object is decided by reading it.
- **Files:** `framework/runner/config.py`, `framework/runner/tools.py`, `framework/runner/sweep.py`, `framework/runner/record.py`, `framework/runner/cli.py`, `framework/runner/session.py`, `framework/runner/house.py`, `framework/runner/plot.py`, `framework/runner/cluster.py`, and every other hit of the inventory's counts, with its tests.
- **Check:** for each renamed field, `grep -rnE "\b(conf|configuration|c|cfg)\.<old>\b" framework/runner/ tests/` prints nothing. Then the round's identity checks, and `taskset -c 0-5 nice -n 10 python -m pytest -q -m "not slow"`.
- **Seam:** the golden test, unchanged in its JSON.
- **Blocked by:** P2.1.
- **Log:** done: 57f8384 events, 8fcb149 vary, e3f746d fixed, 2bfb4a9 folder, 668bf80 chain, 7f3be1b seed; golden and library-key green at each. DocConfiguration renames label/sweeps/static with it (the drawing's readers take either). Persisted keys keep their names: the baselines' and records' dicts write `events`, `seed_type`, `manual_seed`, `chain` as before. `seed` also holds "manual" (a swept quantity's seeds, no integer), which v3 accepts; `config.seed_parts` gives the plan's two words. The note "manual_seed is unused" is gone: one seed cannot hold both. The check's grep: 0 for every old name.

## P2.3 `Errand`, `Tool`, `Quantity` · S
- **Acceptance:**
  - `Errand.default_configuration` → `configuration`, and `Errand.static` → `fixed`;
  - `Tool.tool` → `uses`, `Tool.baseconfig` → `card`, `Tool.output_file` → `output`. A tool's **identity part** named `"tool"` (`tools.py`, `step.identity_parts = {"tag": …, "tool": tool.tool, …}`) keeps its literal key `"tool"`, with the value `tool.uses`;
  - `Quantity.static` → `fixed`;
  - one class a commit.
- **Files:** as P2.2, and `framework/runner/quantities.py`, `framework/runner/cards.py`.
- **Check:** `grep -rn "\.baseconfig\b\|\.output_file\b\|default_configuration" framework/runner/ tests/` prints nothing; the round's identity checks; the fast suite.
- **Seam:** the golden test; `test_library_key.py`.
- **Blocked by:** P2.2.
- **Log:** done: 54e636e Errand (configuration, fixed; the method is `Errand.pick(name)`, Implementation_Issues.md), 8082899 Tool (uses, card, output), 42066f1 a test's name. `Quantity.static` names no field (P1): nothing to rename. A baseline is `asdict(tool)`: `serials.STORED` maps uses/output back to the names stored Runs hold, pinned by test_a_baseline_keeps_the_names_stored_runs_hold. The check's grep: v3.py's docstring only (deleted in P3).
