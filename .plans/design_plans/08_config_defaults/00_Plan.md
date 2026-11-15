# 08 · Config defaults: presets, and an errand's name from its configurations

Stage 2, design plan. Source: audit [01 §1a, §1c](../../Audit/01_Defaults_Config_Libraries.md), answered 2026-11-13 (Q1.1, Q1.2–Q1.3 changed, Q1.5), refined by G9 and G12. **Approval:** given 2026-11-14, with the implementation rounds' gate ([index](../../implementation/00_Index.md)).

Specs: [Functional](Functional.md) · [Design](Design.md) · [Implementation](Implementation.md).

## Vetting

**1a presets.**
- **Useful: medium.** The defaults become one TOML file in the checkout that can be read, diffed and tested. `[file] presets = false` gives a bare document ("no options means no options"). Nothing changes for a config that says nothing, which Q1.2's answer chose over an explicit opt-in.
- **Cost: S–M, if the preset is an import.** `[file] import` already merges files in order, with the config's own tables winning, `drop` taking out a key, `only` choosing tables, and the record's snapshot listing every file read (`config.py:840-930`). A preset is a file imported first. Only two things are new: the `heimdall:` prefix, and a default value for `presets`.
- **A snag found today (G12):** the report's default is not a fixed list. `default_sections` and `default_recipe` (`report.py:311-337`) generate a Tools section, a Leaderboard on the first set measured, and a Pages section **per set drawn**, from the source. A recipe cannot say "one section per set" today. So the preset names the generated default (`default_sections = true`) rather than spelling it out. Spelling it out would need a recipe feature of its own, which is not worth it. **Settled 2026-11-14:** the preset lists them anyway, through two recipe features (`set = "*"`, and a `stats` section's first set measured), so no switch is needed.
- **What the user meets:** `heimdall run … --show-config` names `heimdall:default` as the source of the keys it gave.
- **Verdict: build.**

**1c an errand's name from its configurations.**
- **Useful: low-medium.** One key fewer in a file whose configurations each name their errand folder.
- **Cost: S.** A configuration's errand folder exists already, as `cfgs.<x>.name` (`[configuration.name]`, `run.toml:275`), used as `c.run_folder or errand.name` (`config.py:945`). What is new is that `[errand].name` stops being required (`run.toml:99-101`), and that the outputs of a whole errand (`--across`, compare figures, `heimdall ls`) need one name.
- **Verdict: build, narrowed:** an errand-level output takes `[errand].name`, or the one name every configuration shares, and is refused otherwise.

## Decisions taken

| Id | Decision |
|---|---|
| Q1.1 | **With no stats options, a drawing measures nothing and only redraws;** older statistics files stay. (The clearing step already does this, C1) |
| Q1.2, Q1.3 (changed) | **The preset is in Heimdall and is laid under every config by default.** `[file] presets = false` turns it off; a list names others; the config's own tables win, key by key |
| Q1.5 | **`cfgs.<x>.name` keeps its name;** there is no new `errand` key |
| G9 | **A Run's plot document names its presets, and a redraw reads them as they are now,** as code defaults are read today; the snapshot keeps a copy for `reproduce` |
| G12 | **Changed (2026-11-14): the preset holds what is made, the report's sections listed in it** as `[[report.section]]` tables (no `default_sections` switch); **the schema keeps the defaults of how**. Two recipe features are added for it: `set = "*"` and a `stats` section's own first set measured |

## Decision log (this plan)

| Decision | Chosen | Why |
|---|---|---|
| How a preset is merged | as an import, before the file's own imports | the same merge, `drop`, `only`, snapshot and `--show-config`; no third mechanism |
| Its path | `framework/presets/default.toml`, named `heimdall:default` | authored, versioned with the code that reads it, the same on every machine, tested by the suite (audit 1a) |
| The registry's `default=True` flag | removed; the preset's lists are the one owner | one fact, one owner (audit 1a, finding 4) |
| `[report].template` | takes the `heimdall:` prefix too | one resolver |
| Older plot documents (no `presets` key) | read as `presets = ["heimdall:default"]` | they were written under today's defaults, which the preset holds |
| A file's stem as its errand's name | no | the prompt says to raise an error when neither key is set |

## Not yet specified

- P1: whether `_assignment_of` and `_rebased` (`config.py`, called in `_imports`) handle a file outside every Assignment. The step's first test imports a preset and shows it.

## Always / Never

- **Always:** the fixture configs, unedited, give their outputs byte for byte; `--show-config` names the preset as the source of what it gave.
- **Never:** implicit layers beyond the one preset (none from Himinbjorg, none from the work dir); a preset in Himinbjorg.

## Phases

| Phase | Holds | Verified when | Blocked by | Size |
|---|---|---|---|---|
| P1 | `heimdall:` resolver; `presets` in `[file]`, imported first | a config importing `heimdall:default` explicitly gives the same `--show-config` as one that says nothing | none | S |
| P2 | the preset file; the code's fallbacks removed | fixture outputs byte for byte; `presets = false` with no `[stats]` measures nothing | P1 | S–M |
| P3 | plot documents name their presets | an older document draws as before; a new one carries `presets` | P2 | S |
| P4 | `[errand].name` optional | a file with no `[errand].name`, whose configurations name theirs, plans and runs; with neither, the error names both keys | none | S |

## Progress

| Phase | Status |
|---|---|
| P1–P4 | not started |
