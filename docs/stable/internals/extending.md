---
id: extending
summary: how to add a standard tool, a metric or a figure class, and what each must touch
code: framework/standard/tools, framework/painter, framework/schemas/run.toml, framework/plots/plot_pages.py, framework/plots/plot_figures.py
---

# Extending

## A standard tool

For a generator `gen` that reads a card and writes HepMC:

1. **Read what is known:** a tool's page in `stable/tools/`, and v1's adapter if there was one (`git show rework/v1-final:utils/python/hekit/adapters/<tool>.py`, in High-Energy).
2. **`framework/standard/tools/gen/tool.toml`** ([tool-contract](tool-contract.md)):

   ```toml
   [tool]
   category        = "event-generator"
   executable      = "gen"
   status          = "filters"
   produces_events = true

   [card]
   style   = "append"
   ext     = "gen"
   comment = "#"
   seed    = ["seed = {seed}"]

   [command]
   argv = ["{exe}", "--card", "{card}", "--events", "{events}", "--out", "{output}"]

   [outputs]
   sidecar = "{output}.json"
   written = "requested"            # only if it truly always makes what it is asked for

   [identity]
   version = "stack:gen"
   ```
3. **`filters.toml`:** a progress rule from a real log, and an error rule.
4. **Quantities:** `quantities.toml`, how it consumes the vocabulary's names. A name the vocabulary lacks goes into `framework/schemas/quantities.toml` first, with its shape.
5. **Version:** an entry in `env/stack.toml`.
6. **Tests:** a plan-time test in `tests/core/tools/` (card, argv, a refusal) using `helpers.raw()`, `parse()`, `plan()`; a slow gate in `tests/integration/` that runs a point and checks a number.
7. **Docs:** its page in `stable/tools/`. A test fails when a folder has none.

These questions decide a folder's design: can it read a FIFO? Does it write σ into its events (Whizard does not)? Does it write exactly what it is asked? Is part of its work card-dependent but seed-independent (`[prepare]`)? Must its output path be relative (Sherpa prepends `./`)?

## A metric or a mean

matplotlib is the one drawer ([drawing](plot-backends.md)); there is no backend to add.

A new metric or mean is an entry in `stats.metrics.REGISTRY` or `stats.means.REGISTRY` (a metric's category, polarity, scale, thresholds with their reason, a note, and whether it is `shown` or a `gate`; a mean its guard and error rule): the schema, `heimdall utils explain ranking`, the views and the summary read the registries, so nothing else names it.

The engine measures a curve against its reference under a lens ([engine](engine.md#a-curve-measured)); a metric reads those measured bins, never a page. To score it by default, add it to the default preset's `[ranking] metrics` (`framework/schemas/presets/default.toml`), and to `[stats] metrics` to compute it.

The engine reads rows and writes nothing: `stats/ranking.py`, with the chi-square survival function coded there to keep scipy out.

## A figure class

A class is a way to choose members and objects. Drawing stays one path, so a new class gets ratios, bands, data, styles and placeholders for free.

1. **Schema:** a table in `framework/schemas/figure_classes.toml` (its rules, their messages' words and its `--plan` line; the file's header names the fields); `[figure.class]`'s choices are that file's tables. Any key of its own goes in `run.toml` as `[figure.<key>]`, listed in `schema.FIGURE_OWN`. Regenerate.
2. **Rules:** what can be refused when the file is read is its table's data, applied by `config_check.check_figure`; what needs the configuration is `plot_checks.check_figures`'.
3. **`Figure`:** a field per key, read in `plot_figures.figures`; `plot_figures.by_class(errand)["<class>"]` gives a drawing its figures of the class.
4. **Members:** a function returning `(members, yodas)`, each made once per change of inputs. Arithmetic on YODA objects belongs in `framework/painter/figures/`, so the runner stays standard library.
5. **Pages:** in `plot_pages.pages`, a loop over `classes["<class>"]` as the `scan` class's: make its members and their YODAs, then call `plot_pages._pages` with the figure as a `defined` one (`replace(figure, kind="defined", objects=(f"/FIGURES/{figure.name}",))`), `implicit=False`.
6. **Tests:** a `tests/plots/test_figure_classes.py` case per refusal; an integration test in `test_plot_stage.py`.
7. **Docs:** a section in [plots-figures](../guide/plots-figures.md).
