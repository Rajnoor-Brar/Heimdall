# 03 · Implementation method

Two rounds. **03a** (P1–P3) is small and stands alone. **03b** (P4–P5) waits on 01's P1. One concern a commit, the test failing first, the live doc in the same commit: `docs/live/plot-command.md` (Now holds · No longer holds · Decisions · Stable pages need: `plot-stage`, `commands`, `live-runs`, `events`).

## Round 03a

### Step 1.1 · `--no-stats` on `heimdall plot` (XS)
- **Acceptance:** after `heimdall plot <fixture Run> --no-stats`, every file under `statistics/` is unchanged (compare sha256 before and after). The age line is printed. It is refused with `--stats-only`.
- **Files:** `framework/runner/cli.py` (parser at `:124`, `cmd_plot`).
- **Test seam:** `tests/integration/test_heimdall_plot.py` (a real drawing of the fixture Run, with Paint).
- **Check:** `pytest tests/integration/test_heimdall_plot.py -q -k no_stats`
- **Blocked by:** none.

### Step 1.2 · A `metric` figure without a measurement (S)
- **Acceptance:** with `--no-stats`, a `metric` figure is drawn from the CSV on disk, or is skipped and named when there is none.
- **Files:** `framework/runner/plot.py` (the metric figure near `:1160`), the CSV reader `rankcmd.py:103` reused.
- **Test seam:** `tests/runner/test_plot.py` with a fixture `statistics.csv`.
- **Check:** `pytest tests/runner/test_plot.py -q -k metric`
- **Blocked by:** 1.1.

### Step 2.1 · The lock (S)
- **Acceptance:** two `draw_run`s of one Run: the second raises a `HeimdallError` naming the first's pid. The lock is released when the first returns or raises.
- **Files:** `cli.py` (`draw_run` at `:583`), a helper in `framework/runner/paths.py` or `plot.py` for the lock's path.
- **Test seam:** `tests/runner/test_plot.py`: hold the lock from a child process (`multiprocessing`, a real `flock`, not a fake), then call `draw_run`.
- **Check:** `pytest tests/runner/test_plot.py -q -k lock`
- **Blocked by:** none.

### Step 3.1 · `[plot] make_report` (S)
- **Acceptance:** each row of [Functional](Functional.md) §3 that does not need 08 holds. The key is written into the plot document and survives `--style-sync`.
- **Files:** `framework/schema/run.toml`; `cli.py` (`draw_run`); regenerated `docs/reference/`.
- **Test seam:** `tests/integration/test_report_draw.py` (a report from a drawing); `tests/runner/test_plot.py` for the skips (narrowed, failed).
- **Check:** `pytest tests/integration/test_report_draw.py tests/runner/test_plot.py tests/runner/test_docs.py -q`
- **Blocked by:** 2.1.

## Round 03b

