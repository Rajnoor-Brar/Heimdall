---
id: live-overhaul-readers
summary: the commands that read a Run or work on its records, what they read, and what changed from Heimdall 2's
affects: runner, housekeeping, outputs, sites, verify
---

# Reading and working on a Run

The rest of Heimdall 3: [overhaul](overhaul.md).

**Now holds:**
- `heimdall status [CONFIG|AER [CONFIGURATION]]`, `show AER[/POINT[/TOOL]]`, `log AER[/POINT[/TOOL]]` and `run … --why` read a Run and print the lines Heimdall 2 printed (`core/ui/printers/house.py`). A point's attempts are its own task's tries in `live/work.db`, a sharded point's its merge's (`core/watcher/record.py`; its shards' are in `show`'s tries line), a point's or a tool's log its logstream's lines, and `log AER` each launch's `attempts.jsonl` lines and its staff's lines, info and above. What the records hold more is said after them (`show AER`: each point's tries and requeues). The overseer writes the Run's `points.json` once the points are through, before a post tool reads it, and again at the end. `runs` takes `--5`, `--10`, `--20`, `--50`, `--week` and `--month`.
- A Run's records are worked on by `heimdall u-rec diff|mark|reproduce|clean`, `u-lib list|verify|prune|adopt|archive|reinstate` and `unify SITE AER`, and `<site>:A/E/R` read in place by `status`, `show`, `log`, `u-rec` and `u-lib`. `diff` reads the Runs' `configs/` (`utilities/diff`); `reproduce` runs the point again through the staff, stages `pre,points,combine`, then compares its products (`utilities/reproduce`); `clean` (`core/offices/clean.py`) removes a stray `points/<p>/` only with `--records`, since a point's working folder is its record, and never `logs/`, a Run's account. An archive (`utilities/archive`) leaves a Run's logstreams out unless `--with-logs` but keeps `logs/attempts.jsonl`, so `runs` lists a reinstated Run. `unify` (`utilities/fetched`) refuses a Run fetched while it ran and renames the copy's `work.db` `meta.aer`. A job of a work dir is going when `runs` finds one of its Runs live. `from runner import results` is `core.tools.results` (L2 a).

- The library's modes: `existing_only` creates no entry for a missing point; `fill_only` writes no Run manifest and removes its links at the end, keeping the entries and the Run's account.

- A `run --wait` follows its own attempt. When its overseer ends, its durable `attempts.jsonl` verdict wins even if another singleton job already holds the Run’s live snapshot. A later attempt’s verdict cannot replace it.

**Stable pages need:** `housekeeping`, `outputs` and `sites` say where the records differ: tries in `work.db`, `clean` and `logs/`, `--with-logs`, a Run fetched while it ran.
