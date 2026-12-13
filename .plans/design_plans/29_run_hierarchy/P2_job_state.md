# P2 · The job level: `launches/<stamp>/`, `state.json`, the second pass

Blocked by: P1. Size: M. Verified when: two points jobs over one Run in a test each run every point once, say no held point, and a job killed mid-point leaves its point to the other.

**2.1 The launch folder (S).** `launches/<stamp>/launch.json`: the phases, the jobs expected, the units and their events, the points complete at launch, an `asks` table. Written by the launch for a local run and by `--with slurm` (replacing `cluster/<stamp>/`'s `jobs.toml` fields it repeats); a reader of `cluster/<stamp>/` kept for old records. Files: `cluster.py` (`write_record`, the script paths), `session.py`, a new `launch.py`. Check: `python -m pytest -q tests/runner/test_cluster*.py tests/runner/test_session*.py`.

**2.2 `state.json` and its heartbeat (M).** Each job writes `jobs/<id>/state.json` (overwritten) at each change and every `[runs] heartbeat` seconds (default 10): host, pid, attempt, stages, state, the points done, failed, stopped, the running ones a line each. `<id>`: `<label>-<job>_<task>` on Slurm, the registry id locally; a Slurm requeue keeps the id and raises `attempt`. Files: `execute.py` (`run_points`), `launch.py`. Check: as 2.1, and `tests/runner/test_execute*.py`. Seam: `execute.run_points` with fake units.

**2.3 A sibling's lock silent, and the second pass (M).** A unit another job holds is passed over with no event and no skip; at the end of its pass a job returns to those, runs each now free and not complete (under its lock, re-checked, as `execute.py:524` does) and leaves those still held. Files: `execute.py` (`run_points`, `run_point`). Check: a test of two `run_points` in two processes over one Run, one killed mid-point. Seam: two real processes (no fake lock).
