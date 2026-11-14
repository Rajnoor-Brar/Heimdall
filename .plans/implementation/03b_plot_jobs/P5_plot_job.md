# Phase 5 · The stage, and `heimdall plot` as a job

Verified when: `heimdall runs` shows a run's stage (`running`, `plotting`, `reporting`), `--state live` lists all three, `heimdall plot --detach` returns and `heimdall watch N` shows its blocks, and the round's suite matches the baseline.

### Step 5.1 · What an older checkout makes of a plot job's entry (XS)
- **Acceptance:** an entry with `kind = "plot"` and `stage = "plotting"`, read by the code at `e6c695a` (a `git worktree` under `forge/scratch/03b/old/`, its `runs.entries`, `house.runs_listing`, `runs.state_of`, `runs.again` called in a subprocess with `HEIMDALL_*` pointed at scratch): the listing does not crash; what it shows and what `--again` says are written in the log and the live doc's **No longer holds**. A crash is a finding for Implementation_Issues and blocks 5.4.
- **Files:** a test in `tests/runner/test_runs.py` for this round's reader (the stage in `extra` is not lost on `as_dict`); `docs/live/plot-command.md`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_runs.py -k plot`
- **Blocked by:** 0.1.

### Step 5.2 · `live`, stages and the status line (S) ⏸
- **Acceptance:**
  - R9–R13. Every comparison with the state `"running"` (16 lines, Found while planning) reads `"live"`, but `house.py:1085, 1095`. `draw_run` sets the stage (R10) on the run's entry.
  - `--state running`, `plotting`, `reporting` and `live` list as Functional §6; completion offers the stages, then the states, and `--state ru` still completes to `running` (`tests/runner/test_complete.py:185`).
  - An entry with no `stage` reads `running`; a live socket with no entry, `running (unrecorded)`.
  - `docs/reference/commands.md` regenerated. Tests that assert the old word change in this step, each named in the log.
- **Files:** `framework/runner/runs.py`, `house.py`, `cli.py`, `complete.py`; `docs/reference/`; `docs/live/plot-command.md`; `tests/runner/test_runs.py`, `test_house.py`, `test_complete.py`, `test_live.py`, and any test the grep finds.
- **Test seam:** `house.runs_listing` and `house.check_states` on real `RunEntry` values in a scratch registry.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner -m 'not slow'`
- **Blocked by:** 5.1.
- **⏸ Milestone:** after its commit, the round's report so far (what holds, the suite's counts), then 5.3.

### Step 5.3 · "The current list"; finished plot jobs out of history (S)
- **Acceptance:** R14; `grep -rn 'live list\|live job\|live ones' framework/runner/ docs/reference/` is empty; `heimdall runs --5` leaves out a finished plot job and `--5 --plots` shows it; a live plot job is in the current list.
- **Files:** `cli.py` (`--plots` on `runs`), `house.py` (`runs_listing` `:639`); the tests that assert the strings; `docs/reference/` regenerated.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_live.py tests/runner/test_runs.py tests/runner/test_house.py tests/runner/test_docs.py`
- **Blocked by:** 5.2.

