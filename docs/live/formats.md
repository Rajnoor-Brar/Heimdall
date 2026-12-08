---
id: live-formats
summary: the files plot reads, by their ending: YODA's as they are (.yoda, .yoda.gz, .yoda.h5), the others converted first (.root)
affects: plots, plots-data, runner, tools-overview
issue: none
code: framework/runner/formats.py, framework/runner/hepfiles.py
---

# The files plot reads (live)

## Now holds

- **One table, by ending** (`formats.ENDINGS`): every reader asks it, so a chain's products, a plot document's member, `heimdall u-res overlay` and reference data accept the same files. The ending alone decides, never the content.
- **Read as they are:** `.yoda`, `.yoda.gz`, `.yoda.h5`. A chain's products of these endings are what a point's pages read, and Rivet's own reference data (`rivet:<Analysis>`) is looked for as each in turn.
- **`.yoda.h5`** is read by YODA's Python; the runner's questions of text (which objects get pages, `/RAW` twins, counters, filled histograms) are asked of the text YODA writes from it, kept in memory, never written. A YODA that cannot read it (one built without HDF5) is refused with YODA's own words and how to tell: `HAVE_HDF5` in `$(yoda-config --includedir)/YODA/Config/BuildConfig.h`; the stack's `hdf5` option builds it with it.
- **Converted first:** `.root`, as a member's one curve or an overlay file.

## Decisions

- **D1 One seam** (round 51, design 25): a format is known in one place, and everything after it reads YODA.
- **R1 `.yoda.h5` needs no copy:** YODA reads it as it is; only formats YODA cannot read are converted to a file.
