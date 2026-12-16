---
id: live-draw-default-totality
summary: omitting draw defaults to totality only, with a log note when other sets exist
affects: plots-sets
---

# `draw` defaults to `totality`

**Now holds:** Leaving `[errand].draw`, `[cfgs.<name>].draw` and `[plot].draw` unset draws `totality` only. Other `[plot.sets]` entries are skipped at check, plan, draw and report time, with a log note (`no draw set: drawing totality only (skipping …)`) when any exist. `[plot.across]` and figure-level `sets` keep drawing every set.

**No longer holds:** Omitting `draw` defaults to drawing and checking every set in `[plot.sets]`.

**Stable pages need:** Update `plots-sets` ("Which are drawn") when crystallising.
