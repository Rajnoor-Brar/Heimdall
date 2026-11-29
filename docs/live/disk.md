---
id: live-disk
summary: a full disk is one line, not a traceback; a free-space floor refuses a run or a drawing first
affects: live-runs, outputs
issue: I-198, I-199
---

# A full disk, and the floor before it (live)

## Now holds

- An `OSError` of `ENOSPC` or `EDQUOT` reaching `cli._main` is said as one error and exit 2: "no space left on the device: could not write <file>", `where` its folder, the hint that filesystem's free GB and "clear space and run again" (`cli.full_disk`). A worker goes through the same `_main`, so its log gets the line. Any other `OSError` is raised as before.
- `machine.toml`'s `[disk] free_gb` (`paths.disk_settings`, over `DISK_DEFAULTS`, default 1; a number ≥ 0, `0` off; an unknown key or a bad value refused naming the file) is the free space a run or a drawing needs. `paths.check_free` measures each filesystem once, a folder not yet made at its nearest existing parent, and refuses naming each one under the floor, with its free GB, and the hint "clear space, or lower [disk] free_gb in machine.toml".
- `configure.commit` checks it first, for the records and results roots and the registry: every `run`, queued, swept, detached or on a cluster, is refused before its Run's `config/` or its entry is written. `plot` and `stats` check the results root before they draw or measure, in a job or here. `--plan` is not measured.

## No longer holds

- A full disk ended a command in a traceback, and nothing kept a run from starting on a disk about to fill.

## Decisions

- **V442** A full disk is said, not traced: it is the user's to clear, and the file it stopped on is what they need to know.

- **V443** A free-space floor, `[disk] free_gb`, default 1 GB, refuses a run or a drawing before it writes: a part-written run on a full disk costs more than a refusal. It is the machine's (one disk, one setting), not a work dir's.

## Stable pages need

- `live-runs`: a run that ends on a full disk says so in one line; a run is refused under the floor before it is configured.
- `outputs`: plot and stats refuse under the floor.
- the machine's settings (`recipes/machine.template.toml` holds `[disk]`, commented).
