# Phase 2 · One drawing of a Run at a time

Verified when: while one process holds a Run's drawing lock, each of the six drawing sites refuses that Run, naming the holder; the lock ends with its process.

### Step 2.1 · `cli.drawing(target)` (S)
- **Acceptance:**
  - R2–R5 hold: the context manager, its JSON line, the refusal, and no lock for `--plan` or `rank`.
  - Every `plot.draw` and `plot.measure` call of `cli.py` sits inside it (`grep` lists six; each is in the diff).
  - A process that dies holding it leaves nothing to clean: a new drawing takes it at once.
  - The live doc gains the lock, R4's message, and one sentence: on a file system where `flock` is local to a node (Lustre's `localflock`, old NFS; I-87), the lock holds on one node only.
- **Files:** `framework/runner/cli.py`; `docs/live/plot-command.md`; `tests/runner/test_plot.py`.
- **Test seam:** a child process (`multiprocessing`, a real `fcntl.flock`, not a fake) holds the lock on a scratch Run's folder; then `cli.drawing(target)` in the test raises, naming the child's pid; after the child is killed, it succeeds. One case calls `cmd_plot` with a scratch Run and `plot.draw` stubbed with its real signature, to show the site is wrapped.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_plot.py -k lock`
- **Blocked by:** 0.1.

## Log
- **2.1 done.** `cli.drawing(target)`: `flock(LOCK_EX | LOCK_NB)` on `target.parent / ".drawing.lock"`, then R3's JSON line; refused by R4 (`[N]` from `house.live_entries` by pid, hint `heimdall watch N follows it`, since round 01 landed the positional; else `by pid P`, `heimdall stop --pid P`). A folder this process already holds is re-entered without a second `flock` (`cli._DRAWING`), so a report inside a drawing (3.1) is the same drawing. All six sites are wrapped: `draw_run` (both branches), `cmd_plot`, `style_sync --replot`, `cmd_stats`, and the two `style_sync_across` replots through `_draw_locked`. `--plan` returns before any lock; `rank` never calls one (R5). Live doc: the lock, R4's words, the Lustre/NFS sentence (I-87), V314. Tests: `test_plot.py::test_a_second_drawing_of_a_run_is_refused_naming_the_first_and_a_dead_holder_leaves_no_lock` and `::test_the_lock_names_a_live_runs_number`, a real child process holding a real `flock`; `::test_every_drawing_site_of_the_cli_takes_the_lock`, six sites each after a `with drawing(` in its function; `test_snapshot.py::test_heimdall_plot_draws_under_the_runs_lock_and_is_refused_while_another_draws_it`, `cmd_plot` on a recorded scratch Run with `plot.draw` stubbed at its real signature. On the old code they fail at `cli.drawing` (no such attribute). Check: `test_plot.py test_snapshot.py`, 183 passed.
