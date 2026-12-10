# Round 50 · Stats on the plot side: plot reads numbers, the bar graphs end, rank, new metrics, batch, old forms

Stage 3. Written 2026-12-08 from [design plan 20](../../design_plans/20_stats/00_Plan.md)'s [R42](../../design_plans/20_stats/R42_stats.md), phases 6 and 7 (S-22 to S-28, A13), against `6a8fb7e`. This is what round 44 called "round 48" (Y3). Rounds 47, 48 and 49 have since been used by other sessions (Slurm watch, image host, plot inputs), so it is round 50. Round 43 (documents) follows it.

Not ordered built yet: the developer's order starts it. One pause, at P6.3/P7.3: the script's real run is asked, never assumed (Z1).

**Phase 0 fixes round 44's one defect and closes rounds 44 and 47 (Slurm watch),** each quick-reviewed on 2026-12-08 (their Progress).

## The gate

Design 20's decisions bind: A1–A17, K1–K11, Q1, Q3–Q7, V7b, I1–I7, S1, and round 44's Y1–Y6. Round 42's X6 bridges end here (P6.1). The developer answered this round's own questions on 2026-12-08:
- **Z1 The refusals land with the script.** Old forms are refused in P6.1; the script is written and tested in P6.2; its dry run over every work dir in `workdirs.toml` (read only) is shown at the round's end (P6.3). The real run is asked then. Until it runs, an old-form work dir is refused naming the new form and the script.
- **Z2 `legend.flag` off by default.** No page's bytes move until a set asks for the mark.
- **Z3 The summary typeset despite a failed view,** fixed in P0.1: the view marked `(not drawn)`.

Planner's decisions (D), each the developer's to overturn at the order:
- **D1** Round 50's number: 48 is round 48 (image host) now; every page that said "round 48" for this work was repointed at planning (design 20, R42, the two indexes, round 44's Postponed).
- **D2** `rank --sets` is kept, not R42's `--set`: round 05's flag is in the code and an earlier decision; R42's spelling was a slip. `--within` and `--analysis` are added as R42 has them.
- **D3** The new metrics are opt-in, in no default set, so no set's numbers move (P4).
- **D4** `cell` → `batch` changes no path on disk and no hashed string (P5): an identity moving is an ask-first, not this round's.

