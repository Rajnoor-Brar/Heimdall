# Round 59 · Implementation notes

What the round found beside its fixes, for the close to file in [Issues](../../Issues.md) and [Notes](../../Notes.md).

## Findings (new issues, or notes at the close)

- **`rank --method` lacks a stat set's analyses and views stages.** The sidecar's method record has them; `rank`'s does not, so the figure-weight test of I-244 compares the stages they share. Found 2026-12-13 (P2, I-244).
- **`site.py:131` F541** (an f-string with no placeholder): ruff's one standing warning, older than the round.
- **`report_fill._sha` kept beside `tools_cards.sha256_file`** (I-29): it hashes on every call, where `sha256_file` caches by path, size and mtime, and the report's `copy2` keeps a file's mtime, so the cache could answer for a changed copy. Kept on purpose.
- **`stats`' defaults pinned to `run.toml` by a test, not read from it** (I-200): `stats` may import only `runner.errors` and `runner.fileio`, so it cannot call `runner.schema`.
- **`schema.TABLES` and `FIGURE_OWN` stay hand lists** (I-200), pinned to `run.toml` by `test_schema_walk`.
- **`cluster.py`'s module docstring is stale** (design 29 D8, its round).
- **`heimdall runs 1` outside a work dir** prints an error, then the block (design 29 D6, its round).
- **The marginal table of `rank` is still over 80 wide** (I-169's first part): the mark no longer widens it (it is under the table), but its ten columns' headers alone pass 100. Under 80 needs a choice: drop columns from the terminal (JSON keeps them) or two-line headers. **Asked at the hand-over.**
- **The contour duet_matrix's form** (I-255's second half) is undecided: at 10 facets a row it is unreadable, so the overview and matrix stay grids. **Asked at the hand-over.**
- **I-256 not seen on the real case:** the duet whose label was said clipped is a real work dir's; `clipped` now measures after a second layout pass, which a plain grid does not need, and the real view was not redrawn here.
- **`plots-sets.md:90` says "The palette has 5 colours"**: `distinct`, the default, has 12. A stable page: for P6's crystallise.
- **A pytest run raced an edit:** a file run's `test_draw_stamps` failed in latexmk while `documents/tex.py` was being edited under it; alone, after the edit, its 25 pass. Edits wait for a run to end.
- **`report` on a result folder without `plot.toml`** says "no result folder X" with a hint naming X, where the folder is there: it lacks the file, not the folder (P3, I-172's neighbour).
- **`tools_point.DRY` is only read now** (I-187): no dry run writes the marker; it stays so that the next real run takes back an old `.dry` Run.
- **`fit.py:118`'s `noqa`** is one ruff calls invalid: a warning on every lint.
- **`run` has no `--set`**: the key option is `-D`/`--define`; docs and messages saying "--set" (`cli_house.py:127`, `diffcmd.py:64`, `cluster.py:191`, `config_imports.py:474`) mean it (P3, I-132).
- **`test_stack_build.py:568` F841** (`stop` assigned, never used): older than the round.
- **`test_cluster_probe.py:10` F401** (`time` imported, unused): older than the round.
- **I-252 not yet seen against HEPData:** the fix is tested with a stubbed urlopen; the real fetch the issue asks for (one record, a few kB) is a download: **asked at the hand-over**.
- **I-253 untested in a drawing:** no test draws or measures a `hepdata:` map value, so `plot_pages` and `measures` taking `formats.ref_name` is proven only through `as_yoda` and `hepdata_objects`.
- **I-133, plotmerge held:** `docs/stable/tools/plotmerge.md` says "the plot stage makes the same file itself in `.cache/`", but nothing in the framework calls `App_yd2rt --merge` (only the plotmerge folder and a test do), so retiring plotmerge would leave no in-run way to get the sweep as one ROOT file (what `u-res overlay` and ROOT users read). The gate retired it on that premise: **asked at the hand-over** (retire anyway, by hand with `App_yd2rt --merge`; or keep it as a bundler, which merges nothing). The page's claim is wrong either way: for P6.
- **I-133, a merger in post held:** the fast suite after `332d9aa1` refused the Demo fixture's `[cfgs.replicas]` (`chain = [["pythia", "rivet"], { after = ["merge"] }]`, its seed replicas merged into `merged.yoda`), and a real study's work dir has 2 configurations of that form. Refusing it breaks them on their next run; `combine = ["replica"]` does the same merge in the record, but as a group beside the points, not a post product. The refusal was taken out (`post.py` as before): **asked at the hand-over** (refuse it, with the studies' configs moved to `combine`; or keep it).
- **`formats` imported `setup` for I-252's User-Agent**: rank 0 importing rank 5, and a cycle (`test_imports`); `user_agent` and `open_url` moved to `setup`, `fetch_hepdata` takes its opener.
- **The crystallise's dropped claims** (P6): the live docs said `--plan` prints a document's tree (`documents.build.plan_lines` has no caller but its test); `runner.md` said `test_imports` holds its table to `RANKS` (no test reads the page); `documents-tex` said `settings.toml`'s apt list gains latexmk (the list was retired with `base = "system"`); `view-layout` said `marker.best` is 14.8 pt (`stats/style.toml`: 12); `plots-statistics` said a view's file is `<item>[-page-<n>]` (one `<view>.pdf` of every page, an image a page). Each page now says what the code does.
- **A document's tree has no command** (P6): `build.plan_lines` is written and tested, and nothing prints it. A `--plan` for a summary or a report could; not asked.
- **The crystallise changed three hashed files' comments** (P6): `runner/formats.py` (rt2yd's identity, R6, already moved by I-253 this round), `plot/figures/forms/fit.py` and `summary.py` (the views' drawing stamp: drawn again, plot-only) and `schema/documents.toml` (the summaries typeset again). No generation point reruns.
- **The default palette has 60 colours**, not 12 as this file's line above said, nor 5 as the page did: `distinct` in `plot/palettes.toml`.
- **I-150 blocked** (P7): work dir 2 is in an unfinished merge (`MERGE_HEAD` set, branch `sidequest`, 221 unmerged paths), and its Lambda card is itself unmerged (`AA`, conflict markers in it). Nothing was written. Its `legacy/` copy of the card is history (2026-10-25) and stays. **Asked at the hand-over.**
- **I-131 driven, not pressed** (P7): the bash function, driven as a TAB press does (`COMP_LINE`, `COMP_POINT`), answers on the lab PC's bash 5.3.9 after `heimdall `, `run `, `plot Demo/`, `runs --resume-queue `, `--state=ru` and `-D a.b=1 `. The cluster's bash is 4.4.20 with `compopt`: nothing `complete.bash` uses is missing there. A key pressed in the developer's terminal, and on the cluster once its checkout holds this round, is the developer's.

