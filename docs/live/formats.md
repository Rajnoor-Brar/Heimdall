---
id: live-formats
summary: the files plot reads, by their ending: YODA's as they are (.yoda, .yoda.gz), the others converted first (.root)
affects: plots, plots-data, runner, tools-overview
issue: none
code: framework/runner/formats.py
---

# The files plot reads (live)

## Now holds

- **One table, by ending** (`formats.ENDINGS`): every reader asks it, so a chain's products, a plot document's member, `heimdall u-res overlay` and reference data accept the same files. The ending alone decides, never the content.
- **Read as they are:** `.yoda`, `.yoda.gz`. A chain's products of these endings are what a point's pages read.
- **Converted first:** `.root`, as a member's one curve or an overlay file.

## Decisions

- **D1 One seam** (round 51, design 25): a format is known in one place, and everything after it reads YODA.
