# P6 · Slurm's leftovers, old records, docs, the suites

Blocked by: P3, P4, P5. Size: S. Verified when: a script written under a symlinked `$HIMINBJORG` holds the real path; the fast suite, then the slow, at the last commit.

**6.1 The script's paths resolved (XS).** `cluster.py:148`: `himinbjorg().resolve()`, and each `ROOTS` variable resolved (`cluster.py:152`, and the image branch, `:134`). Check: a test under a symlinked `$HIMINBJORG`. **Moved to round 59 by the gate (8), 2026-12-14:** done there, checked here.

**6.2 A failed task named (S).** The run's line says "1 failed: task 16 on n118" and its log's last line, read from its `state.json` or, when it died before writing one, its Slurm log. Files: `launch_read.py`.

**6.3 D8 and the docs (S).** `cluster.py`'s docstring; the live doc for the tree, the files and the watch; `heimdall log` reading a launch's jobs (and old `run.jsonl` and `events/`). Check: `python -m pytest -q tests/runner/test_docs.py`, then the suites.
