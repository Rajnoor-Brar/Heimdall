# P0 · Round 44's summary defect; rounds 44 and 47 closed

Source: the quick review of round 44 and round 47 (Slurm watch; their records now in [Notes](../../Notes.md#rounds)) (each one's Progress, 2026-12-08). Neither round has a defect against its plan. Round 44 left one small defect of its own, fixed here (Z3). Both rounds close here, as rounds 42 and 47 (fills) closed in round 44's P0.

## Steps

**P0.1 A failed view leaves the summary typeset** (XS; Z3).
- **The issue:** round 44's P5.3 made the summary job `need` every view job it places. So one failed view skips the summary for that pass, and the summary says nothing of the view (round 44's Implementation_Issues).
- **The fix:** the summary job no longer needs its views. It reads which of them were drawn when it runs (the pass's outcome, or each view's file being there and stamped). A view not drawn takes its `(not drawn)` line, as a missing figure does in the report. The summary's stamp holds which views were missing, so the next pass that draws them typesets it again.
- **The pass:** reports the view as failed and the summary as done.
- **Ordering:** the summary still runs after its views. That is an order, not a need, as round 41's graph gives it.
- Acceptance: a view job made to fail: the summary is typeset with that view's `(not drawn)` line, the pass reports one failure; the next pass draws the view and typesets the summary again.
- Check: `python -m pytest -q tests/runner/test_views_stage.py tests/runner/test_stats_graph.py tests/runner/test_draw_pool.py`.
- Files: `framework/runner/statstable.py`, `framework/plot/figures/summary_model.py`, `framework/draw/graph.py` (only if an order without a need is not yet there), `tests/runner/test_views_stage.py`, `docs/live/views.md`.
- Blocked by: —.

**P0.2 Rounds 44 and 47 closed** (XS). Work.md's stage 5, in one commit:
- **To `.plans/Issues.md`,** each an I-number from I-233:
  - round 44's open items:
    - the live base lacks `vdt` and `cfitsio` (the next `--base` moves the base hash; the developer times it with ROOT 6.42's rebuild);
    - "Where it goes wrong" does not link the bar graphs (moot once P2 removes them: closed by P2, said);
    - `test_complete`'s two and `test_runs`' clean, failing on a stale `.queue.1002.lock` in the scratch registry;
    - `test_gates_combine`'s seeds (slow), round 46's `98d7866`;
    - `test_plot_stage`'s draw-together and `test_draw_pool`'s stop, failing in the whole suite only.
  - round 47's finding: `heimdall run X --status` (and `--cancel`, `--sync`, `--probe`) gets argparse's bare "unrecognized arguments", naming neither `heimdall runs` nor `heimdall utils sites --probe` (its P0 accepted argparse errors; a pointer is the fix to weigh).
- **Closed:** I-217 (round 44's `efb8917`). I-232 (point labels) stays open for this round's P1.4.
- **To `.plans/Notes.md`,** a record per round, as round 42's: source, commits, what was built, suites, the review, the implementer's choices for the developer's yes. Round 44's choices:
  - `[parallel] paths`;
  - the interaction rule (V556);
  - `pareto` needing two categories with costs;
  - a set measured again drawing all its views (V444).
- **The folders:**
  - `44_views/` is untracked: archived as `~/Himinbjorg/forge/scratch/round50/closed/44_views.tar.gz`, then deleted.
  - `47_slurm_watch/` is tracked: deleted, its files in git at the close commit's parent.
  - Their rows in `.plans/implementation/00_Index.md` read closed.
- **Design 20's pages:** round 44 closed in its Progress (the repointing of "48" to 50 was done at planning, D1).
- **Design 24** (Slurm watch): its index row reads built and closed, if nothing else of it waits (read at pickup).
- **Links:** every link into either folder is repointed to its Notes entry (`grep -rn "44_views\|47_slurm_watch" .plans docs`).
- Check: `python -m pytest -q tests/runner/test_docs.py`; the grep finds only the index's closed rows.
- Blocked by: P0.1.
