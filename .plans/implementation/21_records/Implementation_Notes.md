# Implementation Notes

Each decision made off the plan: its date, step, why and where.

## 2026-11-30, P2.3: `repeats` is keyed by level first

The plan's form, `repeats: {tag: {msg: count}}`, has no level, and the view keeps its counts by level (`watch_reducer`'s `said[level]`). The event carries `repeats: {level: {tag: {msg: count}}}`. It holds what the bus was not told as often as it came (`status.Reader.repeats`), so the view replaces its live count with the attempt's: a message said once and seen 3 times is 3, a message whose digits differ from one said is its own count, `…` the count past `SIGNALS`. Stated in `docs/live/event-volume.md`.

## 2026-11-30, P4.2: `shellrc` keeps its own writer

`recipes/build_stack.py` loads `shellrc.py` by its path (`spec_from_file_location`), so it can import nothing of the package: `from .fileio import …` would fail there. `shellrc._write` keeps its own body whole, and is one of `fileio`'s two named exceptions (its docstring, `docs/live/records.md`).

## 2026-11-30, P4.1: `runner.md` edited, on the developer's order

The developer chose (asked at the block, Implementation_Issues) to edit `docs/stable/internals/runner.md`: a row `| 0 | `fileio.py` | records' one writer and reader |`, and three phrases tightened without changing a claim so the page stays under its 12,000-byte cap ("with a declared rank" → "a declared rank"; "and the graph has no cycles" → "with no cycles"; "(a subpackage's too)" dropped; "the half whose layering was checked held" → "the checked half held"). 11,995 bytes.
