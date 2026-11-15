# Phase 4 · Seven title slots

Verified when: a page with all seven slots set shows each where named in both backends, none cut; the old keys are refused in a config, rewritten by `migrate`, mapped on read; a page with only `top_center` is the same as R1's page with `title`.

### Step 4.1 · `[plot.titles]`; the old keys refused and mapped on read (S)
- **Acceptance:** R8. `[plot.titles]` with seven string keys, merged by set and figure key by key; a right slot on a heat map refused; `[cfgs.x] title` accepted; an older plot document's `title` draws.
- **Files:** `framework/schema/run.toml` (`:984-1008`), `framework/runner/config.py`, `framework/runner/plotdoc.py`, `framework/runner/plot.py` (the heat map's page check); `docs/reference/`; `tests/runner/test_config.py`, `tests/runner/test_plot.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_config.py tests/runner/test_plot.py tests/runner/test_docs.py -k titles`
- **Blocked by:** 3.2.

### Step 4.2 · `heimdall migrate` rewrites them (S)
- **Acceptance:** R9; a config with the three old keys at every level is rewritten into `titles` tables; `cfgs.<x>.title` untouched; the fixture work dir's configs migrated in this commit, and the fast suite passes on them.
- **Files:** `framework/runner/migrate.py`; `tests/fixtures/work/configs/**`; `tests/runner/test_migrate.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_migrate.py -k titles`, then `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner -m 'not slow'`
- **Blocked by:** 4.1.

### Step 4.3 · Paint and mpl draw the seven (M)
- **Acceptance:** R10; `text.side` (R2); the heat map's top slots; a page setting only `top_center` equal to R1's `title` page (sha256, both backends); a page with all seven, its PNG read by eye and its text found where named.
- **Files:** `src/Apps/Paint/Draw.hh` (`:566-570`, `:697-705`, the heat map `:795-799`), `Page.hh`; `framework/plot/mpl/backend.py` (`:134`, `_titles` `:362`), `backend.toml`; `docs/live/titles-fills.md`; the integration tests.
- **Check:** `make -n`, build Paint; alone `taskset -c 0-5 nice -n 10 python -m pytest -q tests/integration/test_paint.py tests/integration/test_plot_stage.py -k titles`
- **Blocked by:** 4.2.

### Step 4.4 · The live doc, the full suite, the report (XS)
- **Acceptance:** `docs/live/titles-fills.md` complete (Now holds · No longer holds `title`, `title_left`, `title_right` in a config · Decisions R1–R11 · Stable pages need); the fast suite, then the slow suite alone, against 0.1; the report names `heimdall migrate <A>/<E>` for a real study's configs.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner -m 'not slow'`, then alone `taskset -c 0-5 nice -n 10 python -m pytest -q -m slow`
- **Blocked by:** 4.3.

## Log
- **4.1 done.** Schema: `[plot.titles]` (a page table) for `[plot.title]`, `[plot.title_left]`, `[plot.title_right]`; reference regenerated. `config.renamed` (`OLD_TITLES`, in `_page_keys`): an old key in `[plot]`, a set or a figure is refused when a config is read, `title is now titles.top_center`, hint `heimdall migrate <A>/<E> rewrites it`; in a record's snapshot and a plot document (`plotdoc.load` reads through it) each is moved into its slot, a slot set there kept. `config._plot_texts` checks each slot for TLatex. `plot.TITLE_SLOTS`, `RIGHT_SLOTS`; `check_titles` at plan time for `[plot]`, each set, each figure; `layered` lays a set's titles over `[plot]`'s slot by slot; `titles_of` picks each slot by V55's rule (`top_center` the `.plot`'s Title); `page_settings` fills the document's `title`, `title_left`, `title_right` from the top three; `_heatmap` refuses a right slot that is not empty. `base.toml`'s `text.page_title` and `text.corner` comments name the slots. Tests moved to `titles`: `test_layers.py`, `test_snapshot.py` (an older document's `title` written raw, mapped on read), `test_plot.py`, `test_plot_stage.py`. New, `-k titles`: `test_config.py` (refused in `[plot]`, a set, a figure; `[cfgs.x] title` kept; mapped on read), `test_plot.py` (slot by slot; checked at three levels), `test_plot_stage.py` (a heat map's right slot). Check `-k titles` (with `test_plot_stage.py`): 16 passed. Old code: 8 failed, 3 errors (the stage fixture's `titles`), the `[cfgs]` guard passing, as it held before. `test_config`, `test_plot`, `test_layers`, `test_snapshot`, `test_docs`, `test_plot_stage`: 934 passed, the two baseline failures. The live doc (V369).
- **4.2 done.** `migrate.titles_text`: `title`, `title_left`, `title_right` → `titles.top_center`, `titles.top_left`, `titles.top_right` as dotted keys in place, at `[plot]`, a set (list, table, inline over lines), a figure (table, inline, dotted) and a report section's `plot` (`_PAGE_LEVEL`, `_INLINE_LEVEL`); a multi-line string, any other key's value over lines and `[cfgs.*]` left; a level with `titles` too refused with its line; idempotent. It runs last in `plan`'s text chain, its refusal given the file's path. `toml_text` reads `titles.<slot>` and a `[….titles]` table's slots as labels (`TITLE_SLOTS`, `_TITLE_KEY`). The module's doc says it. Tests (`test_migrate.py`): every level at once, read with nothing renamed and unchanged the second time; a set in a list and as its table; the clash; `heimdall migrate --apply` writing the slots and a slot's LaTeX, then a strict read; `test_a_toml_is_rewritten_line_by_line` and `test_the_command_diffs_then_applies` now move the title (their old config has one) and see the title refused first. Check `-k titles`: 4 passed; `test_migrate.py`: 37 passed. Old code: all six fail (`no attribute 'titles_text'`, `title is now titles.top_center`). `tests/runner -m 'not slow'`: 2524 passed, the two baseline failures, 11 skipped. No fixture config has a title key. The live doc.
