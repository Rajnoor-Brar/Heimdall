# Implementation notes

Each decision made off the plan: its date, step, why and where.

- **2026-11-14, 2.1 · the v2 refusal's wording.** R2 says a table in a v2 file is refused "naming `[errand] form`"; no such key exists (a file's form is detected: `v3.is_v3`). The refusal says `serial = { auto_mode = … } needs a v3 file`, hint `give an integer, or write the file in v3 form ([cfgs], an [errand] chain)`. Where: `config._serial`.
- **2026-11-14, 2.1 · `[configuration.serial]` too.** The plan names `[errand.serial]` (`run.toml:130-134`); a configuration's serial is its own schema entry (`[configuration.serial]`, `type = "int"`), so it became `int|table` as well, or Functional §1's override "either form" is refused.
