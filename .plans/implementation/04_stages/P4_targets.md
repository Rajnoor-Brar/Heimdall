# P4: plot's one target form

Verified when `heimdall plot --help` shows one positional form (`AE|AER…`), and `--with FILE`, `--keep style` and the target `<A>/<E>/across` replace `--plot`, `--style-sync`, `--replot` and `--across`.

## P4.1 `plot AE|AER… [--with FILE.toml]` · M
- **Acceptance:**
  - the positional is `targets`, `metavar="AE|AER"` (G3: AE and AER are the metavars; Q2.3's "RUN" is the noun), `nargs="+"`, each one of:
    - an AER `<A>/<E>/<R>`: that Run's document, `results/<A>/<E>/<R>/plot.toml`;
    - an AE `<A>/<E>`: each of its Runs' documents, in serial order;
    - `<A>/<E>/across`: the errand's own document, `results/<A>/<E>/plot.toml` (today's `--across`);
    - a folder holding a `plot.toml`, given by `./` or an absolute path;
  - a CONFIG is no longer a target. `heimdall plot Demo/jets` is the AE `Demo/jets`: if it has no Runs, `"Demo/jets has no Runs under results/: heimdall run Demo/jets makes one"`;
  - the `configuration` positional of `plot` is gone. A Run is named by its AER;
  - `--with FILE` (replacing `--plot FILE`) lays FILE's `[plot]` and `[stats]` over each document for this drawing only. An `[errand]` table in FILE is refused (G1);
  - `plot_targets`, `documents_of`, `across_of` and `plot_configured` (`cli.py:2229-2270`, `2527-2620`) become one resolver, `plot_documents(targets) -> list[Path]`, used by `plot`, `stats` and `report`;
  - `stats` (P2.2) and `report` take the same forms, with the same metavar;
  - `_is_plot_file`'s refusal (`cli.py:2198`) becomes the resolver's error for a path that is not a Run: `"<path> is not a Run: plot takes <A>/<E>/<R>, <A>/<E> or <A>/<E>/across"`, hint `heimdall overlay <files>` when the path ends in `.yoda` or `.root`.
- **Files:** `framework/runner/cli.py` (the `plot` parser at `:115-150`; `cmd_plot`, `plot_targets`, `plot_configured`, `documents_of`, `across_of`, `plot_here`, `plot_job`, `plot_worker`), `framework/runner/complete.py`, `framework/runner/report.py` (its source resolver, if it has its own: `grep -n "def sources\|def _sources" framework/runner/report.py`), `docs/reference/commands.md` (regenerated), `tests/runner/test_plot.py`, `tests/runner/test_across.py`, `tests/runner/test_report.py`, `tests/integration/test_heimdall_plot.py`, and every test calling `plot` with a CONFIG (`grep -rn '"plot", "Demo/\|"plot", "Decay/\|"plot", "Generators/' tests/`).
- **Check:** `framework/bin/run plot --help | grep -c "^usage"` prints `1`, and the usage line has `AE|AER [AE|AER ...]` and no `configuration`; `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_plot.py tests/runner/test_across.py tests/runner/test_report.py tests/runner/test_complete.py tests/runner/test_docs.py`, then the slow `tests/integration/test_heimdall_plot.py` alone.
- **Seam:** `plot_documents` against a scratch results tree, with two Runs of one errand and its own document:
  - each of the four forms gives the right documents;
  - a CONFIG with no Runs gives the error above;
  - a `.yoda` path gives the overlay hint.
- **Blocked by:** P3.3.
- **Log:**
  - Done with P4.2 in one step: both rewrite `cmd_plot` and its parser. `plot` takes `targets` (`AE|AER`, `nargs="+"`), resolved by P2.2's `plot_documents`; `documents_of`, `across_of`, `style_sync`, `style_sync_across` and `_draw_locked` deleted; `opened` no longer runs for `plot`.
  - **Deviation from G1:** `--with FILE` takes an errand file too (an `[errand]` table is not refused): the work dirs restyle from the errand file that made the Runs (`--style-sync <A>/<E>`), and FILE's configurations are read only to find each document's own (V412). A plot file (no `[errand]`, no `[cfgs]`) gives its `[plot]`, as `--plot` did.
  - `plot --set` dropped: it served the CONFIG and `--style-sync` loads.
  - `[heimdall.plot]` flags are read from the first target's errand file (`config_flags`).
  - `stages.shown_target` names an errand's own document `<A>/<E>/across` (it said `<A>/<E>`, which is now each of its Runs).
  - Completion: `plot` targets complete as Runs of records/ and results/, a path as a folder.

## P4.2 `--keep style` · S
- **Acceptance:**
  - `plot AE|AER --with FILE --keep style` writes FILE's `[plot]` and `[stats]` into each target's document (what `style_sync` does today, `cli.py:2412-2476`, what each Run knows left as it is), then draws;
  - with `--plan`, it writes nothing and prints each document's diff;
  - `style_sync`, `style_sync_across` and `--style-sync` are deleted, and `style_sync`'s logic is a function `plotdoc.keep_style(doc_path, file) -> diff`;
  - `--keep style` without `--with` is refused: `"--keep style keeps a --with file's style"`;
  - `--keep`'s help lists `cache` and `style`.
- **Files:** `framework/runner/cli.py`, `framework/runner/plotdoc.py`, `tests/runner/test_plot.py` (its `style_sync` tests rewritten: `grep -n "style_sync\|style-sync" tests/runner/*.py`), `docs/reference/commands.md` (regenerated).
- **Check:** `grep -rn "style_sync\|style-sync\|replot" framework/runner/*.py` prints nothing; `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_plot.py tests/runner/test_docs.py`.
- **Seam:** the old `style_sync` tests' inputs and expected documents, driven through `plot --with F --keep style --plan` (the diff) and without `--plan` (the written document).
- **Blocked by:** P4.1.
- **Log:**
  - Done in P4.1's step. `plotdoc.restyled(target, file) -> Restyled` (plot, stats, ranking, [from], `changed`, `left`) and `plotdoc.keep_style(target, restyled)`; `cli.keep_styles(args)` prints and writes. `--keep style` draws after keeping unless a document was left. Without `--keep`, `--with` styles the drawing alone (`_narrowed`).
