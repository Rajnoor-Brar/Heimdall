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
