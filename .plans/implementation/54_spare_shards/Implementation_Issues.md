# Round 54 · Implementation issues

Each finding left open: its output and what it blocks.

## I1 · Two checks fail from another session's work (2026-12-08, P1)

Seen in P1's check, at 8bc1272 with another session's uncommitted files in the tree. Neither is this round's; it
blocks nothing here.

- `test_sizes::test_each_file_is_one_job`: `framework/runner/cli_parse.py (806 lines)` and `framework/stats/metrics.py
  (801 lines)`, both so at HEAD (round 51, 745614f).
- `test_docs::test_every_tool_folder_has_its_page`: `no page in stable/tools/: ['rt2yd']`. `framework/tools/rt2yd/` is
  untracked, another session's work in progress.

## I2 · The fast suite's 37 failures are other work's (2026-12-08, P6)

The 37 failed again run alone, at 3c82819e with other sessions' uncommitted files in the tree. None touches round 54's
code; their errors:

- `test_plot_stage` (15), `test_summary_layout`, `test_stats_graph`: `statistics/all/statistics.csv` missing and
  `statistics.json is format 1; this Heimdall reads format 5`, and a summary's `pdflatex exited 1`: the stats layout
  and format (round 53 and the uncommitted stats work).
- `test_palettes` (4), `test_mpl_drawing`, `test_plot` (palette wrap): the uncommitted `look.toml` and palettes.
- `test_one_cli` (2): `'hepdata'` an extra command, from round 51's `heimdall utils hepdata` (745614f), its tests not
  updated; `test_formats::test_a_root_graph_is_a_scatter`: an OSError (rt2yd, untracked).
- I1's two.

## I3 · Two slow tests failed in the suite and pass alone (2026-12-08, P6)

- `test_spares::test_worker_a_shard_another_process_merged_without_stops_as_a_spare`: run A did not end within
  `SPARE_POLL + 60` s of run B merging the point (`TimeoutExpired` at test_spares.py:316). Alone it passes in 31 s,
  6 times out of 6, also after the tests before it in the suite's order; not reproduced. A cause it could be: another
  session's pytest starting mid-suite wipes the shared basetemp, the run's records with it.
- `test_gates_p1::test_sigma_at_four_threads_is_the_combination`: passes alone.
- `test_report_draw` (2 of 3 fail alone too): the leaderboard's file names (`002_duet.pdf` for `002_lepton-pdf.pdf`)
  and no `04_Shape_bars` PDF: the stats views, I2's.