Assumptions standing:
- **No identity moves** (I6, D4). No base library moves; scipy is already in the stack (round 44's P1.0).
- **Plot's pages keep their bytes**, but where a page's legend shows a number: those numbers come from the set, and they may differ in the last digit shown from the page's own (P1.2's acceptance holds them to the set). The copy's pages are compared before and after, each difference listed.
- **The developer's uncommitted hunks are never committed:** read at pickup (`git status --short framework docs`); the commit helper sets them aside, as round 44's did.
- **Other sessions commit in this tree:** commits through a temporary index (round 44's `step.sh` and `mkpatch.sh` in `forge/scratch/round44/`, copied to `round50/`).

## Found while planning (at `6a8fb7e`)

- `plot.py` still ranks a page itself for its legend (`_page_ranks` `:72`, a `ranking.rank` call), so a page's rank and its set's can differ today: P1.2.
- `class = "metric"` (`plot.metric_pages` `:99`, `metric_figures` `:247`) duplicates round 44's `metric` view: P1.3.
- Three old forms are read through bridges, each saying "round 44 refuses it": plot-set names in `[stats] sets` (`stats/spec.py:165`), `over_pages` (`runner/measures.py:250`, `stats/method.py:197`), page-keyed weights (`measures.py:255`). Round 44 did not refuse them (they were Y3's, this round's): P6.1.
- `cell` names a batch's folder (`18x275`) and a user key (`[[report.section]] cells`); `figure_classes.toml`'s paths say `<cell>`: P5.
- `metrics.py` is 755 lines; no size test caps it. P4.1 may put the shape metrics in a file of their own.
- `forge/rewrites/mpl_only.py` is the script's precedent (P6.2).

## Phases

| Phase | What | Check | Blocked by | Size |
|---|---|---|---|---|
| [P0](P0_close.md) | the summary despite a failed view (Z3); rounds 44 and 47 closed | views stage, stats graph, docs | — | S |
| [P1](P1_plot_reads.md) | plot reads its numbers from a stat set; flag, order, highlight; `class = "view"`; `metric` refused; points by label (I-232) | plot numbers, legend, plot stage | P0 | M |
| [P2](P2_bars_end.md) | the bar graphs end; the report's sections read stat sets | views stage, report, report draw | P1.2 | M |
| [P3](P3_rank.md) | rank: `--within`, `--analysis`, `--by-observable` | rank cli | P1.4 | S |
| [P4](P4_metrics.md) | `w1_shift`, `runs_z`, `bump_z`, `band_depth`, `cct`, `tippett`; scipy's gammaincc; `legacy_ranking` gone | metrics, chain | P0 | M |
| [P5](P5_batch.md) | `cell` → `batch`, one commit | the fast suite, identity golden | P3, P4 | M |
| [P6](P6_old_forms.md) | old forms refused; the script; the dry run (⏸ Z1) | stats stage, the script's tests | P2, P5 | M |
| [P7](P7_close.md) | docs, the suites, hand-over (⏸) | docs, fast, slow | P6 | S |

The frontier at the order: P0. After it: P1 and P4 together; P2 and P3 after P1's steps.

Milestones (checkpoints, each written in Progress; no pause but ⏸):
- **P1.3:** the copy's plot pages before and after, each byte difference listed with its cause.
- **P2.2:** the copy's report on the default preset, its Leaderboard and Marginals sections.
- **P6.3 ⏸:** the dry run's records for every work dir, shown; the real run asked.

## Not yet specified

- **P2.1:** whether `cli_parse` keeps a retired-flag table to name `strata` for `--no-stat-bars`, or argparse's bare error stands (round 47's open finding is the same question; settled together at P0.2's issue).
- **P3:** the rank command's live doc's name (read at pickup).
- **P4:** the live doc for metrics, or only the generated reference (read at pickup).
- **P6.1:** whether `[stats] compute` is an old spelling of `sets` (read at pickup: `stats/spec.py:157`); if so, it is a seventh old form.

## Always / Never

- Always: each step's check before the next; one concern per commit, staged by path through a temporary index; each live doc with its change.
- Never: a work dir written (the dry run reads only; the real run on the developer's order); an identity or seed's parts; `tests/reference/`; an app or plugin rebuilt; the developer's hunks staged; a push.

## Decision numbers

V592 (P1.5), V593 (P2.3), V594 (P4.5); more from V595. Issues from I-233 (P0.2).

## Progress

- 2026-12-08: written. Waiting for the developer's order.
- 2026-12-08: ordered built ("Implement round 50"). The tree's `framework`, `docs` and `tests` held no hunk of the developer's at pickup, so commits go straight from it, staged by path (`git commit -- <paths>`).
- 2026-12-08: **P0 done.** P0.1 `c7246de` (its check: 62 passed, 575 s; `test_docs`): `draw.graph.Job` gained `follows` (an order, ready once they settle) and `prepare` (the parent's, given the outcome when the job is ready, before its stamp is read); the summary follows its views and, prepared, says the missing ones `(not drawn)` in its TeX and names them in its stamp. Its doc went to `drawing.md` (`views.md` is at its cap). P0.2 `3eb2cfe`: rounds 44 and 47 (Slurm watch) in Notes; I-233–I-239 filed (I-234 closes at P2.2, I-238 is P2.1's question too); I-217 closed; `44_views/` archived as `forge/scratch/round50/closed/44_views.tar.gz`; `47_slurm_watch/` and design 24 deleted. Next: P1.
- 2026-12-08: **P1.1–P1.2 done** `0b93e9f`: the reader in `statstable.py` (not a new module: the stable rank table is at its cap), V592. The rank legend's integration test now measures before it draws (F1), and reads the board's places over both cells.
- 2026-12-08: **P1.3 milestone:** the copy's 724 plot files before and after, none different; the flag run marks exactly the two flagged MSHT20qed_lo points (Implementation_Notes).
- 2026-12-08: **P1 done.** P1.3 `06e5424` (its milestone above); P1.4 `09eddd4` (I-232 closed); P1.5: `live/plot-numbers.md` holds V592 and what P1 built, the numbers a page shows held by its document, not a stamp (I-218). Next: P2.
- 2026-12-08: **P2 done.** P2.1 `7fb91ea` (+ `506af56`, its integration test measuring first; I-238 closed by `groups.RETIRED`); P2.2 `0e6a964` (a report's sections name views; the default report's Leaderboard and Marginals; I-234 closed); P2.3: `live/bars-end.md` holds V593, and six live docs and four keys' docs no longer claim a bar graph. Two `test_docs` cases fail on the stable pages' `code:` (`bars.py`), which wait on the developer's order. Next: P3.
- 2026-12-08: **P3 done** (one commit, P3.1–P3.3): `rank --within`, `--analysis`, `--by-observable` (`--by-page` refused), `live/rank-reads.md`. On the copy: `--within` equal to `leaderboard.csv`'s rows; `--analysis marginals` its 14 rows; the refusals name what the set holds. Next: P4.
- 2026-12-08: **P4 done.** P4.1–P4.2 `d59816b` (four opt-in metrics in `stats/metrics_shape.py`, thresholds from 10⁴ draws); P4.3 `68ba31a` (`cct`, `tippett`, scipy's `gammaincc`, V594); P4.4 `2df073e` (`legacy_ranking` gone); P4.5: `live/metrics-more.md` holds V594. `43baa52` fixed a P1.3 test. Next: P5.
- 2026-12-08: **P5 done** `d7f69b3`: batch in code, messages, keys' docs; `[section.cells]` → `batches` (refused naming it); kept and listed in `live/batch.md`: the stat sets' stored `cell` (a stratum), `{cell}` (a question to the developer), a grid's cells. I-240 (failing before the round) and I-241 filed. Next: P6.
- 2026-12-08: **P6 done** `dafe74a` (P6.1): the bridges go, each old form refused naming its new one and the script. P6.2: `forge/rewrites/stats_forms.py` and its 11 tests, gitignored. P6.3: the dry run `records/20261208-054605`: Brookhaven refused (a live run); the other three hold no old form. ⏸ The real run waits for the developer (for Brookhaven, after its run). Next: P7.
- 2026-12-08: **P7 done** `6b44c1d` (docs, drift), `f6845f7` `4980c7d` `6bdce2a` `2503d90` (the fast suite's six). **Fast suite:** 15 failed, 4860 passed, 6 skipped. 6 were this round's, fixed and rerun green; 9 are known: I-240 (draw-together), the 2 stable pages naming `bars.py`, I-207's six (palettes ×4, twelve colours, mkhtmls). **Slow suite, alone:** 172 passed. Restat (R4): the copy measured at P2.2's milestone; not again after P3–P6, and no work dir. ⏸ **Hand-over: waiting for review (stage 4) and the developer's answers below.**
- 2026-12-08: **After the hand-over, on the developer's word:** `{cell}` → `{batch}` (`79d452e`); ruff's findings of the round fixed (`c581c99`); `plot`'s completion by Errand (`cbee888`). The second dry run (`records/20261208-092006`) finds no old form in any of the four work dirs, Brookhaven included: the script's real run would write nothing. Waiting for review (stage 4).
