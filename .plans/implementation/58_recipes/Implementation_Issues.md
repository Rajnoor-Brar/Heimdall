# Round 58 · Implementation issues

Each finding left open: its output, and what it blocks.

- **`test_docs::test_every_tool_folder_has_its_page` fails at HEAD, before this round:** `AssertionError: no page in
  stable/tools/: ['rt2yd']`. The tool folder came with `98889dcd` (round 51 P4.2) without its page. Outside this round's
  scope (round 51's); it blocks nothing here. Every later `test_docs` run counts it as this one known failure.

- **P1 · The lab PC's stack is already `changed` at HEAD, before this round.** `forge/scratch/round58/baseline.tsv`:
  of 26 stamps, 24 differ from HEAD's digest of their recipe at their installed release (onnxruntime and openloops
  match). The base was re-solved on 2026-12-06 after every stamp (2026-10-15 to 24), and recipes and the engine changed
  since; the base-hash of the two libraries not yet installed (`cfitsio`, `vdt`) does not explain it alone. So "the lab
  PC's digests hold" (gate 7) cannot be measured against the stamps: whatever this round does, the next build on the
  lab PC rebuilds 24 packages. **Blocks:** P2 onward (the milestone). The developer's choice: go on with HEAD's own
  digests as the baseline (`baseline.tsv`'s `head` column, `baseline.py --compare`): the refactor keeps each
  package's digest as HEAD computes it now.
- **2026-12-12 · P4 · seven fast tests fail at HEAD (`7d774422`), before P4:** `test_palettes.py` (three
  `test_a_palettes_colours_keep_their_scores`, `test_every_palette_is_colours_and_distinct_is_the_default`: `distinct`
  has four more colours than the tests expect), `test_mpl_drawing.py::test_twelve_curves_take_distincts_twelve_colours…`,
  `test_plot.py::test_mpl_cycles_mkhtmls_line_styles_when_the_palette_wraps`, and
  `test_runs.py::test_a_lost_run_without_a_log_ends_at_its_entrys_last_write_never_now` (FileNotFoundError). Run in a
  clean HEAD worktree: the same seven fail. Not this round's; for the developer.
