# Implementation notes

Each decision made off the plan: its date, step, why and where.
- **2026-11-15, 1.1: the loader is a module of its own, `derived` (rank 1),** not functions in `plotdoc`: `plot.validate` (rank 4) calling into `plotdoc` made an import cycle (`plot -> plotdoc -> plot`, `test_imports`). **`--style-sync` builds the config's derived axes for its check** of the config's sets, since the document's are the old `[plot]`'s. **A set naming a derived axis is still refused** by `check_figures` ("no point of the configuration sets"); that is 2.1's (R3), so 1.1's sync test syncs `[plot.derived]` alone. Keys beyond the four, and a `part` that is not a whole number from 0, are refused in `derived.axes` too: the schema checks `[plot.derived]` only as a table.
