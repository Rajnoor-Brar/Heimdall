---
id: live-overhaul-readers
summary: the new tree's readers of a Run (round 64 P10a, P10b): what they read in the new records, and what changed from today's
affects: runner, verify
---

# The overhaul's readers of a Run, while they are built

[overhaul](overhaul.md) says what holds for the new tree as a whole.

**Now holds:**
- A Run is read as today's readers read it (round 64): `framework/bin/heimdall status [CONFIG|AER [CONFIGURATION]]`, `show AER[/POINT[/TOOL]]`, `log AER[/POINT[/TOOL]]` and `run … --why` print today's lines (`core/ui/printers/house.py`, today's `house_status` copied). A point's attempts are its own task's tries in `live/work.db`, a sharded point's its merge's (`core/watcher/record.py`; its shards' are in `show`'s tries line), a point's or a tool's log its logstream's lines, and `log AER` each launch's `attempts.jsonl` lines and its staff's lines, info and above. What the new records hold more is said after today's lines (`show AER`: each point's tries and requeues). The overseer writes the Run's `points.json` (today's manifest) once the points are through, before a post tool reads it, and again at the end. `runs` takes today's `--5`, `--10`, `--20`, `--50`, `--week` and `--month`.
- A Run's records are worked on as today's commands work on them (round 64 P10b): `framework/bin/heimdall u-rec diff|mark|reproduce|clean`, `u-lib list|verify|prune|adopt|archive|reinstate` and `unify SITE AER`, and `<site>:A/E/R` read in place by `status`, `show`, `log`, `u-rec` and `u-lib`. `diff` reads the Runs' `configs/` (`utilities/diff`); `reproduce` runs the point again through the new staff, stages `pre,points,combine`, then compares its products (`utilities/reproduce`); `clean` (`core/offices/clean.py`) removes a stray `points/<p>/` only with `--records`, since a point's working folder is its record, and never `logs/`, a Run's account. An archive (`utilities/archive`) leaves a Run's logstreams out unless `--with-logs` but keeps `logs/attempts.jsonl`, so `runs` lists a reinstated Run. `unify` (`utilities/fetched`) refuses a Run fetched while it ran and renames the copy's `work.db` `meta.aer`. A job of a work dir is going when `runs` finds one of its Runs live. `from runner import results` is `core.tools.results` (L2 a). `retrieve` and `site init|send|do` move with the offices in round 65.

- Library modes keep today's boundaries: `existing_only` creates no entry for a missing point; `fill_only` writes no Run manifest and removes its links at the end, keeping the entries and the Run's account.

- A `run --wait` follows its own attempt. When its overseer ends, its durable `attempts.jsonl` verdict wins even if another singleton job already holds the Run’s live snapshot. A later attempt’s verdict cannot replace it.

**Stable pages need:** at the switch (round 65), the runner's pages on `status`, `show`, `log`, `u-rec`, `u-lib` and the sites say where the new records differ.
