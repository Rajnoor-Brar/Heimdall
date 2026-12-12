# Round 43 · Implementation issues

Known before the round, so a suite's failure is named against them (read `.plans/Issues.md` at pickup for the current list): I-207's (palettes, twelve colours, mkhtmls), the stable pages naming `bars.py`, a shared basetemp's collisions when another session runs pytest.

The round's own issues follow, each dated with its step.

- **2026-12-12, P0.1: two `test_docs` failures at pickup** (`b5d8c25`, the tree before any of this round's edits, by `git stash`): `test_every_tool_folder_has_its_page` (round 51's `rt2yd`, its I4, named by round 50's review) and `test_the_generated_pages_are_current` (`docs/reference/settings/stack.md` stale: `b5d8c25` changed `recipes/settings.toml` and did not regenerate). Neither is this round's; both stay as found. 666 passed.
- **2026-12-12, P0.1: `py.py` at the repo's root** (`b5d8c25`, a PLY parser table, "automatically generated", written again 2026-12-12 12:13 by some run in the root) shadows the `py` module pytest imports: `python -m pytest` fails at import (`module 'py' has no attribute 'path'`), since `-m` puts the root first on `sys.path`. This round runs the `pytest` binary (same interpreter, the root not on the path). To the developer: delete it from the tree and ignore it, or say who writes it.
