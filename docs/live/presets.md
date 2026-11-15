---
id: live-presets
summary: Heimdall's presets, framework/presets/<name>.toml, named heimdall:<name> as an import or a report template
affects: errand-file, settings-errand, settings-report, reports, plots-statistics
---

**Now holds:** an import may name one of Heimdall's presets, `heimdall:<name>`, which is `framework/presets/<name>.toml` in the checkout (`config.preset_path`). It is read as any imported file: its tables laid under the importer's, which win key by key, its keys under the importer's assignment (a preset is in no assignment's folder). A name with no preset is refused, `no preset 'heimdall:<name>'`, the hint listing the presets there. A report's `template` may name a preset too: its `[report]` is the template, its other tables ignored there. `heimdall:default` is the one preset.

**What `heimdall:default` holds:** `[stats] metrics`, the metrics a table computes (the eleven scored, `n_eff` shown, the two gates among the scored), and `[ranking] metrics`, the eleven scored, each of weight 1, in the registry's order. The file is their one owner: the registry has no `default` flag. Code that needs the defaults where no config is to hand (a table naming no metrics, `heimdall explain`, a page's bar graphs, a point's told values) reads them from the file (`stats.presets`, read once a process). The sidecar's `default` key for a metric is still written, true when the preset scores it, so `statistics.json` reads as before.

**A Run's plot document** keeps the user's choices: the `[plot]`, `[stats]` and `[ranking]` it is written with, and what `--style-sync` compares and writes, leave out the keys a preset gave (`plotdoc.unpreset`), so a document, and the stamp of its numbers, are what they were.

**`[config] presets`** (`[file] presets` in a v3 file): left out, or `true`, a file is read with `["heimdall:default"]`; `false`, with none; a list, with those, in order, each named as an import is. The presets come before the file's imports, so an import wins over a preset and the file over both, key by key (`config.presets_of`). Only the file being run's presets are read: an imported file's `presets` is not, so there is one preset layer. A preset holds `[stats]`, `[ranking]`, `[report]` and `[plot]` alone, none of them in an identity; another table is refused, `a preset holds [stats], [ranking], [report], [plot] alone, not [<table>]`. `drop` takes out what a preset gave, as what an import gave: a file that names no import may drop now, since the preset is one; with `presets = false` and no import, `drop` is refused as before. `--show-config` ends with a line for each key a preset gave that nothing over it set, `  stats.metrics   from heimdall:default`.

**Decisions:**
- **V379** Heimdall's presets are files in the checkout, `framework/presets/`, named `heimdall:<name>`: a default is read as a config is, from one place, never from Himinbjorg or a work dir.

- **V380** Presets are the file being run's alone, before its imports: one layer, which a shared imported file cannot turn off or add to.

- **V381** The defaults' one owner is the default preset, not a flag in the registry: what a config that says nothing gets, read as a config is, and changed in one file.

**Stable pages need:** [errand-file](../stable/guide/errand-file.md): `heimdall:<name>` among the names an import takes, `presets`, `drop` of what a preset gave, `--show-config`'s preset lines; [settings-errand](../reference/settings/errand.md) is generated; [reports](../stable/guide/reports.md): a template may be a preset; [plots-statistics](../stable/guide/plots-statistics.md): the default metrics are the default preset's.
