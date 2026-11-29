# P1: the word table, exact

## P1.1 Every use, listed · S (⏸ the developer's word)
- **Acceptance:**
  - a script at `$HEIMDALL/forge/scratch/10/words.py` lists every use of the eight words (`statistic(s)`, `stats`, `metric`, `measure`, `number(s)`, `rank`, `score`, `tag(s)`, `label(s)`, `name`, `title(s)`):
    - in the schema's keys and docs (`framework/schema/*.toml`);
    - in `cli.parser()`'s helps;
    - in `HeimdallError` texts and hints in `framework/runner/` and `framework/plot/`;
    - in `src/Apps/Paint/base.toml`'s comments.

    It prints them grouped by word, with each use's file, line and text. A use of `name` as a Python name is not a use: the script reads strings and TOML only;
  - `Implementation_Notes.md` gets [the draft table](00_Plan.md#the-draft-word-table-p1-makes-it-exact), made exact:
    - for each use, its meaning in the table, or a new row if it has none;
    - the keys that would move, each with its old and new path;
    - the counts of messages to change, per word.

    A use the draft would change and the code shows to be right as it is gets a note;
  - the draft's two decisions are kept or changed with their evidence: `heimdall tag` → `heimdall mark`, and the curve and merge entry's `tag` → `name`.
- **Files:** `Implementation_Notes.md` only.
- **Check:** the script's output is in the notes, and each group has its row.
- **⏸:** write the state to Progress and stop. The developer reads the table and gives the word, or changes rows.
- **Seam:** `words.py` on known lines, checked by hand once:
  - the first hit of `grep -nw "metric" framework/schema/run.toml` (a whole word, so not "symmetrically"; `:1018` at `fc70439`) is listed under `metric`;
  - a Python name `name` (a `def name(` or `.name` in `framework/runner/`) is not listed, which proves the script reads strings and TOML only.
- **Blocked by:** round 09's close.
- **Log:**
  - 2026-11-29: `forge/scratch/10/words.py` written and run at `b9ace3b`; its counts, the table made exact and decisions D1–D6 are in [the notes](Implementation_Notes.md). The seam held: `run.toml`'s first `metric` is listed, a `def name(` is not. The ⏸ was answered by the developer's "decide alone, log each": the recommendations taken, each logged.

