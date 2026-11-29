# P3: one spelling rule

## P3.1 The rule and its test · XS
- **Acceptance:**
  - `docs/rules/code.md`'s `Names` line gains: "keys are snake_case, in whole words (`band_alpha`, not `bandalpha` or `bandAlpha`); an object's property is a key of the object's table, never a prefix (`[plot.axes.x] range`, not `x_range`); a switch is a noun or adjective (`show`, `ticks_all_sides`), never `use_`/`do_`/`no_`";
  - a test, `tests/runner/test_key_spelling.py`, walks every key of `framework/schema/run.toml`, `figure_classes.toml`, `src/Apps/Paint/base.toml` and `framework/schema/report.toml`. It refuses:
    - a key not matching `^[a-z][a-z0-9]*(_[a-z0-9]+)*$`;
    - a key starting `x_`, `y_` or `z_` in a table that has per-axis subtables;
    - a key starting `use_`, `do_` or `no_`.

    Its allowlist is empty, and a key that must break the rule is renamed here, with a row in the rewrite;
  - the keys it finds at pickup outside `[plot]` (in `[errand]`, `[cfgs]`, `[tools]`, `[stats]`, `[report]`, `[cluster]`) are renamed in this step only if they break the rule, each added to P4.1's rewrite table. If more than ten would be, stop: the list goes to `Implementation_Issues.md` for the developer.
- **Files:** `docs/rules/code.md`, new `tests/runner/test_key_spelling.py`, and the schema files if a key is renamed.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_key_spelling.py tests/runner/test_docs.py`.
- **Seam:** a table test of the rule in `test_key_spelling.py`:
  - `band_alpha` and `ticks_all_sides` are taken;
  - `bandAlpha`, `band-alpha` and `use_data` are refused, and so is `x_range` in a table with per-axis subtables.
- **Blocked by:** P2.4.
- **Log:** done 2026-11-29. `test_key_spelling.py` passes over every key of the four files, with no allowlist: no key outside `[plot]` breaks the rule, so none is renamed. The rule is `code.md`'s Names line. Note: a key starting with an axis letter is refused only in a table with per-axis subtables, so a scan's `x` and the stats' own keys are untouched.
