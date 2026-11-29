---
id: live-disk
summary: a full disk is one line, not a traceback
affects: live-runs, outputs
issue: I-198
---

# A full disk (live)

## Now holds

- An `OSError` of `ENOSPC` or `EDQUOT` reaching `cli._main` is said as one error and exit 2: "no space left on the device: could not write <file>", `where` its folder, the hint that filesystem's free GB and "clear space and run again" (`cli.full_disk`). A worker goes through the same `_main`, so its log gets the line. Any other `OSError` is raised as before.

## No longer holds

- A full disk ended a command in a traceback.

## Decisions

- **V442** A full disk is said, not traced: it is the user's to clear, and the file it stopped on is what they need to know.

## Stable pages need

- `live-runs`: a run that ends on a full disk says so in one line.
