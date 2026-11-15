# 08 · Design spec

## Today, in the code

- `[file]` is read as `[config]` (`config.py:512-514`). `_imports(raw, path, assignment, chain)` (`config.py:840`) merges each imported file in order: it reads the file, refuses a circle, recurses into its own imports, applies `only`, rebases a file from another Assignment (`_rebased`), and lets the importing file's own tables win. `_imported_files` (`:922`) lists them for the record's snapshot.
- The defaults that act today: `statstable.metric_names` falls back to `default_metrics()` when `[stats].metrics` names none (`statstable.py:70-76`); `ranking.settings_of` does the same for `[ranking].metrics`; the registry's `default=True` flags are their source (`stats/metrics.py`, e.g. `:616, :662`). The report: `default_sections` and `default_recipe` (`report.py:319-337`).
- `report.HEADLINE` (`report.py:56`) is held to `stats.metrics.CATEGORIES` by a test.
- `[errand.name]` is `required = true` (`run.toml:99-101`). A configuration's folder is `c.run_folder or errand.name` (`config.py:945`).

## P1 · The resolver and `presets`

- `_import_path(name, assignment, where, folder)`: a name starting `heimdall:` resolves to `<checkout>/framework/presets/<rest>.toml` (`paths.heimdall_root()`), and is refused when the file does not exist, listing the presets there.
- `[file] presets`: `false`, or a list of names. Absent means `["heimdall:default"]`. Read in `_imports` before `import`: `names = presets + imports`. Each preset goes through the same loop, so `only`, `drop`, the snapshot and the origins (`--show-config`) hold for it with no new code.
- A preset is not in an Assignment: `_assignment_of` returns the importer's Assignment for a `heimdall:` file, and `_rebased` is skipped for it (a preset holds no paths). P1's first test shows whether this needs code.
- A preset may hold only `[stats]`, `[ranking]`, `[report]` and `[plot]`. Anything else is refused, naming the preset.
- `[report].template` uses the same resolver, so `template = "heimdall:default"` works.
- The schema gains `[file.presets]` (`bool|list`), with its note.

## P2 · The preset, and the fallbacks removed

- `framework/presets/default.toml` with the lists of [Functional](Functional.md) §1, written from today's registry: every metric with `default=True` in `[stats] metrics` and `[ranking] metrics`, in registry order; and whatever `[stats]` lists as shown (the `shown=True` metrics), if the key that holds them is in `[stats]`. The implementer reads `metric_names` and `settings_of` to write exactly what they produce today.
- `Metric.default` is removed from the registry, and `default_metrics()` with it. `metric_names` and `settings_of` then return only what the tables name. Everything that read the flag reads the preset's list, through the merged tables.
- **The report's sections in the preset** (G12): `framework/presets/default.toml` lists them ([Functional](Functional.md) §1). `report.py` gains the two features: in `recipe_sections` (where a recipe's `[[report.section]]` are read), a section with `set = "*"` is expanded over the sources' drawn sets (`_drawn_sets`, `report.py:302`), `{set}` filled in its title; a section with `stats` and no `set` takes the first measured set (today's `measured[0]`, `:322`). `default_sections` and `_sections` (`:320-326`) are removed once the preset gives the same recipe; `HEADLINE` stays as the source of truth for the preset's list, held by a test that the preset's Leaderboard `stats` equal it. With `presets = false` and no sections: the refusal of [Functional](Functional.md) §1.
- **A test** holds the preset to the registry: every name in its lists is a registry metric. `HEADLINE`'s test stays as it is.
- **A test** holds the change to nothing: every fixture config's `--show-config`, plan, drawing and report are byte for byte what they were (the existing golden and integration tests, with no fixture edited).

## P3 · Plot documents name their presets

- `plotdoc` writes `presets` into the document's `[source]` (the list as resolved, or `false`).
- `plotdoc.load` lays the named presets' `[stats]`, `[ranking]`, `[report]` and `[plot]` under the document's own, through the same merge `config` uses (`_imports`'s merge, factored if it is not already a function). A document with no `presets` key is read as `["heimdall:default"]`.
- The record's snapshot already copies every imported file (`_imported_files`); the preset is among them, so `heimdall reproduce` reads the copy.

## P4 · `[errand].name` optional

- Schema: `[errand.name]` loses `required = true`.
- When the errand is built: if `name` is absent, each configuration must have `name`, else it is refused naming it ([Functional](Functional.md) §2). `errand.name` becomes the shared name when every configuration's is the same, else `None`.
- Every reader of `errand.name` is listed by the implementer (`grep -n "errand.name\|\.name\b" framework/runner/`), and each is either per configuration (`c.run_folder or errand.name` already) or errand-level. An errand-level reader with `errand.name is None` raises the refusal of §2. The errand-level readers known from the audit: `--across` (`plotdoc.write_across`), compare figures (`<E>/compare/<name>/`), `heimdall ls`, `status` with no argument, `rank <A>/<E>`, `report <A>/<E>`.
- `heimdall check` reports every configuration with neither key.

## What this does not touch

Identities (a preset changes options, not what a point is, so nothing reruns); the planner's quantities; Himinbjorg.

## Overlaps

03's `[plot] make_report`: the preset may hold it, if the developer wants reports by default (not in this plan). I-26 (`heimdall --help` lists no command that only refuses).
