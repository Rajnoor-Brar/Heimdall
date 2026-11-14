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
