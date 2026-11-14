# Implementation notes

Each decision made off the plan: its date, step, why and where.

- **2026-11-14, 2.1 · the v2 refusal's wording.** R2 says a table in a v2 file is refused "naming `[errand] form`"; no such key exists (a file's form is detected: `v3.is_v3`). The refusal says `serial = { auto_mode = … } needs a v3 file`, hint `give an integer, or write the file in v3 form ([cfgs], an [errand] chain)`. Where: `config._serial`.
- **2026-11-14, 2.1 · `[configuration.serial]` too.** The plan names `[errand.serial]` (`run.toml:130-134`); a configuration's serial is its own schema entry (`[configuration.serial]`, `type = "int"`), so it became `int|table` as well, or Functional §1's override "either form" is refused.
- **2026-11-14, 2.2 · `heimdall cluster` writes `config/` at a submission.** R4 says a points-only job writes nothing "(its submission did)"; at `e6c695a` no submission wrote a snapshot (the finish job did, after the points). `cmd_cluster` now calls `record.write_snapshot` with the stages before `clustermod.submit`, a dry run not. Where: `cli.cmd_cluster`.
- **2026-11-14, 2.2 · `[writes.<tag>].card` is the swept values' lines.** The point's card source holds every line the runner wrote (events, threads, the fixed values as well); Functional §4 says "what those values gave each tool". The lines whose origin is a swept quantity are `writes`; the others go to `[given.<tag>].runner_lines`, so nothing of what the tool was given is lost (V325). Seen at the ⏸ on A2's configuration.
- **2026-11-14, 2.2 · `pre` and `post` are names a point cannot take**, beside R6's list, since the stages' folders are `config/pre/` and `config/post/`.
- **2026-11-14, 3.1 · R7's line without "(round 11b asks)".** Code names no plan; the line ends `a new serial, 04_default`. Where: `serials.choose`.
- **2026-11-14, 3.1 · "newest" is the latest written `baseline.toml`**, by its mtime (a copied Run that is touched later is newer); ties go to the larger number (V326).
- **2026-11-14, 3.1 · a stage's `point.toml` says `stage = "<folder>"`**, so `choose` counts a Run's points apart from its `pre`, `post` and combined folders.
- **2026-11-14, 3.2 · `records upgrade` takes Runs with a snapshot only.** R10 plans a Run from its snapshot; a Run without one falls back to its points.json's config, which an old fixture Run cannot plan (`test_records_upgrade_gives_the_old_files_a_format_and_a_copy` then never says "nothing to upgrade"). Such a Run is `heimdall migrate --snapshot`'s first. Where: `cli.given_upgrades`.
- **2026-11-14, 3.2 · the upgrade's points carry their marker's identity** (`record.recorded_identity`), not their plan's, so a point whose inputs changed since it ran reads changed on the next run and reruns in place (V328).
