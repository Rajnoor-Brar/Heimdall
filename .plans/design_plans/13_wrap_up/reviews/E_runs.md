# Review E: runs, the view, round 12 (rounds 01, 02, 12)

Rules: [README](README.md). Cite review A's suite counts.

## Rounds

- **01 queue and jobs** (`01_queue_and_jobs`):
  - `jobqueue.py`;
  - `--queued-to` puts a job last in its queue; `--priority`, `prioritise`;
  - `stop`, `cancel`, `forget`;
  - `runs`' actions as flags.
- **02 live view** (`02_live_view`):
  - fitted to the terminal;
  - statistics and pre and post counts;
  - a late watcher's snapshot;
  - one `run.jsonl` a run.
- **12 resolve**: `176de36..876295e`, the plan at `10f8c39`, its record in Notes. Include the I-79 commits after it (`2ff06e9`, `31b96d3`, `157db87`): the same session made them.

## Riskiest claims, to prove or break

1. **The queue under contention:**
   - two `--queued-to` asks on one job at once keep the order (the lock);
   - a run stopped mid-queue starts its followers, unless `--hold` was given.
   - Probe it with real detached runs of the fixture work dir, then read the registry.
2. **A late watcher's snapshot equals what a watcher from the start sees,** at the same moment.
3. **The live view's layout** (round 12's `_layout`, `framework/runner/watch.py`):
   - widths from 0 to 4 tools, a name longer than the terminal, hours in the ETA, and a terminal 40 columns wide;
   - no row passes the width.
4. **Round 12's claims:**
   - V434: `--plan` writes nothing;
   - V436: points sharing a library entry run it once;
   - V439: a list of pages orders curves by value;
   - C4: `make counts`.
   - Read each against its test.
5. **The legacy gate** (`tests/integration/test_gates_p1.py`):
   - its thresholds catch a 5 % shift;
   - `values()` reads a histogram that has no errors.

## Extra sweeps

The 2026-11-08 audit's oversights, over the queue and the registry:
- kill -9 on each write path of `runs.py` and `jobqueue.py`;
- two users on one Himinbjorg;
- clocks and time zones in ETAs and `--week`;
- 10⁴ points and 50 queued configurations in `heimdall runs` and the view;
- free disk before a run.
