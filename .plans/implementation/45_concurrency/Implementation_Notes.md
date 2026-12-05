# Implementation notes

Decisions made off the plan, each with its date, step, why and where.

- **2026-12-06, P2.1: `_to_slurm`'s stage test.** It tested for a stage named `run` (`cli.py`), which `stage_list` refuses, so any `--stages` list stayed on a login node: `--stages points` ran its points there, unchecked by K7's guard. It now tests for `points`, so such a list is refused there with `--here` as its hint, as every other run-only option is. Why: the plan's "`run` among its stages" repeats the bug; K7 is about points run on a login node. Where: `framework/runner/cli.py` `_to_slurm`; `docs/live/concurrency.md`.
- **2026-12-06, P2.1: where the check sits.** `session_plan.refusals` (configuration), guarded by `request.here`, a new `RunRequest.here` and `RunRequest.force`; `cluster.refusals` calls the same `live_submission`. A detached worker repeats it from its argv, harmlessly.
