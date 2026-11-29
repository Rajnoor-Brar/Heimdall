---
id: live-disk
summary: a full disk is one line, not a traceback; a free-space floor refuses a run or a drawing first; a set's files written whole, its stamp out first and in last
affects: live-runs, outputs
issue: I-198, I-199
---

# A full disk, and the floor before it (live)

## Now holds

- An `OSError` of `ENOSPC` or `EDQUOT` reaching `cli._main` is said as one error and exit 2: "no space left on the device: could not write <file>", `where` its folder, the hint that filesystem's free GB and "clear space and run again" (`cli.full_disk`). A worker goes through the same `_main`, so its log gets the line. Any other `OSError` is raised as before.
- `machine.toml`'s `[disk] free_gb` (`paths.disk_settings`, over `DISK_DEFAULTS`, default 1; a number ≥ 0, `0` off; an unknown key or a bad value refused naming the file) is the free space a run or a drawing needs. `paths.check_free` measures each filesystem once, a folder not yet made at its nearest existing parent, and refuses naming each one under the floor, with its free GB, and the hint "clear space, or lower [disk] free_gb in machine.toml".
- `configure.commit` checks it first, for the records and results roots and the registry: every `run`, queued, swept, detached or on a cluster, is refused before its Run's `config/` or its entry is written. `plot` and `stats` check the results root before they draw or measure, in a job or here. `--plan` is not measured.
- Written whole, then renamed: a set's `statistics.csv` and `statistics.json` (`stats.table._whole`), its stamp `inputs.sha256` (`record.write_atomic`), the across document (`plotdoc.write_across`, `.partial`), and a cluster submission's `pre`, `points` and `finish` scripts (`record.write_atomic`).
- `measure` takes a set's stamp out before it clears and measures the set, and writes it last, as before: a measuring stopped between the set's files leaves no stamp, so the next drawing measures the set again. `plot._clear` removes a set's folder only when it is a real folder under `results/` (V164); the stamp's removal does not depend on it.

## No longer holds

- A full disk ended a command in a traceback, and nothing kept a run from starting on a disk about to fill.
- The csv and its sidecar, the stamp, the across document and the cluster scripts were written in place, so a stop mid-write left half a file. Where `plot._clear` left a set's folder (a link), a stale stamp could keep a torn pair as "unchanged: kept".

## Decisions

- **V442** A full disk is said, not traced: it is the user's to clear, and the file it stopped on is what they need to know.

- **V443** A free-space floor, `[disk] free_gb`, default 1 GB, refuses a run or a drawing before it writes: a part-written run on a full disk costs more than a refusal. It is the machine's (one disk, one setting), not a work dir's.
- **V444** A set's stamp goes out first and in last, and each of its files is written whole: `measure` keeps a set by its stamp, so a stamp left over a torn pair would keep it.
- **Off the plan** (round 13's implementer, awaiting the developer's yes): the floor is checked in `configure.commit` itself, which every run path reaches first, and in `cmd_plot` and `cmd_stats`, so a plain drawing is refused too; `recipes/build_stack.py`'s `MACHINE_TABLES` takes `disk`, since the stack build refuses a table it does not know; and the stamp is unlinked explicitly, so the order holds where `plot._clear` leaves a set's folder.

## Stable pages need

- `live-runs`: a run that ends on a full disk says so in one line; a run is refused under the floor before it is configured.
- `outputs`: plot and stats refuse under the floor; a set's stamp is out while it is measured.
- the machine's settings (`recipes/machine.template.toml` holds `[disk]`, commented).
