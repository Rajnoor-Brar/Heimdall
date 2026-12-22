# Round 67 · P3 · The stable docs

L8 a, by `docs/rules/work.md` § Crystallising. Your order for it is L8 a.

**Each part:** every page of its folder that a live page names, or that drifted, read against the code it describes; each claim kept only if the code bears it out; the live pages' claims rewritten into the page that owns them, not appended; what was dropped, and why, in the log. Its commit is its own (Q5 a). `heimdall docs --drift` is empty already, as every drifted page has a live page over it: the list of 82 is in round 66's `P12_migration.md`, in git at that round's close commit's parent.

**Each part's check:** `$T tests/test_docs.py`; no page of the folder still under a live page of its row in `docs/MAP.md` for a claim already merged.

| Part | Pages | What the live pages say it needs |
|---|---|---|
| P3a start, examples | 9 | `first-run`, `example-sweep`, `example-scale`, `example-slurm`, `example-image`: `[local] workers`, the table and keys of `overhaul-running`, submitting and following (`overhaul-slurm`). Every command on the page run once in scratch |
| P3b guide: runs | `watching`, `slurm`, `scale`, `guide-failures`, `outputs`, `housekeeping`, `sites`, `everyday` | `overhaul-running`, `-slurm`, `-records`, `-readers`, `-old-runs`, `-spares`, `-cli`; a page for the app, from `overhaul-app` |
| P3c guide: errands, plots, statistics | the guide's other 16 | `errand-file` and `sweeps` (`parallelism` gone, `sweep_runs` a chain); `validation`'s C11; `plots-sets` § Which are drawn (`draw-default-totality`); paths by `overhaul-moved` |
| P3d internals | 25 | `runner` rewritten whole (`overhaul`); `events`, `run-tree`, `run-queue`, `live-runs`, `run-control`, `views` rewritten whole; `run-flow`, `stages`, `failures`, `data-model`, `provenance` (its costs too, V707), `identity`, `model`, `runs-listing`. `run-queue` says there is no queue yet: design 33 |
| P3e tools | 14 | paths by `overhaul-moved`; `tools-sherpa`'s `parallelism` |
| P3f setup | 10 | `base` (`[base] pypi`, why wheels; `recipes-layout`), `cluster` (the submission's rules, the probe's rows, kernels before 5.3), `images`, `updates`, `build-fixes-generators` and `cxx-kits` (the patches' place) |

**P3g · The decisions, and the end (S).**
- V623 to V725 moved to their area files in `design/decisions/`. One superseded is dropped, naming what replaced it: V668 by V720; V697 and V703 by V709 and V710.
- P0's own decisions with them.
- The live docs deleted but `live/README.md`; `CRYSTAL.toml`'s commit set; the generated pages and `MAP.md` made again.
- **Check:** `heimdall docs --drift` empty; `$T tests/test_docs.py`; a search of `docs/stable` for the old tree's names (`framework/runner`, `launches/`, `cluster/`, `run.jsonl`, `parallelism`: 88 lines on 2026-12-22) finds only history in `design/decisions/`.

**Order:** P3a first, as the smallest, so its time says what the rest takes; then P3d, which the guide links to; then the others. **Blocked by:** P0c.

**Log:**
- 2026-12-22, all in one day, `test_docs.py` after each: P3a `7ab8b60e`; P3d `a5541025`, paths `b8235d35`; P3b, P3c `c2226368`; P3f and P3e `c2bbe2ea`; P3g `addb9606` (the decisions), `6f18adb3` (the live pages gone).
- New pages: `guide/app`, `internals/slurm-staff`, `design/decisions/{staff,launch,app}`. The app's own decisions are V734 to V747.
- Checked against the code by search and by the tests that hold every command, key and link; not every sentence was run. What was found wrong on the way: I-321, I-322, I-323.
- `docs/rules/work.md` § Crystallising allows a commit a folder.
