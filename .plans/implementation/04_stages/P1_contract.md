# P1: the stage contract

Verified when `cli.run_one` walks `stages.run_stages`, holds no per-stage branch, and every test of running, queueing, pausing and stopping passes without a change to what it asserts.

## P1.1 `stages.py`: `Outcome`, `Context`, `run_stages` · M
- **Acceptance:**
  - `framework/runner/stages.py` (rank 4 in `RANKS`) holds `STAGES`, `DEFAULT`, `Outcome`, `Context` and `run_stages`, as [the plan's design](00_Plan.md#the-design-the-stage-contract) gives them, and the adapters `run_pre`, `run_points`, `run_combine`, `run_post` and `run_plot`;
  - in this step `run_plot` calls `cli.draw_run`'s body moved into `stages`, measuring as today (`stats=configuration.measure`): the split is P2's;
  - the halt rule is one function, `stages.halted(ctx, stage) -> Outcome | None`. It returns the pause's verdict exactly as `run_one`'s `halted` builds it today (`cli.py:1980-1996`): `"paused: 12 done, 2 discarded, 42 left; not run: combine, post, plot"`;
  - the five stage-name constants used by `--stages` move here; `cli.STAGES` is deleted, and `stages_of` reads `stages.STAGES`.
- **Files:** new `framework/runner/stages.py`, `framework/runner/__init__.py` (`RANKS`), `framework/runner/cli.py` (`STAGES`, `stages_of`, `draw_run`), new `tests/runner/test_stages.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_stages.py tests/runner/test_imports.py`.
- **Seam:** `run_stages` with a `Context` whose adapters are replaced by recording fakes (`monkeypatch.setattr(stages, "run_post", fake)`, each fake returning a real `Outcome`). The tests:
  - the walk's order;
  - a halt before `combine` returning code 6 with no later stage called;
  - a failed `pre` stopping the walk;
  - a failed `post` not stopping `plot`.
- **Blocked by:** round 03's close.
- **Log:**
  - 2026-11-28: `stages.py` holds `STAGES`, `DEFAULT`, `Outcome`, `Context`, `halted`, the five adapters and
    `run_stages`, with `ADAPTERS` naming each stage's adapter so that `run_stages` finds it by name and a test may stand
    a fake in for it. **Deviation:** rank 5, not 4. The drawing lock (`drawing`, moved here from `cli` with
    `draw_document`) reads `house.live_entries`, and `house` is rank 5. `stages` imports no `cli`, and the rank table
    in `internals/runner.md` has its row. `test_stages.py`: the order, a halt before combine (code 6, nothing later),
    a failed pre, a failed post not stopping plot, a stage not named not run. 5 passed, with test_imports.

## P1.2 `run_one` walks the stages · M
- **Acceptance:**
  - `run_one` (`cli.py:1886`) keeps:
    - the `--why`, `--plan` and `--card` returns;
    - `refusals`, the tag, the views, the journal and the run log, and the `run started` event;
    - the snapshot and manifest writes;
  - everything from `try:` (`:1998`) to the verdict becomes `outcomes = stages.run_stages(ctx, names)`, then one `bus.say` per verdict and the failures' lines;
  - the views, the journal, the run log and the tally are subscribed by one context manager, `stages.listening(bus, planned, args) -> Listening`. Its `__exit__` is today's `finally` (`:2061-2085`) in the same order, the `run finished` event first;
  - the `run started` event's fields come from one function, `stages.started(planned, stopper, tag, title_line) -> dict`;
  - the snapshot write and the three manifest writes (`:1964-1975`, `:2016`, and the `finally`) become `stages.record_run(ctx)` and `stages.write_manifest(ctx)`, called at the same three moments as today, under the same conditions (`stages != {"points"}`, not `library = "only"`);
  - `run_one` is at most 60 lines from its `def` to its last `return`;
  - every verdict string a test asserts is unchanged.
- **Files:** `framework/runner/cli.py`, `framework/runner/stages.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_pause.py tests/runner/test_attempts.py tests/runner/test_runlog.py tests/runner/test_queue.py tests/runner/test_lifecycle.py tests/runner/test_run_sweep.py tests/runner/test_parallel.py tests/runner/test_combine.py`, then the fast suite. Then `python3 - <<'EOF'` with `ast` to count `run_one`'s lines: it prints a number of at most 60.
- **Seam:** the existing run, pause and stop tests, unchanged in what they assert.
- **Blocked by:** P1.1.
- **Log:**
  - 2026-11-28: `run_one` is 50 lines (ast count). It builds a `Context`, listens through `stages.listening` (today's
    `finally`, in its order, the `run finished` event first), emits `stages.started(...)`, writes the snapshot
    (`record_run`) and the manifest (`write_manifest`; `run_stages` writes it again at the combine slot, and
    `listening` on the way out: today's three moments), then `run_stages`, then the verdict and the failures.
    `--why`, `--plan`, `--card` and the plot-alone run are `_shown_or_drawn`, and the notes `_say_notes`. `cli` imports
    the drawing functions from `stages` (`draw_run`, `draw_document`, `drawing`, `report_after`, `shown_target`,
    `write_documents`) and the module as `stagesmod`, as it imports `clustermod` and `configmod`, since several of its
    functions have a local `stages`. `cli.STAGES` is gone. The lock test reads `cli` and `stages`. Check: the named
    run, pause and queue tests with test_plot, test_snapshot, test_report and test_docs: 344 and 650 passed.
