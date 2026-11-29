# Round 13: implementation issues

Each failure or block met off a step's scope: its date, step, what was seen, and what stays open.

- **2026-11-29, P5.3 blocked (I-178 stays):** `test_the_runs_together_by_their_marks` never failed in 5 + 5 runs, so there was no failure to bisect and no two dicts to diff.
  - Alone, `python -m pytest -q -p no:cacheprovider tests/integration/test_plot_stage.py`: 65 passed, five times (3 min 19 s to 3 min 32 s each).
  - Joint, `tests/runner tests/integration/test_plot_stage.py -m 'not slow'`: 3040 passed, 3 skipped, five times. Run 1 had one failure, `test_docs::test_the_generated_pages_are_current`: `docs/MAP.md` was stale from this round's own uncommitted live doc. `runs_together` passed in all ten. The one deselected test is the slow `test_both_backends_draw_both_trees`.
  - Joint runs 2 to 5 also ran P6.3's uncommitted fixes. The fast suite from the root (P6.4's `make check`): 3184 passed.
  - Open: the failure I-178 records may need the whole root suite's order, or a slower or loaded machine. The next look runs the root suite (`python -m pytest -q -m 'not slow'`), with P7's `-n` runs as a second chance.
- **2026-11-30, round end, slow suite: one failure, not this round's.** `tests/integration/test_detached_runs.py::test_p_at_a_live_drawing_pauses_nothing_and_says_so` times out waiting for "a drawing has nothing to resume" after `p`.
  - It fails alone, twice, at HEAD. In a scratch copy it also fails at the round's base, `85ce241`, and at `0d1d5f3`, the commit that brought `NOTHING_TO_RESUME` into `session_queue.py` (a file split), so the history before that split was not bisected.
  - Seen in the pty: the follower's hint is "d or Ctrl-C: leave it drawing · s: stop it", the drawing goes on to "34 of 34 page(s) drawn", and no line answers the `p`. `follow_worker`'s `on_key` (`session_queue.py:347`) would say it under `drawing_only`. So either the key never reaches `on_key` while a drawing is followed, or its line is drawn over.
  - Left as it is: no test weakened, nothing restored. It wants its own issue.
