# P5 · Asks down

Blocked by: P2. Size: M. Verified when: a test's two jobs stop cleanly on an ask; `runs -s` on a Slurm submission asks first and `scancel`s only on a second stop or `--force`.

**5.1 Ask files (M).** `heimdall runs -s / --pause / --jobs` write the run's ask (`launch.json`'s `asks`) or a job's (`jobs/<id>/ask.json`); each job reads them at each heartbeat and acts as its signals do today (`session_signals.py`); locally the signal still rings at once (`cli_runs.py:59, 356, 645`). Files: `cli_runs.py`, `session_signals.py`, `launch.py`, `jobqueue.py` (its asks are the model). Check: `python -m pytest -q tests/runner/test_runs*.py tests/runner/test_signals*.py`.

**5.2 A Slurm stop, clean first (S).** `runs -s` on a submission (`cli_runs.stop_named`, `cli_runs.py:25`) writes the run's stop ask and says what it stops (the jobs, their points running); the points end cleanly, partial outputs kept; a second `-s`, or `--force`, `scancel`s (`cluster.cancel`, `cluster.py:760`). Files: `cli_runs.py`, `cluster.py`. Check: `python -m pytest -q tests/runner/test_cluster*.py -k stop`.
