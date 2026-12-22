---
id: live-overhaul-decisions-63
summary: the overhaul's decisions made by round 63's implementer (Slurm, the watcher and the app), awaiting the developer's yes
affects: runner, verify
---

# The overhaul's decisions, round 63

What round 63's implementer decided off its plan, numbered as the decisions are; each is what the code does now, and awaits the developer's yes (.plans/Notes.md). Rounds 61–62's and the developer's own are in [overhaul-decisions](overhaul-decisions.md); [overhaul](overhaul.md) says what now holds.

**Decisions** (round 63, made by its implementer, 2026-12-20):
- V664 · A `-D` into `[file]` (`file.import`, `file.presets`, `file.drop`) goes into the file as written, since it decides what is imported; every other `-D` goes over the merged errand, each table on its path copied, so an imported file's tables are never written (`config_chain.file_sets`, `apply_sets`; on `main` and copied).
- V665 · The foreman and worker take `settings.runs()` (defaults under machine.toml's `[runs]`) under what they are given, unchecked; a launch's `--runs` is checked once, in `run` and `staff`. A retired key's Notice is crit 1.
- V666 · A foreman's fixed count of workers is `--slots N` on `staff foreman` (`Foreman(slots=)`), since `--workers` names process or inline workers.
- V667 · The initiator writes no log stream: its Notices go into `meta.notices`, and the overseer logs them at its start.
- V668 · `[slurm] image` holds only for a plan made inside the image it names; any other plan is refused, as its points' identities are of other binaries (round 63 refused the key everywhere).
- V669 · The overseer names a foreman `fNN` when it submits it and passes `--who fNN` to the script; its `Hello` keeps that name. `spread` is today's, its placement in the Submitter's thread, the node given as `--nodelist`; a node's foreman has the largest `sizes` entry its gap holds, so every script is written at launch.
- V670 · Walltime is `--signal=B:USR1@<stop_before>`, as today's scripts (design 01 corrected from `USR2`).
- V671 · A walltime requeue sent by the task's live holder keeps its fence; the fence moves at the next lease, and on a suspect task's way back to `ready`.
- V672 · `run … --wait` prints the plain lines (`core.ui.printers.plain`: each change, the Run's line once a minute), as `runs -w --plain` does.
- V673 · `--plan`'s cores lines speak of workers (`initiator.workers_of`) and say how they were chosen.
- V674 · The Runs scan reads `$HEIMDALL_RECORDS`, this work dir's `records/` and each registered work dir's, read only; an AER may be named by a unique tail.
- V675 · `kill` reads the overseer's own job from the attempt's `submitted` line beside `staff`'s rows.
- V676 · A point with no task in this launch (and not complete) is marked `in_launch = false` and left out of the point and event totals, so the watcher counts nothing.
- V677 · `overseer.state` names its scheduler and job (`$SLURM_JOB_ID` on Slurm).
- V678 · A foreman gone by `Bye` has health `''` (shown `—`), its state saying why; only a `lost` one is `lost`.
- V679 · The app carries the prototype's styles (`base`, `watch`, `runs`, `run`, `commands`.tcss, `RunHeader` for its `SummaryHeader`), themes (`schemas/style/ui_themes.toml`), formatting, header and log panel; not its chrome (nav rail, work dirs bar, density, tall/short modes, banner). The tabs are a `ContentSwitcher` on `[` and `]`; the worker table has a row per tool.
- V680 · Every test run goes under `systemd-run --user --scope -p MemoryMax=4G -p MemorySwapMax=0` beside `taskset`/`nice`; `keys.gate` raises outside a running loop.
