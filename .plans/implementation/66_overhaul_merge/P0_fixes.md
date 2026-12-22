# Round 66 · P0 · Defects and loose ends

Names are 00 § How a step is done's.

### P0a · Round 65's review defects (?)

Filled at the pickup, each defect a step: its probe a test failing first, then the fix.

- **Log:**
  - 2026-12-22: pickup completed at `63a9abc0`. No round-65 review exists; the developer explicitly authorises proceeding with its missing gates recorded as risks. No inherited review defects invented or speculative fixes made. P0b proceeds.

### P0b · A name clash names its cause (S) · I-289

- **Acceptance:**
  - When points would share a directory (C11, `core/errand/sweep.py`'s `points`), the error names, for each swept quantity whose chosen values share a tag: the quantity, the values (index and value) and the tag, e.g. `ss: values 2 (1.0) and 3 (1) both tag as "1"`; then `N points would share M names, e.g. <one name>`. The hint: give that quantity distinct `tags`, one a value.
  - When no single quantity repeats a tag (two quantities' tags joining alike), the error gives the first three names and `… and N more`.
  - No identity, seed, point name or plan moves: the golden green; the reserved-name error unchanged.
- **Check:** `$T tests/core/errand/test_sweep.py tests/golden`.
- **Files:** `framework/core/errand/sweep.py`, its test; the new message in `docs/live/overhaul.md`'s Stable pages need, for `docs/stable/guide/validation.md`'s C11 row at round 67's crystallise (L8 a).
- **Seam:** `sweep.points` on a hand-made errand: a quantity with repeated `tags`; one whose values clean to the same tag (`"a b"`, `"a-b"`); two quantities whose joined tags clash.
- **Blocked by:** P0a.
- **Log:**
  - 2026-12-22: done, `c0a8babc`. New regression `tests/core/errand/test_sweep.py`: RED 4 failed / 1 passed with the old directory-only message; GREEN named check plus golden **16 passed / 3.94s**. Chosen values only, every colliding quantity, implicit tag cleaning, bounded joined-tag names and unchanged reserved-name refusal covered. Counter replaces quadratic duplicate-name counting; names and identities unchanged.

### P0c · The publish's leftover; the overseer's plan timed (S) · I-298, I-294

- **Acceptance:**
  - A launch's leftovers sweep (`initiator`) removes `live/work.db.*.tmp` and its `-journal` with an Info line naming each (A32); a test plants them.
  - `Overseer.write_manifest`'s `planned_run` timed on a copy of a real study's work dir's largest configuration (planning only, nothing run; the copy in scratch); if it takes more than one beat (`[runs]`' beat), it moves to a thread as the worker's does, with a test that beats are heard while it plans. The time goes in the log either way.
- **Check:** `$T tests/core/execution/test_initiator.py tests/core/execution/test_overseer.py`.
- **Files:** `framework/core/execution/initiator.py`, `overseer.py`, their tests.
- **Seam:** the initiator's sweep; the overseer's turn.
- **Blocked by:** P0b.
- **Log:**
  - 2026-12-22: cleanup Info regression RED **1 failed** (no events); GREEN named initiator/overseer check **36 passed / 8.46s**. Cleanup stays behind the existing overseer lock; each removed database publish/journal is named at Info. Timing attempted on an isolated `cp -a` copy of the largest registered Run (2,592 manifest points): planner refuses the snapshot's retired `[errand].parallelism` before planning, after **0.2194s**. No real input changed. I-294 timing blocked until P12a normalises old snapshots; no speculative thread change. P1's flag and chain work is independent of that timing.
