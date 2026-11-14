# Phase 0 · Measure

### Step 0.1 · The design's numbers again, and completion's (XS)
- **Acceptance:** `.plans/implementation/10_daemon/Measure.md` holds, each three times warm with the command that made it: `python3 -c pass`; `heimdall where`; `heimdall runs`; `heimdall __complete heimdall run ` (R5); and `python -X importtime framework/bin/run where`'s cumulative times for `runner.cli`, `runner.cluster`, `runner.tools`, `runner.config`, `runner.setup`, `pathlib`. Beside each, the design's figure and the difference. The machine's load (`uptime`) at the time.
- **Files:** `Measure.md` only.
- **Check:** each row's command, as written in `Measure.md`, run once more gives a figure within 30% of its row.
- **Blocked by:** none.
- **⏸ when** a trivial call (`where` or `runs`) exceeds 300 ms warm: stop here (00_Plan, Milestones).

## Log
