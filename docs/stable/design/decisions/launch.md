---
id: decisions-launch
summary: why the commands work as they do: one command tree, a launch's options, the late stages, the commands that read and change records, old Runs
---

# Decisions: launching and reading

What holds: [run flow](../../internals/run-flow.md), [everyday](../../start/everyday.md), [housekeeping](../../guide/housekeeping.md). Why a Run records as it does: [a run](run.md).

**A launch**

- **V664** A `-D` into `[file]` goes into the file as written, since it decides what is imported; every other goes over the merged errand.
- **V673** `--plan` says how many workers there would be, and how that was chosen.
- **V696** Each old command and flag was accounted for: carried, renamed or refused with its new name.
- **V697** The log's levels replaced the old logging flags; a key a file still holds by an old name is refused with its line.
- **V698** A launch carries its mark, definitions, cards and serial; launching a record reads its snapshot.
- **V677**, **V657** The overseer's state names its scheduler and job; a launch's hidden `--runs` sets the staff's beats for a test.
- **V699** One parser tree gives help, completion, preferences, refusals and the app's forms. A Run is asked one thing at a time.
- **V700** Where a launch runs: `--with`, else `[run] with`, else Slurm on a login node, else here; a choice nobody typed is said with its override.
- **V701** A direct launch names the other direct Runs on this host, since they share its cores.
- **V704** A launch pools its points into the library, and checks the disk first.
- **V706** A log level is given by name or number. `--log-intensity` and `--log-packaging` are the names; their first spellings still work.
- **V708** `parallelism` is refused, naming `[local] workers` and `[slurm] sizes`, not read as the new key: it had two meanings.
- **V718** A setting nothing reads is accepted and said to be unread. A refusal names no plan and no round.

**The late stages**

- **V684** The plot checks are handed to planning by its caller, so planning stands below them; a worker does not repeat them.
- **V685** Statistics, pages and report are each a stage that plans the Run again and runs over every point: `--points` narrows what runs, not what the Run draws.
- **V687** A statistics stamp hashes the code's text, so moving the code measured each study's sets once more.
- **V705** The plot document is written even when nothing is drawn, and the Run says how to draw it.
- **V714** A Run's report is built once every point is finished, whichever launches ran them.
- **V717** No page says how many points ran at once: that is a launch's, not the Run's.

**Reading and changing records**

- **V690** A point's attempts are its tries in `work.db`, shown in the shape they had.
- **V692** A point's folder is its record, so `clean` takes a stray one only with `--records`; an archive leaves the logs out but `attempts.jsonl`; `unify` refuses a Run with no end; `reproduce` runs the point through the staff.
- **V693** `<site>:A/E/R` is for reading, never for running.
- **V707** What a point's records cost is measured, and its code owns the number.
- **V715** The rewrite of a Heimdall 2 Run never follows a link into the library; a point that no longer plans to what it was leaves its whole Run as it is, unless accepted by name.
