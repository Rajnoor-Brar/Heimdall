# Implementation issues

Findings left open, each with its output and what it blocks.

- **P1.1 (2026-12-06): the plan's `logs/<point>/copies/` would change the golden identity.** Not built: the folder stays `shards/` (Notes, V568). Open for the developer: rename it at P3.3, beside the approved combine-fixture change, or keep it.
  - 2026-12-13, the developer: keep `shards/`; no identity moves. Closed.
