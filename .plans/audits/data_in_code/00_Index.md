# Audit · data in code (2026-12-03)

Stage 1 ([work](../../../docs/rules/work.md) § Auditing). Read from the code at `81fc7fa`. Method: an AST sweep of every non-test `*.py` (`git ls-files`) for module- and class-level literal collections of 8+ leaves or 8+ lines (104 hits), the same inside functions (13), every non-docstring string of 6+ lines, every `#rrggbb`; then each hit's neighbourhood read, and its readers grepped. Tests were swept for big tables only (they hold test data, and are left out). No code changed, nothing run but the sweeps.

**The question:** what sits in a `.py` file as data (cosmetic, repetitive, or a second copy of something a data file owns) that a TOML, JSON, CSS, JS or TeX file should own; and what must stay in code because code branches on it.

## What is already right

The repo has the pattern, and most of the data is already out: `framework/schema/*.toml` (keys, types, defaults, choices), `framework/plot/{palettes,colormaps,style/base,style/markers}.toml`, each tool's `tool.toml`, `filters.toml` and `quantities.toml`, `recipes/*.toml`, `env/stack.toml`. `palettes.toml [terminal]` splits correctly: style *names* are data, SGR *codes* stay in code (`house_render.py:11`). The findings below are what is left over, and the pattern to copy is `runner/palettes.py` reading `palettes.toml`.

## Findings

Sev: P1 changes numbers silently or blocks work; P2 a real drift risk or limit; P3 cleanliness. Verdict: confirmed (read, `file:line` cited) or plausible. Cost: S under a day, M a few files and their tests.

| # | Finding | Sev | Verdict | Cost | Overlaps |
|---|---|---|---|---|---|
| [A1](01_embedded_assets.md#a1) | The LaTeX preamble, fonts and symbol tables are strings in `typeset.py` | P2 | confirmed | M | — |
| [A2](01_embedded_assets.md#a2) | The report web page's CSS and JS are strings; its CSS copies four colours of `palettes.toml` | P2 | confirmed | S | — |
| [A3](01_embedded_assets.md#a3) | The run viewer's CSS (a light and a dark palette), JS and HTML are strings | P3 | confirmed | S | — |
| [A4](01_embedded_assets.md#a4) | Shell and starter-file templates written inline | P3 | confirmed | S | — |
| [B1](02_label_tables.md#b1) | The statistics' words (titles, questions, formulas, notes, polarity forms, thresholds) are code, in five files | P2 | confirmed | M | design plan 20 |
| [B2](02_label_tables.md#b2) | A metric has two label tables | P3 | confirmed | S | — |
| [B3](02_label_tables.md#b3) | Listing columns: eight `(key, title)` tables of one shape | P3 | confirmed | S | — |
| [C1](03_duplicated_vocab.md#c1) | The line-style words exist four times, in two orders; one order is behaviour | P2 | confirmed | S | — |
| [C2](03_duplicated_vocab.md#c2) | The look keys' accepted values and ranges are code; `base.toml` has none, so the editor schema has no enums for them | P2 | confirmed | M | — |
| [C3](03_duplicated_vocab.md#c3) | `ranking.KEYS`, `plotdoc.SOURCE_KEYS` and kin: key lists that mirror a schema table | P3 | plausible | S | I-200 |
| [D1](04_schema_and_defaults.md#d1) | `tool.toml`'s own schema (`FOLDER_SECTIONS`, `_CLASS_ENTRIES`, `FIGURE_OWN`, `TABLES`, `HOMES`) is in code | P2 | confirmed | M | I-200 |
| [D2](04_schema_and_defaults.md#d2) | Runner defaults in code, mirrored by comments in the templates | P2 | confirmed | S | I-200 |
| [D3](04_schema_and_defaults.md#d3) | `build_stack.py` holds site-tunable lists and the package names Homebrew may clash with | P2 | confirmed | S | — |
| [D4](04_schema_and_defaults.md#d4) | `complete.KINDS` and `FREE` are a second description of the parser | P3 | plausible | M | — |
| [E1](05_stays_in_code.md) | What stays in code, and why | — | — | — | — |

## Order to take them

1. **C1, A2** first: each is a live drift risk with a one-place fix and no behaviour change (C1 needs the order decided).
2. **C2, D1, D2**: they make `framework/schema/` and `base.toml` the whole owner of accepted values and defaults, and give the editor schema its enums.
3. **B1** with design plan 20, since it rewrites the metrics' registry anyway.
4. **A1, A3, A4, B2, B3, D3, D4, C3** as one-concern commits when there is room.

Nothing here touches an identity or a seed (`identity.identity_parts`, `seed_basis`): `serials.TOOL_PARTS` (`serials.py:226`) was not read to the end, so it is in [E1](05_stays_in_code.md) as *ask first*, not moved.
