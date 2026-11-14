---
id: live-auto-serial
summary: a Run's baseline, what a configuration gives every point before its own values (serials.baseline)
affects: errand-file, results-python, housekeeping, identity
---

**Now holds:** `serials.baseline_parts(errand, configuration)` lists what every point of a configuration is given before its own values: each tool the chain can run (a `@quantity` entry by every tool any of its values can choose, then the pre and post stages' and the generated cards' tables), each as its tool, its executable's sha256 (none when not built), its base cards' text and its table as written (but `timeout`, `stall_after`, `status`, `cores` and the base cards' paths); the fixed quantities' values; `events`, `threads`, `seed_type`, `manual_seed`; the chain as written (`@quantity` by name), `prelim`, `pre`, `post`; and the swept quantities' names. Not in it: a swept value or what it writes, `[plot]`, `[stats]`, `[report]`, a title, a tag, a description, the file's name or path, the work dir's path. `serials.baseline` is the sha256 of the parts as JSON with sorted keys. It is no point's identity: `record.identity_parts` is unchanged and nothing reruns for it. Nothing reads it yet.

**Decisions:**
- **V322** A chain chosen by a quantity puts every tool its values can choose in the baseline, so a change to a tool's base card changes the baseline of a configuration that fixes the quantity to another tool.

**Stable pages need:** [runner](../stable/internals/runner.md): the rank table gains `serials` (rank 3), the baseline; `test_docs.py::test_the_rank_table_is_the_runners` now also names it, beside the baseline's `scorecmd`.
