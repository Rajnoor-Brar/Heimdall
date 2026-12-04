# P5 · Docs and the suites

## Steps

**P5.1 Docs** (XS). The generated references regenerated from the schema (`heimdall utils build --framework docs`, the docs-system page's); `docs/MAP.md`'s lines for the two live docs; `heimdall docs --drift` names nothing unexplained. Stable pages are not edited (no order to crystallise): each live doc's **Stable pages need** says what `plots-sets`, `plots-style` and `errand-file` will take.
- Check: `python -m pytest -q tests/runner/test_docs.py tests/runner/test_sizes.py tests/runner/test_imports.py`.
- Blocked by: P1–P4. Log:
  - 2026-12-04: references and MAP regenerated (`runner.schema`, `runner.docs`, run inside each phase's commit). `heimdall docs --drift`: of its pages, this round adds only `framework/schema/quantities.toml` to `sweeps`, which already drifted on `config.py` and `quantities.py` from earlier rounds. `quantity-labels.md` names `sweeps` under **Stable pages need** (the vocabulary's `label`) but not in `affects`: an overlay there would hide the earlier rounds' drift on `sweeps` too. test_docs, test_sizes, test_imports: 690 passed. Committed `ebbc4e6`.

**P5.2 The suites** (S). The fast suite, then the slow suite, each alone, `taskset -c 0-5 nice -n 10`, pytest directly with the stack loaded. Their counts and times in Progress; a failure that is the round's is fixed in its phase's code and the suite rerun; one that fails at `81fc7fa` too goes to `Implementation_Issues.md` with its output.
- Check: both suites' outputs.
- Blocked by: P5.1. Log:
  - 2026-12-04: fast suite (`-m 'not slow'`, alone, `taskset -c 0-5 nice -n 10`, the stack loaded) at `ebbc4e6` with the developer's uncommitted hunks in the tree: **4044 passed, 7 failed, 3 skipped, 162 deselected in 9 min 17 s.** None of the seven is the round's: `test_landscape`'s map test fails only with the developer's `viridis_r` (passes in a clean worktree of `ebbc4e6`); the other six (`mkhtml`'s line styles, four in `test_palettes`, one in `test_mpl_drawing`) fail in a clean worktree of `81fc7fa` too. All in `Implementation_Issues.md` with their output. Slow suite (`-m slow`, alone, the same way): **162 passed in 17 min 6 s.**
