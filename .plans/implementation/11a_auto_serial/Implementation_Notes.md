# Implementation notes

Each decision made off the plan: its date, step, why and where.

- **2026-11-14, 2.1 · the v2 refusal's wording.** R2 says a table in a v2 file is refused "naming `[errand] form`"; no such key exists (a file's form is detected: `v3.is_v3`). The refusal says `serial = { auto_mode = … } needs a v3 file`, hint `give an integer, or write the file in v3 form ([cfgs], an [errand] chain)`. Where: `config._serial`.
- **2026-11-14, 2.1 · `[configuration.serial]` too.** The plan names `[errand.serial]` (`run.toml:130-134`); a configuration's serial is its own schema entry (`[configuration.serial]`, `type = "int"`), so it became `int|table` as well, or Functional §1's override "either form" is refused.
- **2026-11-14, 2.2 · `heimdall cluster` writes `config/` at a submission.** R4 says a points-only job writes nothing "(its submission did)"; at `e6c695a` no submission wrote a snapshot (the finish job did, after the points). `cmd_cluster` now calls `record.write_snapshot` with the stages before `clustermod.submit`, a dry run not. Where: `cli.cmd_cluster`.
- **2026-11-14, 2.2 · `[writes.<tag>].card` is the swept values' lines.** The point's card source holds every line the runner wrote (events, threads, the fixed values as well); Functional §4 says "what those values gave each tool". The lines whose origin is a swept quantity are `writes`; the others go to `[given.<tag>].runner_lines`, so nothing of what the tool was given is lost (V325). Seen at the ⏸ on A2's configuration.
- **2026-11-14, 2.2 · `pre` and `post` are names a point cannot take**, beside R6's list, since the stages' folders are `config/pre/` and `config/post/`.
