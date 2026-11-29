# P3: one stage key, one stage flag

Verified when `[errand] stages` (with a configuration's own `stages`) and `--stages` are the only ways to choose stages, and every old switch is an unknown key or an unknown option.

## P3.1 The keys · M
- **Acceptance:**
  - new schema entries in `framework/schema/run.toml`:
    - `[errand.stages]`: type list of str, `choices` = `stages.STAGES`, default `stages.DEFAULT` written out, `inherit = true`;
    - `[configuration.stages]`, the same.
    
    Their doc says what each stage writes, from the plan's design, and that `heimdall plot`, `stats` and `report` do not read the key (G1);
  - deleted: `[errand.plot]`, `[errand.stats]`, `[configuration.plot]`, `[configuration.stats]` (`run.toml:198-219`, `:355-369`), `[plot.statistics]` (`:998-1010`) and `[plot.make_report]` (`:1018-…`);
  - `Configuration.draw` and `Configuration.measure` (read at `cli.py:2054-2055`) become `Configuration.stages`, a frozenset. A list of sets once given to `plot` or `stats` is the document's `[plot].draw` or `[stats].sets`, which already exist;
  - `cli.report_after` (`:673`) and its call in `draw_document` are deleted. The report is the `report` stage (P5.1);
  - `plotdoc.write` stops copying `make_report` and `statistics` into a Run's document;
  - the v3 translation (`v3.py`) maps `[cfgs.<n>] stages` as it maps every configuration key.
- **Files:** `framework/schema/run.toml`, `framework/schema/v3.toml` (if it lists these keys under `reads` or `words`), `framework/runner/config.py` (the `draw`/`measure` fields and their reading: `grep -n "\.draw\b\|\.measure\b\|make_report\|\"statistics\"" framework/runner/*.py`), `framework/runner/cli.py`, `framework/runner/plotdoc.py`, `framework/runner/stages.py`, the fixture configs that set any deleted key (`grep -rn "^plot *=\|^stats *=\|statistics *=\|make_report" tests/fixtures/work/configs`) with the tests that read them, and the generated schemas and reference (regenerated).
- **Check:** `grep -rn '"make_report"\|"statistics"\|\.draw is False\|configuration\.measure' framework/runner/*.py` prints nothing; `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_config.py tests/runner/test_v3.py tests/runner/test_stages.py tests/runner/test_docs.py tests/runner/test_identity_golden.py`.
- **Seam:** `config.load` of a scratch file with `[cfgs.a] stages = ["points", "plot"]` gives `stages == {"points", "plot"}`. Each deleted key is refused as unknown: `[errand] plot = false`, `[plot] statistics = false`, `[plot] make_report = true`.
- **Blocked by:** P2.2.
- **Log:**
  - Done 2026-11-28. `[errand.stages]`/`[configuration.stages]` (item_choices the seven, default all but report, inherit); the six old entries deleted. `Configuration.stages` (frozenset) and `.draw` (list or None).
  - **Deviation:** a new `[errand] draw` / configuration `draw` list keeps the per-configuration set pick: work dir 1 sets a configuration's own `plot = [sets]` in more than twenty configurations, and "the document's `[plot].draw`" is one per file. Per-configuration stats lists are dropped: no work dir sets one (V410).
  - `report_after` no longer reads make_report: the report is built whenever `report` is a stage; its lines say `report: skipped, …`. `run_one`'s make_report bridge and `plot_stages`' report are gone (P3.2 gives `--stages`).
  - `run_stats` passes no `picked`: the document's `[stats].sets`/`[plot].draw` say it.
  - Check: the grep prints only folder names (`statistics/`); test_config, test_v3, test_stages, test_docs, test_identity_golden, test_sweeps, test_plot, test_report, test_flags, test_snapshot: 1038 passed, 1 skipped. Seam in test_sweeps (`test_stages_choose_the_stages_and_draw_the_sets`).

## P3.2 The flags · S
- **Acceptance:**
  - `--stages LIST` on `run`, `plot`, `stats` and `report`, its help listing the seven names once (a module constant in `stages`);
  - the default:
    - on `run`, the configuration's `stages`;
    - on `plot`, `stats` and `report`, the command's own one stage (G1);
    
    `--stages` replaces the default and does not add to it;
  - `plot --stages plot,stats,report` draws, measures, then builds the report, in that order, each a section of the same drawing's progress (`say.stage_of`);
  - deleted: `run --only`, `--no-plot`, `--no-stats`; `plot --stats-only`, `--no-stats`, `--replot`; `stages_of`'s `--only` branch;
  - `PREFERENCES` (`cli.py:3852`) loses `replot`. `NOT_PREFERENCES` loses `only`, `no_plot`, `no_stats` and `stats_only`, and its hints that name `[errand] plot = false` or `[errand] stats = false` name `[errand] stages` instead;
  - **an old job's command line (N7):** `relaunch_entry` (`cli.py:2812`), behind `runs --resume` and `--again`, parses the entry's recorded argv with today's parser first. If that fails, it refuses with no translation: `"job <N> was started by an older Heimdall: its command line no longer parses (<argparse's message>)"`, hint `"run it anew: heimdall <command> <target>"`, with the entry's command and target;
  - `cmd_plot`'s six refusals between those flags (`:2198-2219`) are deleted with them;
  - `--restat` remains on `run`, `plot` and `stats`, and is refused on a job whose stages hold no `stats`: `"--restat measures again, and this job's stages have no stats"`.