### Step 4.1 · `Reporter`, emitting `step` events; `say` kept (M)
- **Acceptance:** every `say(...)` caller of the plot stage takes a `Reporter` and still prints the same lines when plain. `LiveView` shows a stage as a section with a row a step, `PlainView` a block a stage, both from recorded events (Functional §4).
- **Files:** new `framework/runner/progress.py`; `runner/plot.py` (the `say` sites: `:1918`, `:2036`, `:2170`, and the others found by grep); `runner/statstable.py`; `runner/events.py` (the new kind in its docstring); `runner/watch.py` (`State.apply` maps `step` events to a section and its rows; the views are unchanged).
- **Test seam:** `tests/runner/test_live.py` (the view, from events); `test_plot_logs.py` (the plain lines, byte for byte against today's text with the new labels).
- **Check:** `pytest tests/runner/test_live.py tests/runner/test_plot_logs.py tests/runner/test_plot.py -q`
- **Blocked by:** 01 step 1.1.

### Step 4.2 · Paint read line by line (S)
- **Acceptance:** `count` events arrive while a batch runs. Outcomes and failure logs are as today. No deadlock on a page that writes much to stderr.
- **Files:** `runner/plot.py` (`_paint`, `:1591-1612`); `src/Apps/Paint/` only if the lines are not flushed (a Paint rebuild: plot-only, safe; `make` the app alone, going light).
- **Test seam:** `tests/integration/test_paint.py`: a batch of 3 pages, with the events recorded.
- **Check:** `pytest tests/integration/test_paint.py -q`
- **Blocked by:** 4.1.

### Step 4.3 · The report's and mpl's counters (S)
- **Acceptance:** `report:` counts figures, then passes; mpl counts pages.
- **Files:** `runner/report.py`, `runner/plot.py` (mpl's loop near `:2166`).
- **Test seam:** `tests/integration/test_report_draw.py` with the events recorded.
- **Check:** `pytest tests/integration/test_report_draw.py -q`
- **Blocked by:** 4.1.

### Step 5.1 · An older reader and the new keys (XS)
- **Acceptance:** a registry entry with `kind` and `stage` is read by `runs.entries()` with the keys in `extra`, and shown as `running` by the code path an older checkout takes.
- **Files:** none, or `runs.py` if the claim is false; then it is a finding, and the step stops.
- **Test seam:** `tests/runner/test_runs.py`.
- **Check:** `pytest tests/runner/test_runs.py -q -k extra`
- **Blocked by:** none.

### Step 5.2 · The stage on a run's entry, shown and filtered (S)
- **Acceptance:** the state `running` is `live` everywhere it is compared; a live run shows its stage, `running`, `plotting` or `reporting` (the last two `cyan`); only a block's status line changes, and it names its step's count; `--state running`, `plotting`, `reporting` and `live` list as Functional §6 says; completion offers the stages, and `ru` still completes to `running`; an entry with no `stage` reads `running`.
- **Files:** `runner/runs.py` (`STATES`, `STAGES`, `state_of`), `runner/house.py` (`_going`, `live_line`, the table, `STATE_STYLE`), `cli.py` (the comparisons named in Design P5; `cmd_run`'s plot stage near `:1738`; `--state`); regenerated `docs/reference/commands.md`.
- **Test seam:** `tests/runner/test_runs.py`, `test_house.py`, `test_complete.py`; `test_live.py` for `--state`.
- **Check:** `pytest tests/runner/test_runs.py tests/runner/test_house.py tests/runner/test_complete.py tests/runner/test_live.py -q`
- **Blocked by:** 5.1.

### Step 5.2b · "The current list"; finished plot jobs out of history (S)
- **Acceptance:** no user-facing string says "live list", "live job" or "live ones" (`grep -rn` over `framework/runner/` and the regenerated `docs/reference/`); `heimdall runs --5` leaves out a finished plot job and `--5 --plots` shows it; a live plot job is in the current list.
- **Files:** `cli.py`, `house.py` (the lines of Design P5), the tests that assert those strings; `docs/reference/` regenerated.
- **Check:** `pytest tests/runner/test_live.py tests/runner/test_runs.py tests/runner/test_house.py -q`
- **Blocked by:** 5.2.

### Step 5.3 · `heimdall plot` as a worker and a client (M)
- **Acceptance:** `plot --detach` returns; `runs` lists it `plotting`; `watch N` shows its blocks; it ends `done` or `failed`; `p` and `--resume` are refused; `--again` redraws; a stop names the half-drawn sets.
- **Files:** `cli.py` (`cmd_plot`, the plot parser's `--worker`, the client path shared with `cmd_run` at `:1241`), `runs.py`.
- **Test seam:** `tests/integration/test_detached_runs.py` (a real worker). Say in the log whether the test fakes the relaunch.
- **Check:** `pytest tests/integration/test_detached_runs.py -q -k plot`
- **Blocked by:** 2.1, 4.1, 5.2.

## Stop rule and the suite

As in [01](../01_run_references/Implementation.md): an out-of-scope failure is an `Implementation_Issues.md` entry and the step `blocked`. At each round's end: the fast suite, then the slow suite, each alone. Say what else was running on the machine (I-129).
