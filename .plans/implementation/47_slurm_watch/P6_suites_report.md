# P6 · Suites, hpc, report

**Acceptance.** The fast suite, then the slow suite, each alone at the round's last commit, their counts here and in
00_Plan.md's Progress; hpc's checkout pulled (`git pull --ff-only`) only once the developer has said to push, then
`heimdall runs -w` tried by hand on a submission there; the round's one report given.

**Check.** `python -m pytest -q -m 'not slow'`, then `python -m pytest -q -m slow` (docs/rules/work.md § The suites).

Blocked by: P0–P5

## Log
- 2026-12-07 · First fast suite at 512ead6: 11 failed, 4742 passed, 6 skipped. Four were this round's (an old spelling in
  slurm-watch.md, an import cycle through `cluster_watch → session_jobs`, "no Run" said for a two-part job ref, test_site
  reading removed flags), fixed in e1579ce with 239 passed in their files.
- 2026-12-07 · Fast suite at e1579ce: 8 failed, 4745 passed, 6 skipped, 170 deselected (25 min 37 s).
  - 7 carried from other sessions' work: test_palettes ×4, test_mpl_drawing twelve colours, test_plot line styles,
    integration test_plot_stage runs drawn together.
  - 1 collision, not a defect: `test_dry_runs_keep_no_serial_the_next_real_run_takes_their_run_back` failed as
    `os.getcwd()` raised FileNotFoundError (its work dir deleted under it); alone it passes. Another Claude session on
    this machine was running pytest on the same `forge/scratch` during this suite (seen: its `pytest tests/runner/
    test_plot_inputs.py test_shards_views.py test_draw_stamps.py`). The same cause emptied `forge/scratch/runs` during
    an earlier targeted run (Implementation_Notes).
- Slow suite: not run. The other session's pytest was still running; one pytest session at a time.
- hpc: not pulled, no push asked.
- 2026-12-07 · Slow suite at 36c8c3b (round 48's commits on top): 170 passed, 4813 deselected, 0 failed (27 min 22 s), no other pytest running.