- **Files:** `framework/runner/cli.py` (with `relaunch_entry`), `framework/runner/complete.py`, `framework/runner/cluster.py` (it writes `--stages` for its jobs: `grep -n "stages" framework/runner/cluster.py`), `docs/reference/commands.md` (regenerated), `tests/runner/test_flags.py`, `tests/runner/test_plot.py`, `tests/runner/test_cluster.py`, `tests/runner/test_complete.py`, and every test using a deleted flag (`grep -rln -- "--only\|--no-plot\|--no-stats\|--stats-only\|--replot" tests/`).
- **Check:** `grep -rn -- "--only\|--no-plot\|--no-stats\|--stats-only\|--replot" framework/runner/*.py tests/` prints nothing; `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_flags.py tests/runner/test_plot.py tests/runner/test_cluster.py tests/runner/test_complete.py tests/runner/test_docs.py`, then the slow `tests/integration/test_gates_run_sweep.py` and `test_cluster_emulated.py` alone.
- **Seam:** a parser test per command for its default stages and for `--stages`; a `RunEntry.parse` entry whose argv holds `--no-plot`, refused by `relaunch_entry` with the text above; plus `plot --stages plot,stats` on the fixture Run in a slow test, asserting the order of the `step` events.
- **Blocked by:** P3.1.
- **Log:**
  - `--stages` on run, plot and stats (`stages.NAMED` in run's help; `DOCUMENT_STAGES_HELP` on plot and stats). `cli.document_stages(args)`: `--stages` or the command's one; a non-document stage refused; --restat without stats refused (on run too, which gains `--restat` as `Context.force`).
  - **Deviation:** `report --stages` is left to P5.1, where `cmd_report` takes the target forms; report's own parser is a recipe's today.
  - `--only` → `_one_tool_stage`: `--stages pre|post` alone refuses (or, in a sweep, skips) a configuration without those tools. `Context.again`, `no_plot`, `no_stats` deleted.
  - **Found:** with the plot stage out of a run's stages, nothing wrote the document (P3.1's schema note says it is written). `stages._undrawn` writes it when `points` and `post` ran and no document stage did, not for a points-only job (a cluster array task would race on it).
  - Cluster finish job: `cluster.finish_stages(configuration)`, the configuration's stages after points (it measured nothing before, since the plot stage did).
  - `relaunch_entry` → `cli.unparsed(command, named)`.
  - `stats --head-to-head` added: the old `plot --stats-only --head-to-head` had no other home.
  - `--replot` deleted now; `--style-sync` writes and never draws until P4.2's `--keep style`.

## P3.3 `legend_metric` from the registry · XS
- **Acceptance:**
  - `[plot.legend_metric]`'s `choices` are filled when the schema loads (`schema.py`) from `stats.metrics`' registry ids plus `stats.table`'s base columns. The TOML entry holds `choices = "registry"`, and its notes name no metric;
  - `heimdall explain plot.legend_metric` lists them from the registry;
  - the metric names appear in `schema/run.toml` nowhere (6.4's check).
- **Files:** `framework/schema/run.toml`, `framework/runner/schema.py`, `framework/stats/table.py` (a `BASE_COLUMNS` tuple, if the base columns are not already one), `tests/runner/test_config.py`, `docs/reference/settings/plot.md` (regenerated).
- **Check:** `python3 -c "import tomllib,re; t=open('framework/schema/run.toml').read(); print(len(re.findall(r'chi2_ndf|log_yield_ratio|abs_area', t)))"` prints `0`; `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_config.py tests/runner/test_docs.py`.
- **Seam:** `config.load` with `legend_metric = "chi2_sigma"` accepted, and with `legend_metric = "chi2_sigmaa"` refused with `did_you_mean` `chi2_sigma`.
- **Blocked by:** P3.2.
- **Log:**
  - Done. `"registry"` is a word among `choices` (`["none", "registry"]` for the legend, `["registry"]` for `[figure].metric`, which had the same eight names), expanded by `schema.spec` from `stats.table.LEGEND_COLUMNS` and `stats.metrics.REGISTRY`.
  - **Found:** the legend and metric figures read `statistics_of(page)` with the default metrics alone, and `METRIC_LABELS[...]`: a registry metric would have been a KeyError. `plot._rows_with` asks for the metric, `plot.metric_label` names it.
  - Check: the metric-name count in run.toml is 0; test_config, test_docs, test_plot, test_imports: 867 passed. Seam `test_legend_metric_takes_the_registrys_metrics`.
