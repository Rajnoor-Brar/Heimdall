---
id: live-seeds-library
summary: a point from the library keeps the seed it was made with, a seed = "random" point too: the library key holds the seed rule, not a drawn value
affects: identity, scale
code: framework/runner/record.py
---

# Seeds of library points (live)

## Now holds

- **A point the library gives keeps the seed it was made with** (`record._library_seed`): its provenance's, whatever this plan's seed rule would draw. The library key is the point's identity, which holds the seed rule (`"generator"`, `["manual", seed]` or `"random"`), never a seed drawn by `"random"`.
- **So `seed = "random"` draws once per setup:** a later Run, or Errand, of the same setup links the entry and its events. Fresh events take `--rerun` (which replaces the entry for every Run that links it) or `library = false` on that configuration.
- **Seed replicas** (`to = { "<tool>/seed" = true }`) are entries of their own: under `"identity"` the replica value is in the generator's setup, under `"manual"` the seed itself is in the key. Two Runs' replica `s1` of one setup are the same events: merge replicas within a Run (`combine`), not the same replicas across Runs.

## No longer holds

Nothing: this states what the code did already.

## Decisions

None.

## Stable pages need

- guide/scale.md, "Seeds": a library point keeps its first seed, `"random"` too; fresh events by `--rerun` or `library = false`.
