# P7: the defaults

Verified when Ctrl-C at a run's own terminal leaves the run running, `s` stops it, a detached worker's log says its progress every minute, and the live doc holds the round's last state.

The developer's addition of 2026-11-23 (D7, D8). Found while planning:
- A run started at a terminal is already a worker that the terminal follows (`cli.live`, `cli.py:1228`, V183), started in a session of its own (`runs.py:659`), so closing the terminal already leaves it running.
- What changes is Ctrl-C: in `follow_worker` (`cli.py:1555`) it stops the run (`on_interrupt`, `:1574`), while in `heimdall watch` it already leaves (`:3269`).

## P7.1 Ctrl-C leaves; `s` stops · S
- **Acceptance:**
  - **In `follow_worker`:**
    - Ctrl-C returns `"detached"`, as `d` does, and `_left` prints as today;
    - a new key `s` does what Ctrl-C did: a SIGINT to the worker, the first press a clean stop, the second a hard one, the third a kill, with today's texts (`:1574-1580`) and `p`'s refusal after a stop;
    - the hint is `d or Ctrl-C: leave it running · p: pause it · s: stop it`. A drawing's is `d or Ctrl-C: leave it drawing · s: stop it`.
  - **In `heimdall watch`:** the keys gain `s`, the same stop, so one set of keys holds in both.
  - **Only a followed run changes.** When `cli.live` is false (`--plain`, a pipe, `… &`, a Slurm job, a worker, `HEIMDALL_DETACH=never`, every test that runs `cli._main`), Ctrl-C stops the run as today, since nothing follows it.
  - **Every text that names Ctrl-C as a stop** says `s` (`grep -rn "Ctrl-C" framework/runner/*.py`).
- **Files:** `framework/runner/cli.py` (`follow_worker`, `:1555-1598`; the watch command's keys, near `:3260-3269`), `tests/runner/test_detach.py`, `tests/integration/test_detached_runs.py`, `docs/live/live-view.md`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_detach.py`, then `taskset -c 0-5 nice -n 10 python -m pytest -q tests/integration/test_detached_runs.py`, alone.
- **Seam:** `follow_worker` driven as `tests/runner/test_detach.py` drives it today, with a pipe for its keys:
  - `\x03` returns `"detached"`, and the worker is still running (`proc.poll() is None`);
  - `s` sends it one SIGINT, and the run ends `stopped`;
  - `s` twice gives the hard stop's text.
- **Blocked by:** P6.2.
- **Log:**
  - 2026-11-25: `follow_worker`: `on_interrupt` returns "detached"; `s` calls `stop` (the old Ctrl-C ladder, its texts saying `s again`); hints as the plan's. `watch_job` takes `s` beside `q`, its hint `s: stop the run`. Texts naming Ctrl-C as a stop: `background`'s and `plot_job`'s docstrings, `runs -s`'s and `stop`'s help, `stop_named`'s docstring; those about a run's own SIGINT (`cli.py:929`, a worker's) stay true and stay. Contradiction resolved by the plan (the developer's D7, 2026-11-23): test_detach's `test_watch_the_old_keys_s_and_y_stop_nothing` held that `s` stops nothing in a watch; it becomes `…_s_stops_the_run_as_q_does_and_y_stops_nothing`. Seam: Ctrl-C returns ("detached", 0) with the worker running and no SIGINT; `s` one SIGINT and ("ended", 6); `ss` the hard stop's text. The slow test_detached_runs: Ctrl-C now leaves (exit 0, the worker goes on), a new test has `s` stop it; and the --jobs test read a `parallelism` event from a clean run's run.jsonl, which P6.2 compacts (fixed in its own commit, P6.2's miss). Check: test_detach 23 passed; test_detached_runs alone 13 passed.

## P7.2 A worker's progress every minute · XS
- **Acceptance:**
  - `LOG_DEFAULTS["worker_every"]` is 60, not 600 (`paths.py:93`), matching `run.jsonl`'s rate (`RunLog.PROGRESS`);
  - `test_a_worker_logs_progress_every_ten_minutes_unless_told_otherwise` (`test_runlog.py:80`) becomes `…_every_minute_…`, asserting 60;
  - P3.1's test, which reads `worker_every`, still passes;
  - a work dir or machine that sets `worker_every` keeps its value.
- **Files:** `framework/runner/paths.py`, `tests/runner/test_runlog.py`, `docs/live/live-view.md`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_runlog.py tests/runner/test_paths.py`.
- **Seam:** `paths.log_settings()` with no `[run] log` gives `worker_every == 60`, and with `[run] log = { worker_every = 600 }` in a scratch `heimdall.toml` gives 600.
- **Blocked by:** P7.1.
- **Log:**
  - 2026-11-25: `LOG_DEFAULTS["worker_every"] = 60`; the worker's comment (`cli.py`) says a minute. The test is `…_every_minute_…`: 60, equal to `RunLog.PROGRESS`; a scratch work dir's `[run] log = { worker_every = 600 }` gives 600 (`paths.forget_work` around it). P3.1's test passes (it sets its own `every`). Check: test_runlog, test_paths, test_live 151 passed.

## P7.3 The live doc's last state, the suites · XS
- **Acceptance:** `docs/live/live-view.md`:
  - **Now holds:**
    - the fitted frame and the counts (P1–P3);
    - the snapshot event and what a late watcher is sent;
    - the grids, their groups and hints, and `[watch] columns`;
    - one `run.jsonl` a run, `log/`, `[run] log.runs` and `compact`;
    - Ctrl-C leaves a followed run, and `s` stops it;
    - `worker_every` 60;
  - **No longer holds:** each stable sentence saying a watcher gets "the current run's events so far", that `run.jsonl` is appended run after run, that Ctrl-C stops a followed run, or that `worker_every` is 600: `grep -rln "events so far\|appended run after run\|Ctrl-C: stop\|worker_every\|every ten minutes" docs/stable/`, each page in **Stable pages need**;
  - **Decisions:** one note per row of the plan's decision log that a reader relies on, each with the next free V id (the index's [V id rule](../00_Index.md#the-v-id-rule)).

  The fast and slow suites are green, each alone.
- **Files:** `docs/live/live-view.md`, and the regenerated `docs/MAP.md`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q -m "not slow"`, then `taskset -c 0-5 nice -n 10 python -m pytest -q -m slow`, alone.
- **Seam:** `tests/runner/test_docs.py`, as [a live-doc step's seam](../00_Index.md#a-live-doc-steps-seam) names it.
- **Blocked by:** P7.2.
- **Log:**
  - 2026-11-25: live-view.md's last state: **No longer holds** (the watcher's "events so far", `run.jsonl` appended run after run, Ctrl-C stops a followed run, `worker_every` 600, a held skip counted done), **Decisions** V393–V401, **Stable pages need** naming events.md:64/:66, outputs.md:17/:73, live-runs.md:19 (the plan's grep, each line read). 9994 bytes. Seam: test_docs 593 passed. Fast suite 2871 passed, 11 skipped. Slow suite 178 passed, 2 failed: test_gates_seeds and test_gates_run_sweep expected `complete, skipped`, a line a skip, where P5's grid now says `── 1 point complete (--rerun …)` (fixed in its own commit, P5's miss); both then passed.
