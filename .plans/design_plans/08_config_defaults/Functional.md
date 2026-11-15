# 08 · Functional spec

## 1 · Presets · closed 08 1.1–3.1

```toml
[file]
schema = 3
# presets left out: as presets = ["heimdall:default"], laid under this file
presets = false                       # none: no options means no options
presets = ["heimdall:default", "./mine"]   # these, in order, under this file's own imports
```

**What `heimdall:default` holds** (`framework/presets/default.toml`):

```toml
# Heimdall's default choices: what a config that says nothing gets. A config's own keys win, key by key.
[stats]
metrics = ["chi2_sigma", "poisson_dev", …]        # the metrics computed (today's registry defaults)

[ranking]
metrics = ["chi2_sigma", "poisson_dev", …]        # the metrics scored

[[report.section]]                                # what each tool was given
title    = "Tools"
tools    = ["*"]                                  # [report] tools = [] leaves it out, as today
optional = true

[[report.section]]                                # the statistics' headline, on the first set measured
title    = "Leaderboard"
stats    = ["leaderboard", "marginals", "category:compatibility", "category:normalisation", "category:accuracy",
            "category:similarity", "category:trend", "category:defects", "category:integrity", "category:quality",
            "baseline", "head-to-head"]
optional = true

[[report.section]]                                # once a set drawn
title    = "Pages: {set}"
set      = "*"
pages    = ["*"]
optional = true
```

- **Two recipe features** make that list the default, for any recipe, not only the preset's:
  - `set = "*"`: the section is repeated once for each set drawn, in order, with `{set}` in its title filled in;
  - a section with `stats` and no `set` takes the first set measured (`[stats] sets`, else the first drawn).
- **A config's own `[[report.section]]`** replaces the preset's list whole (a list is one value), as a recipe's sections do today. `[file] drop = ["report.section"]` takes the preset's out.

| Config | What it gets |
|---|---|
| says nothing about presets | everything as today, byte for byte |
| `presets = false`, no `[stats]` | the pages drawn; nothing measured; no summary; older `statistics/` untouched |
| `presets = false`, `heimdall report` on its Run | refused: `no report sections: [file] presets = false and no [[report.section]]`; hint `write [[report.section]], or leave presets out` |
| `[stats] metrics = ["chi2_sigma"]` | that list, in place of the preset's (the key wins whole: a list is one value) |
| `[file] drop = ["stats.metrics"]` | the preset's list taken out |
| `presets = ["./mine"]` | `configs/<A>/mine.toml` (resolved as an import is) in place of the default |

`heimdall run <A>/<E> --show-config` names each key's source, with `heimdall:default` for those the preset gave. A report recipe may name `template = "heimdall:default"` as well.

**A Run's plot document** records the presets its config was read with (`[source] presets = ["heimdall:default"]`). A redraw reads them as they are in the checkout now, as today's code defaults are. A document written before this change, with no such key, is read as having the default.

## 2 · An errand's name from its configurations · closed 08 4.1

```toml
[errand]
assignment = "Demo"
# name left out

[cfgs.scan_a]
name = "scan_a"            # this configuration's Run goes in results/<A>/scan_a/
[cfgs.scan_b]
name = "scan_b"
```

| Case | What happens |
|---|---|
| a configuration names its errand, `[errand].name` is absent | it plans and runs into `results/<A>/<its name>/` |
| neither | refused: `cfgs.scan_c has no errand folder: set [errand] name, or cfgs.scan_c.name`, naming the configuration |
| `heimdall check <A>/<E>` | names every configuration that has neither |
| an errand-level output (`plot --across`, a compare figure, `heimdall ls`, `rank <A>/<E>`, `report <A>/<E>`) | uses `[errand].name`; with none, the one name every configuration shares; else refused: `the configurations go to 2 errand folders (scan_a, scan_b): name the errand with [errand] name for <command>` |
| an importing file | the same rule as for its own `[errand]` |
