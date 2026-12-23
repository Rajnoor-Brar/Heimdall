---
id: live-pythia-record
summary: App_Pythia mends Vincia's shared daughters before HepMC sees them, skips an event its reader cannot take, and says so; a tool's notice is recorded
affects: tools-pythia, cxx-kits, identity
---

# Pythia's record, made fit for HepMC

## Now holds

- **Vincia's shared daughters are repaired.** Vincia gives the middle daughter of a 2 → 3 branching both parents, and `Pythia8ToHepMC` then leaves another daughter with none. `src/PythiaRecord.hh` lists the shared one under the parent that has no vertex yet, before the conversion. No momentum, status or id changes. A record the converter can take is not touched: the simple shower's output is byte for byte what it was.
- **An event HepMC's reader would stop at is skipped:** not written, not numbered, its σ not stamped. It is the backstop: with the repair none has been seen.
- **The sidecar and the summary** hold `repaired` and `skipped`, both counts of events. `written` leaves the skipped ones out.
- **App_Pythia says what it did to events,** once, at the end:

| Level | Said when |
|---|---|
| `notice` | events were repaired; Pythia gave up on up to 1 % of the events |
| `warn` | events were skipped; Pythia gave up on more than 1 %; a signal stopped it |

- **A status `log` at level `notice`** is a `tool.notice` record (criticality 1), and a point's provenance keeps it under the tool's `notices`, as it keeps `warnings`. It was dropped before.

## No longer holds

- "ReaderAscii: not enough implicit vertices" is no longer normal for a Vincia run. It came from 77–91 % of Vincia's direct-photoproduction events.

## Decisions

- **L29** Repair rather than skip: the parentless vertex is in most Vincia events, and only its rare form with a position (3 in 900,000) ends the reader. Skipping would only treat that form.
- The shared daughter keeps one parent rather than the two vertices being merged: a merge can close a loop with an initial-state branching, whose mother stands later in the record.

## Stable pages need

- `tools-pythia`: the sidecar's two keys, L29. `cxx-kits`: `PythiaRecord.hh`'s row, `log`'s level `notice`. `events`: `tool.notice`.
