# Implementation Notes

Each decision made off the plan: its date, step, why and where.

- **2026-11-30, P1.2.** `statstable.write_set(…, bars=)` shadows the module's own `bars()` loader inside it, so `write_set` loads the module through `_bars_module`, an alias of `bars`. The plan's names are kept; nothing a reader relies on changes.
- **2026-11-30, P1.1.** `--no-stat-bars` joins `cli_parse.NOT_PREFERENCES` ("the study's own setting", hint `[stats] bars = false`): `test_flags` requires each option to be a `[heimdall]` preference or say why not, and the key is the study's way to turn bars off.
- **2026-11-30, P1.2.** With bars off, the measuring's lines say `N summary image(s), bar graphs off` in place of `N bar graph(s)`.
