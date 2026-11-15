---
id: live-presets
summary: Heimdall's presets, framework/presets/<name>.toml, named heimdall:<name> as an import or a report template
affects: errand-file, settings-errand, settings-report, reports, plots-statistics
---

**Now holds:** an import may name one of Heimdall's presets, `heimdall:<name>`, which is `framework/presets/<name>.toml` in the checkout (`config.preset_path`). It is read as any imported file: its tables laid under the importer's, which win key by key, its keys under the importer's assignment (a preset is in no assignment's folder). A name with no preset is refused, `no preset 'heimdall:<name>'`, the hint listing the presets there. A report's `template` may name a preset too: its `[report]` is the template, its other tables ignored there. `heimdall:default` is the one preset; it is empty.

**Decisions:**
- **V379** Heimdall's presets are files in the checkout, `framework/presets/`, named `heimdall:<name>`: a default is read as a config is, from one place, never from Himinbjorg or a work dir.

**Stable pages need:** [errand-file](../stable/guide/errand-file.md): `heimdall:<name>` among the names an import takes; [reports](../stable/guide/reports.md): a template may be a preset.
