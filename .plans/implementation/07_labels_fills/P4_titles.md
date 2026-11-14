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
