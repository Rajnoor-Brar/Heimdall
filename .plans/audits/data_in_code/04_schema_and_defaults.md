# Schemas and defaults written as code

<a id="d1"></a>
## D1 · `tool.toml`'s own schema is code · P2 · confirmed

`framework/runner/tools_folders.py:18` `FOLDER_SECTIONS`: every section of a tool folder's `tool.toml` and its allowed keys (75 leaves: `tool`, `card`, `command`, `outputs`, `identity`, `prepare`, `checks`, `diagnose` …); `:38` `CARD_STYLES`. Beside it in `framework/runner/schema.py`: `:94` `_CLASS_ENTRIES` (the fields of `figure_classes.toml`'s entries), `:37` `TABLES` and `:42` `FIGURE_OWN` (hand copies of `run.toml`, `I-200`), `:131` `HOMES` (how each table is named in an error), `:138` `PLOT_TABLES`.
`run.toml` and `report.toml` describe their keys in TOML (type, default, doc, choices); the file that describes a *tool folder* does not, so `heimdall utils tools` and the docs cannot draw a folder's own keys from one place, and the writing rules' own claim ("A setting's type … in `framework/schema/`") is true for runner keys alone.
**Move to:** `framework/schema/tool_folder.toml` and `figure_class_fields.toml` in `run.toml`'s style; `HOMES` becomes a `home = "[cfgs.<name>]"` field of each `run.toml` table; `TABLES` and `PLOT_TABLES` are derived from it.
**Stays:** the *meaning* of each key (what `card.style = "render"` does) is in `tools_cards.py`, and `CARD_STYLES` is the keyword set that code branches on (E1).
**Closes when:** `FOLDER_SECTIONS`, `_CLASS_ENTRIES`, `FIGURE_OWN`, `TABLES`, `HOMES` and `PLOT_TABLES` are gone from `.py`; `heimdall docs --drift` and `test_docs` pass; an unknown `tool.toml` key is refused with the same message and `did_you_mean`.

<a id="d2"></a>
## D2 · Runner defaults in code, mirrored by the templates · P2 · confirmed

`framework/runner/paths.py:72` `LOG_DEFAULTS` (`head 100, tail 200, digests 9, full 3, worker_every 60, runs 5, compact True`), `:74` `WATCH_DEFAULTS` (`columns 5`), `:76` `DISK_DEFAULTS` (`free_gb 1`), `:79` `KEEP_WORDS` (four help sentences); `cluster_probe.py:41` `DEFAULTS` (`time 00:05:00, cpus 2`). The same numbers are written a second time as comments: `framework/templates/work/heimdall.toml:27` (`# log = { head = 100, tail = 200, … }`) and `recipes/machine.template.toml:39` (`# free_gb = 1`). They are keys of `machine.toml`/`heimdall.toml`, which `run.toml` does not describe (`grep worker_every framework/schema` finds nothing). A default changed in `paths.py` leaves the template promising the old one. `I-200` ("defaults in code and `run.toml`") names a tool's `shards`, a figure's class, the ranking's `cost`, `aggregate`, `trim_min`: the same disease; this adds the machine and work-dir tables.
**Move to:** `framework/schema/machine.toml` (`[run.log] head = {type="int", default=100, doc=…}`), read by `paths.log_settings` and by the template generator.
**Closes when:** `*_DEFAULTS` are gone; the template's commented defaults are *generated* (`heimdall docs`) or removed; a test fails if code and schema disagree.

<a id="d3"></a>
## D3 · `build_stack.py`: site-tunable lists and Homebrew's names · P2 · confirmed

`recipes/build_stack.py:1471` `KEEP_ENV` (26 environment names kept for a build), `:1475` `KEEP_PREFIXES`, `:1477` `FOREIGN` (nine `*-config` programs that mark another HEP stack), `:1480` `SYSTEM_BINS`, the 12-name `dropped` tuple inside `clean_environment` (`:1487`), the 12-name Homebrew `clash` set inside `preflight` (`:1518`), `:119` `CONDA_FLAGS` (13), `:619-621` `PIXI_TARGETS`, `CONDA_PLATFORMS`, `:93` `FIELDS`, `:110` `KIT_FIELDS`.
`KEEP_ENV` and `dropped` are what a site tunes (a Slurm site's variables, a module system's) and they are lists inside code that `base.toml`/`settings.toml` already sit beside. The `clash` set holds Homebrew *formula* names (`pythia`, `hepmc3`), not recipe names (`base.toml` has `[packages.pythia8]`), so it is not derivable from `base.toml`: it belongs to the Mac layer (`recipes/platforms/mac/`, which already has `system.toml`, `conda.toml`).
**Move to:** `recipes/environment.toml` (`keep`, `keep_prefixes`, `drop`, `foreign_markers`, `system_bins`, `conda_flags`), `recipes/platforms/mac/homebrew.toml` (`clash`), and the platform pairs to `recipes/platforms.toml`.
**Stays:** `KIT_FIELDS`/`FIELDS` (the keys the builder's code reads; E1).
**Closes when:** the lists are read from TOML, `die`/`say` behaviour for a fixed environment is unchanged (a test over `clean_environment` with a fake `os.environ`), and no list of 8+ names remains in `build_stack.py`.

<a id="d4"></a>
## D4 · `complete.KINDS` and `FREE` are a second description of the parser · P3 · plausible

`framework/runner/complete.py:33` `KINDS` (138 leaves: `(command, dest)` → what that argument takes) and `:58` `FREE` (120: `(command, dest)` pairs nothing completes). Both name argparse `dest`s from `cli_parse.py`, so renaming a `dest` leaves a stale pair that the shell simply stops completing. A test may catch it (`tests/runner/test_complete.py` exists; not read).
**Better than a data file:** put the kind on the parser (`add_argument(..., kind="errand")` through a small `Action` subclass or `set_defaults`) so the parser is the one owner of "what this argument is".
**Closes when:** `KINDS` and `FREE` are gone and `complete` reads the parser's own annotation; completion output for the test suite's cases is unchanged.
