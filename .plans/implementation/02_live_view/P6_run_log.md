# P6: the run log, one file a run

Verified when a Run's `run.jsonl` holds its last run only, the runs before are kept in `log/` up to `[run] log.runs`, and a run that ended clean leaves a log of one line per point.

The developer's addition of 2026-11-23 (D5, D6). Today `run.jsonl` is appended run after run and never cut (`events.py:147`, opened at `cli.py:1943`). `watch --file` reads it from its first byte on each attach to find the last run (`events.last_run`, `:181`), and `heimdall log` prints all of it (`cli.py:3148`).

## P6.1 One file a run, and the window · S
- **Acceptance:**
  - **At a run's start,** before `RunLog` opens `run.jsonl`: if the file exists and is not empty, it moves to `log/<t>.jsonl` beside it, where `<t>` is its first event's `t` as `%Y%m%d-%H%M%S` (local time). If that name is taken, `-2`, `-3` and so on are added. Then a new `run.jsonl` is opened.
  - **The window:** `[run] log` gains `runs`, by default 5, counting the run now starting. After the move, the oldest files of `log/*.jsonl` beyond `runs - 1` are deleted. `runs = 0` keeps every one. A Run's `run.jsonl` written before this round, holding many runs, moves whole as one file: nothing in a work dir is rewritten.
  - **`watch --file` on a `run.jsonl`** starts at byte 0 (no scan). `last_run` stays for `status.jsonl` (`--journal`), which is still appended ([Postponed](Postponed.md)).
  - **`heimdall log <A>/<E>/<R>`** prints `run.jsonl` as today. `--run N` prints the Nth run before it (1 = the one before), from `log/`. An N past what is kept is refused, naming how many are kept and `[run] log.runs`.
- **Files:** `framework/runner/events.py` (`RunLog`), `framework/runner/tools.py` (`RunFolders`: a `run_logs` property for `log/`, beside `run_log`, `:656`), `framework/runner/paths.py` (`LOG_DEFAULTS`, `:93`), `framework/runner/cli.py` (where `RunLog` is opened, `:1943`; `cmd_log`, `:3148`; `heimdall log`'s parser, `record_options`), `framework/runner/watch.py` (`follow_file`, `:780`), `tests/runner/test_runlog.py`, `docs/reference/` (regenerated), `docs/live/live-view.md`.
- **Check:** `(cd framework && python3 -m runner.docs)`; `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_runlog.py tests/runner/test_paths.py tests/runner/test_status.py`.
- **Seam:** `RunLog`, in a scratch record folder, opened and closed 7 times with `runs = 5`, each time fed a `run started` (each `t` one second later) and a `run finished`. Then `run.jsonl` holds the 7th run, `log/` holds the 3rd to 6th, and `heimdall log <R> --run 1` prints the 6th.
- **Blocked by:** P5.3.
- **Log:**
  - 2026-11-25: `events.kept_before(path, runs)` (the move and the window), `kept_runs(path)` (oldest first, by time then `-n`), `earlier_runs(path)`; `RunLog(path, run, runs=0)` moves before it opens (an OSError passed over, as its writes are); cli opens it with `log_settings()["runs"]`; `LOG_DEFAULTS["runs"] = 5`; `RunFolders.run_logs`; `heimdall log --run N` (a point with `--run` refused); `follow_file` scans only a file not named run.jsonl. test_runlog's first test now finds its earlier run in `log/` (the change). Seam: 7 runs at runs=5: run.jsonl holds run 7, log/ runs 3–6, `--run 1` prints run 6, `--run 5` refused with "4 kept" and `[run] log.runs keeps 5`; a many-run file moves whole. Check: runner.docs regenerated commands.md; test_runlog, test_paths, test_status 112 passed; every test naming run.jsonl or RunLog 214 passed.

## P6.2 A clean run's log, compacted · S
- **Acceptance:**
  - **When:** `RunLog` sees its run's `run finished` event. If every point of the run ended `done` or `skipped`, and `[run] log.compact` is true (the default), it rewrites `run.jsonl` to:
    1. the run's `run started` event;
    2. for each point, by index, its ending event as emitted, with `tools` added: a list of `{"tool", "code", "seconds"}` from the point's `exit` events;
    3. the `run finished` event.
    
    Every other event is dropped. The write goes to a temporary file in the same folder, then `os.replace`.
  - **Kept whole:** a run with a `failed` or `stopped` point, a run with `compact = false`, and a run with no `run finished` event (killed). These keep every event, as today.
  - **What `RunLog` holds in memory** for this is each point's ending event and its exits: no more than the compacted file.
  - **`[run] log.compact`** is true or false; the other `[run] log` keys stay whole numbers (`paths.py:135-145` checks each by its own type).
  - **`heimdall log`** prints a compacted log as the run's header, then one line per point (name, verdict, seconds, each tool's exit code), then its verdict.
- **Files:** `framework/runner/events.py` (`RunLog`), `framework/runner/paths.py`, `framework/runner/cli.py` (`cmd_log`'s printing), `tests/runner/test_runlog.py`, `docs/live/live-view.md`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_runlog.py tests/runner/test_paths.py`, then the fast suite.
- **Seam:** `RunLog` fed a whole run of 3 points (progress, phases, notes, exits):
  - all `done`: the file is 5 lines, and each point's line holds its `tools`;
  - one `failed`: the file is every event, as `test_the_run_log_keeps_every_event_but_lines_and_progress_once_a_minute` (`test_runlog.py:27`) expects;
  - no `run finished`: every event;
  - `compact = false` and all `done`: every event.
- **Blocked by:** P6.1.
- **Log:**
  - 2026-11-25: `RunLog(…, compact=False)`; with it, `_note` keeps the run's start, each point's index and start, its exits until it ends, then its record; `_compacted` at a clean `run finished`. The ending event carries no `index` (`execute.py:864`), so the record takes the start's, and its `started` (as the hub's records do), from which `heimdall log` prints the time. `LOG_DEFAULTS["compact"] = True`; `log_values` checks a bool by its default's type. `cli.compact_line` prints a point's line. P6.1's miss: `heimdall log --run` needed a completion kind (`complete.FREE`), its own commit. Seam: all done gives 5 lines with `tools`, `started`, `index`; one failed, no end, compact false keep every event; `heimdall log` prints `   a: done after 5.0s (pythia 0 · rivet 0)` and the verdict; `compact = 1` refused. Check: test_runlog, test_paths 77 passed; every test naming the run log 453 passed, then test_complete 22 passed. Phase suite: 2870 passed.
