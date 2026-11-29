# P6: the work-dir rewrite, `stages`

As [the index's rewrite](../00_Index.md#the-work-dir-rewrite-g5-g6-how-every-round-does-it) describes, with the script `forge/rewrites/04/rewrite.py`.

## P6.1 The rewrite · S (⏸ only if the dry run finds a change)
- **What it rewrites,** in each work dir's `configs/**/*.toml`, each Run's snapshot config (`records/*/*/*/config/**/*.toml`, its digests recomputed in `snapshot.toml`) and each plot document `results/**/plot.toml`:
  - **`[errand]` and each `[cfgs.<n>]`:** `plot`, `stats` (and `[plot] statistics` and `make_report` in the same file) become one `stages`. The rule:
    - start from `stages.DEFAULT`;
    - `plot = false` drops `plot`;
    - `stats = false`, or `[plot] statistics = false`, drops `stats`;
    - `make_report = true` adds `report`.
    
    The key is written only when the result differs from the default, and its parent's `stages` if a configuration's;
  - **a list of sets:** `plot = [...]` becomes `[plot] draw = [...]` and `stats = [...]` becomes `[stats] sets = [...]`. If the file already sets those keys to something else, the file is listed under "by hand" in the report and not rewritten;
  - **in documents:** `[plot] statistics` and `make_report` are deleted;
  - **`[heimdall.plot] replot`** is deleted, and each such file is listed, because a preference is a user's habit and the report should show it. `only`, `no_plot`, `no_stats` and `stats_only` are not preferences (`NOT_PREFERENCES` refuses them in a file today), so no file holds them.
- **Acceptance:** the index's five steps. Each rewritten configuration's `Configuration.stages`, loaded with this round's code, equals what the old keys meant under the rule above. The script computes the old meaning from the old text with `tomllib`, and the new one with `config.load`. `heimdall check` is clean in each work dir.
- **Files:** none in git, as [the index's rewrite](../00_Index.md#the-work-dir-rewrite-g5-g6-how-every-round-does-it) says: `$HEIMDALL/forge/rewrites/04/`, `$HEIMDALL/forge/backups/04/`, and after the word the work-dir files the report names. A rewritten snapshot's digests in its `snapshot.toml` are among them.
- **Check:** `taskset -c 0-5 nice -n 10 python3 $HEIMDALL/forge/rewrites/04/rewrite.py --dry-run`, then after the word the write and `--verify`, then `heimdall check` in each work dir and `heimdall status <A>/<E>` for each AE with Runs.
- **Seam:** [the index's rewrite seam](../00_Index.md#the-work-dir-rewrite-g5-g6-how-every-round-does-it), in `$HEIMDALL/forge/scratch/04/work`, seeded with:
  - one errand file's `[errand]` with `plot = false`, and its `[plot]` with `make_report = true`. The write gives `stages` without `plot` and with `report`;
  - one `[cfgs.<n>]` with `stats = ["<a set of the file>"]`. The write gives `[stats] sets` that list;
  - one `[heimdall.plot] replot = true`. The write deletes it and the report lists the file.

  `--verify` finds each configuration's `stages` equal to what the old keys meant.
- **Blocked by:** P5.2.
- **Log:**
  - 2026-11-28: `forge/rewrites/04/rewrite.py` written, on round 01's frame: each change made on the parsed TOML and on the text, the text parsed again and compared; `stages` placed where the first old boolean stood, else at the table's end; a snapshot config's digest in its `snapshot.toml` recomputed (sha256 of the new bytes, the line replaced in place); `--verify` loads each configuration with today's `config.load` in a subprocess and compares `stages` and `draw` with the old keys' meaning.
  - Seam on `forge/scratch/04/work`: `[errand] plot = false` + `[plot] make_report = true` → `stages` without plot, with report; `[cfgs.default] stats = ["pdfs"]` → `[stats] sets = ["pdfs"]`; `plot = ["pdfs"]` → `draw`; `[heimdall.plot] replot` deleted and listed under PREFERENCE; a snapshot copy with its digest recomputed. My first seed gave `pdfs` (a pdf set) to every configuration, and `heimdall check` refused it for `single`, which varies no pdf: correct under the old keys as under the new, so the seed gives `single` its own `plot = []`. Write and `--verify`: exit 0, 2 configurations compared; the other check failures are the fixture's unbuilt programs and absent analyses.
  - The real dry run (`forge/rewrites/04/report.txt`, 169 KB): work dir 1, 148 files (13 config files, 135 snapshot copies, 134 `snapshot.toml` digests); work dir 2, 3 files (1 config file, 2 snapshot copies). All 831 changes are `plot = [sets]` → `draw = [sets]` in `[errand]` or a `[cfgs.<n>]`; no boolean, no `stats` list, no `[plot] statistics` or `make_report`, no `replot`, nothing by hand. A file with `[cfgs]` and no `[errand]` (an imported one) first crashed `expected`; fixed.
  - ⏸ The write waits for the developer's word.

## P6.2 The live doc's last state, the suites · XS
- **Acceptance:** `docs/live/stages.md`:
  - **Now holds:** the seven stages; `[errand] stages`; `--stages`; `heimdall stats`; `plot AE|AER…`, `--with`, `--keep style`, `<A>/<E>/across`; the report stage; compare figures once;
  - **No longer holds:** each stable sentence that names a deleted key or flag (`grep -rln "make_report\|--stats-only\|--no-stats\|--no-plot\|--style-sync\|--across\|\[errand\] plot\|--only" docs/stable/`);
  - **Decisions:** one note per decision-log row a reader relies on, with new V ids.

  The fast suite, then the slow suite, each alone, are green.
- **Files:** `docs/live/stages.md`, and the regenerated `docs/MAP.md`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q -m "not slow"`, then `taskset -c 0-5 nice -n 10 python -m pytest -q -m slow`.
- **Seam:** `tests/runner/test_docs.py`, as [a live-doc step's seam](../00_Index.md#a-live-doc-steps-seam) names it.
- **Blocked by:** P6.1.
- **Log:**
  - 2026-11-28: the stable pages (16) name the new forms; replaced decision rows name their V id (522c350). The fast suite: 2767 passed, 11 skipped. The slow suite, alone: 160 passed, 20 failed, every one a round 03 leftover: the slow gates wrote the model's v2 text (`event_count`, `[errand.cfgs.<n>]`, `baseconfig`), refused since round 03, and named Runs without their serial. `support.v3(text)` writes them through `helpers.as_file` (a `target = "tool/key"` string kept whole), the paths name `01_<label>`; the cluster finish log says `combine, post, plot, stats done`. Found doing it: a sweep's journal named the next run's journal by the unplanned configuration, without its serial (`sw/b/status.jsonl` for `sw/01_b/`), so `watch --file` could not follow on: fixed, 9eceadf. The 20 pass after (83089f9).
