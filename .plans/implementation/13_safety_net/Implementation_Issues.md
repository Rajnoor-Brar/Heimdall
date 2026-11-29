# Round 13: implementation issues

Each failure or block met off a step's scope: its date, step, what was seen, and what stays open.

- **2026-11-29, P5.3 blocked (I-178 stays):** `test_the_runs_together_by_their_marks` never failed in 5 + 5 runs, so there was no failure to bisect and no two dicts to diff.
  - Alone, `python -m pytest -q -p no:cacheprovider tests/integration/test_plot_stage.py`: 65 passed, five times (3 min 19 s to 3 min 32 s each).
  - Joint, `tests/runner tests/integration/test_plot_stage.py -m 'not slow'`: 3040 passed, 3 skipped, five times. Run 1 had one failure, `test_docs::test_the_generated_pages_are_current`: `docs/MAP.md` was stale from this round's own uncommitted live doc. `runs_together` passed in all ten. The one deselected test is the slow `test_both_backends_draw_both_trees`.
  - Joint runs 2 to 5 also ran P6.3's uncommitted fixes. The fast suite from the root (P6.4's `make check`): 3184 passed.
  - Open: the failure I-178 records may need the whole root suite's order, or a slower or loaded machine. The next look runs the root suite (`python -m pytest -q -m 'not slow'`), with P7's `-n` runs as a second chance.
