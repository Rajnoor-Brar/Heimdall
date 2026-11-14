---
id: live-auto-serial
summary: a Run's baseline (serials.baseline); serial an integer or { auto_mode }
affects: errand-file, results-python, housekeeping, identity
---

**Now holds:** `serials.baseline_parts(errand, configuration)` lists what every point of a configuration is given before its own values: each tool the chain can run (a `@quantity` entry by every tool any of its values can choose, then the pre and post stages' and the generated cards' tables), each as its tool, its executable's sha256 (none when not built), its base cards' text and its table as written (but `timeout`, `stall_after`, `status`, `cores` and the base cards' paths); the fixed quantities' values; `events`, `threads`, `seed_type`, `manual_seed`; the chain as written (`@quantity` by name), `prelim`, `pre`, `post`; and the swept quantities' names. Not in it: a swept value or what it writes, `[plot]`, `[stats]`, `[report]`, a title, a tag, a description, the file's name or path, the work dir's path. `serials.baseline` is the sha256 of the parts as JSON with sorted keys. It is no point's identity: `record.identity_parts` is unchanged and nothing reruns for it. Nothing reads it yet.

*`serial`'s two forms.* `[errand] serial` and a configuration's `serial` (which overrides it, either form) are an integer, a fixed serial as before, or in a v3 file a table `{ auto_mode = "append_last" | "occupy_first" }` (`config.SERIAL_MODES`), which, like no serial, lets the runner number the Run: `Configuration.serial` is then `None`, `serial_auto` true and `serial_mode` the mode, `"append_last"` by default. Another mode is refused, listing both; another key is refused; a table in a v2 file is refused (a v2 file without a serial writes `<label>`). `Errand.serial` is the file's integer, else `None`. Nothing reads the mode yet: the runner numbers as before.

**Decisions:**
- **V322** A chain chosen by a quantity puts every tool its values can choose in the baseline, so a change to a tool's base card changes the baseline of a configuration that fixes the quantity to another tool.
- **V323** `serial = {}` is `append_last`; the mode is a configuration's, inherited like the serial, so a configuration's table replaces `[errand]`'s whole.

**Stable pages need:** [runner](../stable/internals/runner.md): the rank table gains `serials` (rank 3), the baseline; `test_docs.py::test_the_rank_table_is_the_runners` now also names it, beside the baseline's `scorecmd`. [errand-file](../stable/guide/errand-file.md): `serial`'s table form, beside the number the runner picks.
