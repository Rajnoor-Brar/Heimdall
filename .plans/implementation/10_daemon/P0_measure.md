# Phase 0 · Measure

### Step 0.1 · The design's numbers again, and completion's (XS)
- **Acceptance:** `.plans/implementation/10_daemon/Measure.md` holds, each three times warm with the command that made it: `python3 -c pass`; `heimdall where`; `heimdall runs`; `heimdall __complete heimdall run ` (R5); and `python -X importtime framework/bin/run where`'s cumulative times for `runner.cli`, `runner.cluster`, `runner.tools`, `runner.config`, `runner.setup`, `pathlib`. Beside each, the design's figure and the difference. The machine's load (`uptime`) at the time.
- **Files:** `Measure.md` only.
- **Check:** each row's command, as written in `Measure.md`, run once more gives a figure within 30% of its row.
- **Blocked by:** none.
- **⏸ when** a trivial call (`where` or `runs`) exceeds 300 ms warm: stop here (00_Plan, Milestones).

## Log
- **0.1 done; ⏸ reached (2026-11-15).** [Measure.md](Measure.md): `heimdall where` 324–341 ms, `heimdall runs` 343–355 ms warm, both over 300 ms; completion 303–309 ms; `runner.cli`'s imports 160–169 ms. At a load average of 23–24 from other work, with the bare interpreter 2.2–3.1 times the design's figure. The check: the import table taken three times, each row within 6% of the others. By the milestone, 1.1 is not written; the developer decides whether the design's verdict holds: (a) measure again on an idle machine, then 1.1 if under 300 ms; (b) treat the bar as crossed and reopen design plan 10; (c) write the note as planned with these numbers.
- **Shelved (2026-11-15, the developer):** "Shelf the daemon as a potential idea for some other day." Neither verdict is recorded: 1.1's note and the lazy-imports issue are not written. Measure.md stays as the numbers a later look starts from; the design plan and audit 07 stay where they are.