### Step 5.4 · `heimdall plot` as a worker and a client (M)
- **Acceptance:** R15–R19. `plot --detach` returns once its entry has begun; `runs` lists it `plotting`; `watch N` shows its blocks; it ends `done` or `failed`; `p` and `--resume` are refused; `--again N` draws it again (`runs.again` takes a `plot` argv); a stop names the half-drawn sets; a config error is refused before any worker starts.
- **Files:** `cli.py` (`cmd_plot`, the plot parser's `--worker`, the client path shared with `cmd_run`), `runs.py` (`again`); `docs/live/plot-command.md`.
- **Test seam:** `tests/integration/test_detached_runs.py`, a real worker drawing a fixture Run. Say in the log what it fakes, if anything.
- **Check:** alone: `taskset -c 0-5 nice -n 10 python -m pytest -q tests/integration/test_detached_runs.py -k plot`
- **Blocked by:** 4.1, 5.2, round 12's `configure` (its step Q2).

### Step 5.5 · The full suite and the round's report (XS)
- **Acceptance:** fast suite, then the slow suite alone, with no other run live (I-129), against 0.1; Progress current; items marked; report.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner -m 'not slow'`, then alone `taskset -c 0-5 nice -n 10 python -m pytest -q -m slow`
- **Blocked by:** 4.2, 4.3, 5.3, 5.4.

## Log
- **5.1 done.** The code at `e6c695a` (a worktree under `forge/scratch/03b/old/`, `HEIMDALL_RUNS` and the roots in `forge/scratch/03b/`, `house.hubs` stubbed so the machine's real sockets are left out) read two plot job entries (`kind = "plot"`, `stage = "plotting"`, `argv = ["plot", "A/E/R"]`), one live (this process) and one finished `done`. Nothing raised. `RunEntry.kind` is `plot`, `stage` goes to `extra`; `state_of` is `running` (shown `''`) and `done`; `paused` false; `again` `[]`. `heimdall runs` lists the live one as `[1] … | A/E/R … running`; `runs --5` both, the finished one `done`; `--state running` the live one; `runs --again <id>` exits 2, "holds no heimdall run command to run again"; `--again 1` on the live one, "is running, not finished". Written in the live doc's **No longer holds**. No crash, so 5.4 is not blocked. The new test `test_a_plot_jobs_entry_keeps_its_kind_and_its_stage` passes on the old code too: it guards 5.2's `stage` field, which this step does not add. Check: `test_runs.py -k plot` 1 passed.
- **5.2 done.** `runs.STATES` holds `live` for `running`; `runs.STAGES = ("running", "plotting", "reporting")`; `RunEntry.stage`, `.step`; `RunState.stage` (`entry.stage or "running"` when live), and `text` the stage when live. The seven `state.word` comparisons in `cli.py` and two in `house.py` read `live`; `house.py:1085, 1095` (a point's status) stay. The Recorder keeps `stage` and `step` from step events (Notes: instead of R10's `runs.update`). `house.shown_word`, `in_states`; `check_states` takes stages and states; `STATE_STYLE` keyed by the shown word, `plotting`/`reporting` cyan; the status line gives a stage's step count or phase, `ongoing` only at `running`, no points' count for a `kind = "plot"` entry. Completion: the stages, then the states (`--state ru` still `running`). `--state`'s help regenerated in `docs/reference/commands.md`. Tests changed for the old word: `test_runs.py` (`TEXTS`' `running` row now word `live`, two stage rows; `…cannot_reach…`; `…named_by_its_form_alone`), `test_live.py` (`STATE_STYLE`'s set; the refusal's hint; `…accepted_run_is_listed…`). New: `test_a_live_run_shows_its_stage_and_its_steps_count_and_is_typed_by_it`, `test_a_runs_recorder_keeps_its_stage_and_its_latest_step_in_its_entry`, completion's stages first. Old code: they fail first with `AttributeError: module 'runner.runs' has no attribute 'STAGES'` and `'RunState' object has no attribute 'stage'`. Checks: `tests/runner -m 'not slow'` **2446 passed, 2 failed (the baseline two), 11 skipped**; `test_complete.py::…within_150_ms…` failed once in a narrower run under a load average of 33 (the machine's own runs) and passed twice alone.
- **⏸ after 5.2 (2026-11-15), the round so far.** Holds: a stage's steps as events and their watch-view sections and blocks (4.1); Paint counted page by page (4.2); the report's figures and passes in a `reporting` stage, mpl's pages counted (4.3); an older checkout reads a plot job's entry without crashing (5.1); `live`, the stages, the status line's step count, `--state` by stage (5.2). Fast suite at 5.2: 2446 passed, the baseline two failed, 11 skipped. Left: 5.3 (the current list, `--plots`), 5.4 (`heimdall plot` as a job), 5.5 (both suites, the report). Run on through, by the standing order.
- **5.3 done.** R14: `grep -rn 'live list\|live job\|live ones' framework/runner/ docs/reference/` is empty; the strings in `cli.py` (help, hints, `live_at`'s and `run_ref`'s refusals, docstrings) and `house.py` (docstrings, the empty list's line) say the current list; its heading is `current` (Notes). `heimdall runs --plots`; `house.runs_listing(plots=)` leaves a finished `kind = "plot"` entry out of `--5` … `--month`. Tests changed for the old strings: `test_runs.py` (the heading; `run_ref`'s refusals), `test_live.py` (heading, the empty line, `-i 9`'s refusal, comments), `test_queue.py:440`, `tests/integration/test_detached_runs.py` (the heading, twice). New: `test_a_finished_plot_job_is_out_of_the_history_lists_unless_plots`. Old code: it fails first with `'20261115-…' not in 'latest 5 ru…'` (the finished plot job listed), the heading tests with `'live' == 'current'`. `docs/reference/commands.md` and `docs/client/CONTEXT.md` regenerated. Check: `test_live.py test_runs.py test_house.py test_docs.py test_queue.py` 783 passed, 3 failed: the baseline two, and `test_runs.py::test_the_recorder_writes_at_most_every_few_seconds` (its 2 s sleep under a load average of 33), which passed three times alone.
