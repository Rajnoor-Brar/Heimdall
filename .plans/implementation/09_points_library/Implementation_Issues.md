# Implementation issues

Each finding left open: its output and what it blocks.

## Points of one Run, or one sweep, that are one physics share an entry, and run in parallel the second is skipped

Found at 2.1 by the slow suite. Under the default, two points whose inputs differ in name only (a quantity no tool reads into a card, or one an `exec` tool reads apart from its cards) have one library key, so they are one entry. Run at once (`parallelism` > 1), the first takes the entry's lock and the other is skipped as running in another session; the run ends `… skipped` for it, not `done`, though the entry completes and the next run finds it complete. In a sweep of runs, a later configuration of the same physics is from the library, not run. Output (`tests/integration/test_gates_parallel.py`'s `chk` errand, points `a`…`d` with `fail = 0, 1, 0, 0`, `parallelism = 3`, before its pin):
```
── point 3/4: c: running in another session …
1 done, 1 failed, 2 skipped
failed:
   b  [check] check exited with exit code 1
```
The same in `test_detached_runs.py` (`det`: `1 done, 1 failed, 2 skipped`), and `test_gates_run_sweep.py` (`sw`'s configurations a and d, `pipe`'s x and y: the second's points never start). Those four scratch errands are pinned to `library = false` (R4: they test parallel points and gates, which the shared entry would hide). Before this round the same held for an errand that wrote `library = true`. A study's points of one Run normally differ in their cards; whether one Run's points of one key should wait on the entry and count as from the library, rather than be skipped, is the developer's. Blocks nothing in this round.
