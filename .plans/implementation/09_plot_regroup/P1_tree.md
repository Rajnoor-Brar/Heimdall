# P1: the tree, exact

## P1.1 Every key's new home · S (⏸ the developer's word)
- **Acceptance:**
  - a table in this round's `Implementation_Notes.md`, one row per key as the code holds it at pickup:
    - every `[plot.<key>]` entry of `framework/schema/run.toml`;
    - every leaf of `src/Apps/Paint/base.toml`;
    - every key a figure takes (`schema.keys("figure")`);
    - every key of `framework/schema/figure_classes.toml`'s `own`, `refuses` and `needs` that names a `[plot]` key.

    Its columns are the old path, the new path, the type, and "moved", "renamed" or "kept";
  - the rows follow [the draft tree](00_Plan.md#the-draft-tree-p1-makes-it-exact). A key the draft does not place gets a home by the rule "the object it describes" and a note. A key the draft places where the code shows another meaning gets a note and the better home;
  - the table is checked by a script at `$HEIMDALL/forge/scratch/09/tree.py`, which reads the schema and `base.toml` and prints each key missing from the table, or placed twice. It prints nothing.
- **Files:** `.plans/implementation/09_plot_regroup/Implementation_Notes.md` only.
- **Check:** the script's empty output.
- **⏸:** write the state to Progress and stop. The developer reads the table and gives the word, or changes rows, which are then written into the table before P2.
- **Seam:** `tree.py`, proven before it is trusted: with one row deleted from a copy of the table, it prints that key; with one row doubled, it prints it as placed twice. Then, on the table itself, nothing.
- **Blocked by:** round 08's close.
- **Log:** 2026-11-25, the table written (Implementation_Notes.md), `tree.py` empty after its seams; ⏸. 2026-11-29: rechecked at `b173eec` (rows for `statistics`, `make_report` gone; the figure classes' rows added), `tree.py` empty; the developer's word: as written.
