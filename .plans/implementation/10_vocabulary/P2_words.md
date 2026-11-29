# P2: the words, then the keys

## P2.1 The words in docs, help and messages · M
- **Acceptance:**
  - every use P1.1 listed is rewritten to the table's word: the schema's `doc` and `notes`, the parser's helps, each `HeimdallError` text and hint, and `base.toml`'s comments. One word a commit;
  - `rank --baseline`'s metavar and help say `quantity=tag`, as `--points` and `[plot].sets` do;
  - `heimdall explain` on each key P1.1 lists gives a doc using the table's word.
- **Files:** `framework/schema/*.toml`, `framework/runner/*.py`, `framework/plot/**/*.py`, `src/Apps/Paint/base.toml` (comments only, so no rebuild), `docs/reference/` (regenerated), and the tests asserting a changed text (`grep -rn "<old text>" tests/` per word).
- **Check:** `$HEIMDALL/forge/scratch/10/words.py --check` (the P1.1 script, which then asserts every use matches its row) prints nothing; `(cd framework && python3 -m runner.docs)`; the fast suite.
- **Seam:** `words.py --check`, which asserts every listed use matches its row; and `test_docs.py`'s `test_explain_answers_every_setting` (`:194`), which reads every key's doc.
- **Blocked by:** P1.1, the developer's word.
- **Log:**
  - 2026-11-29, `1c3abf7`: `forge/scratch/10/p21.py`, 33 exact replacements in 10 files, all or nothing: a metric where "a statistic" or "the numbers" meant one; "ranks" for "scores"; a tool table's `<name>` for `<tag>`; `rank --baseline q=tag`; `[plot.statistics]`'s docs at round 09's paths (they still named the flat ones: a contradiction found and fixed). The method record keeps "numbers" (D6). The reference regenerated; five tests asserting old texts updated; 925 passed. Not one commit a word, as planned: one sweep script, one commit, so each word's edits are its script rows.


## P2.2 The keys that move; the rewrite · S (⏸ if the dry run finds a change)
- **Acceptance:**
  - each key P1.1's table moves (the draft: a curve's and a merge entry's `tag` → `name`) is renamed in the schema and its readers (`sweep.py`, `plot.py` and `plotdoc.py`, at the sites I-153 names and any found at pickup). The old key is unknown (scorched earth);
  - `heimdall tag` becomes `heimdall mark`, if the table keeps that row:
    - its parser and handler;
    - the Run's record field (`plotdoc.py:881`'s, and the registry's if it holds one);
    - `complete.py`;
    - round 05's `test_the_command_set` (`tests/runner/test_one_cli.py`), whose list names `tag`;
    - the generated reference.

    A Run's recorded marks file or field is part of the rewrite;
  - `test_identity_golden.py` is green: no renamed key is hashed;
  - the rewrite, as [the index's](../00_Index.md#the-work-dir-rewrite-g5-g6-how-every-round-does-it), with `forge/rewrites/10/rewrite.py`. It renames each moved key in `configs/`, the snapshots and the plot documents, and a Run's tag field or file to its new name.
- **Files:** `framework/schema/run.toml`, `framework/runner/sweep.py`, `framework/runner/plot.py`, `framework/runner/plotdoc.py`, `framework/runner/cli.py`, `framework/runner/complete.py`, `tests/runner/test_run_tags.py` (renamed with the command, if it is), `tests/runner/test_one_cli.py`, `tests/fixtures/work/configs/**/*.toml` (with their tests), `docs/reference/` (regenerated).
- **Check:** the round's identity check, `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_identity_golden.py`; the fast suite; the rewrite's dry run, the word, the write and `--verify`; `heimdall check` in each work dir.
- **Seam:** two.
  - **The schema:** a test in `tests/runner/test_one_cli.py`, beside `test_the_command_set`. `heimdall explain` on each moved key's new path prints it, and on its old path is refused as unknown.
  - **The rewrite:** [the index's rewrite seam](../00_Index.md#the-work-dir-rewrite-g5-g6-how-every-round-does-it), in `$HEIMDALL/forge/scratch/10/work`, seeded with each moved key in its old form in one errand file, and a curve's `tag` in one plot document. The write renames them, and `--verify` passes.
- **Blocked by:** P2.1.
- **Log:**
  - 2026-11-29: no key of a curve or merge entry moves (D2: a merge entry's `tag` is its value's tag, `tag`'s one meaning). A Run's tag moves whole to **mark** (D1): `[errand].mark`, `[cfg].mark`, `run --mark`, `heimdall mark`, the record's `mark` file (`[labels].mark`), `[source].mark`, `@mark` and `unmarked`; the code's names with it (`run_mark`, `give_mark`, `check_mark`, `MARK_FILE`, `write_mark`, `UNMARKED`, `Configuration.mark`, `RunRequest.mark`, `serials.RUNTIME`, `complete.py`, the status and show columns, the report's facts). The one-line legacy record file is no longer read: no work dir has one (the rewrite's dry run). Kept (D5): the registry's `configuration_tags`, a started event's `tag`, provenance `tools[].tag`. `tests/runner/test_run_tags.py` → `test_run_marks.py`, with the seam `test_the_words_before_marks_are_refused` (the old keys refused by the schema walk, `--tag` and `heimdall tag` by the parser, `explain` of the new paths answering and of the old refused) in place of a test in `test_one_cli.py`, as it is the marks' file. The rewrite: `forge/rewrites/10/rewrite.py`; its seam in `forge/scratch/10/work` against `work.orig` passed (keys, `@tag`, the record file and its `[labels].tag` moved, `--verify` clean); the real dry run found 0 files in every work dir, so nothing was written.

