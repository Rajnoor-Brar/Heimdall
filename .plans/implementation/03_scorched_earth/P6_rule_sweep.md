# P6: the rule, the sweep, the work dirs

Verified when `docs/rules/code.md` states scorched earth, the closing sweep finds no legacy marker, and both work dirs check clean with the round's code.

## P6.1 `code.md`'s rule · XS
- **Acceptance:** `docs/rules/code.md:15` changes from:

  > **A breaking config form:** refuse the old form with a hint, and teach `heimdall migrate` to rewrite it.

  to this text:

  > **A breaking config form:** the old form is an unknown key, refused by the schema like any other, with no rename table and no rewriter in the package. The developer's work dirs are rewritten once, by a script outside the package, dry run first (`docs/rules/work.md`).

  The rules are not stable docs, so this is an edit, not a live doc. It is made on the developer's Q6.1.
- **Files:** `docs/rules/code.md`.
- **Check:** `grep -n "heimdall migrate" docs/rules/*.md` prints nothing; `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_docs.py`.
- **Seam:** the rule's text: `grep -c "unknown key, refused by the schema" docs/rules/code.md` prints 1. A rule has no code seam.
- **Blocked by:** P5.3.
- **Log:**
  - 2026-11-28: `docs/rules/code.md`'s rule is the plan's text. Seam: the grep counts 1; `grep -n "heimdall migrate" docs/rules/*.md` prints nothing.


## P6.2 The sweep · XS
- **Acceptance:**
  - each of these prints nothing:
    - `grep -rn "retired\|renamed\b\|OLD_\|LENIENT\|for one release\|for a release\|heimdall migrate\|records upgrade" framework/runner framework/stats framework/plot --include='*.py'`. Every remaining hit must be one of these, said in the log line by line:
      - a word that means something else, such as `record.py:582`'s "written whole, then renamed", `bifrost.py`'s folder set aside, or `workdirs.py`'s "renamed from";
      - `v3.py`'s translation tables, which round 06 removes.
  - the audit's 7.3 dead-code sweep, run again: a throwaway script that, for each module-level `def` and `class` in `framework/`, counts its whole-word uses beyond its own definition. It lists those with none. Each is deleted in this step with its test, or said in the log as reached by name (a string dispatch or a plugin path);
  - `vulture framework/ --min-confidence 80`, if `python -m vulture --version` works in the stack's env, with each finding handled as above. If vulture is not installed, the log says so and nothing is installed.
- **Files:** whatever the sweep finds, each named in the log.
- **Check:** the grep above, and the sweep script's last line `unreferenced: 0`.
- **Seam:** the sweep script, proven before it is trusted:
  - it is run on a copy of `framework/` under `$HEIMDALL/forge/scratch/03/sweep/`, with `def zz_unused(): pass` added to the copy's `runner/paths.py`;
  - it lists `zz_unused`, and `unreferenced: 1`. Then on `framework/` itself, `unreferenced: 0`.
- **Blocked by:** P6.1.
- **Log:**
  - 2026-11-28: the grep's hits, each another meaning or round 06's: bifrost's `retired` (a folder set aside), `STOP_HOLD_HELP` (OLD_ in HOLD_), workdirs' "renamed from", record's "written whole, then renamed", cli's "the record's config has moved or been renamed", transforms' "renamed /REF/…", schema's `_renamed` and v3_entries' "renamed" (the v3 translation, round 06). `v3.py`'s docstring said a v2 file is read "for one release": rewritten. The sweep script (`forge/scratch/03/sweep.py`, uses counted in framework, tests and src) on the copy with `zz_unused` listed it; on framework it listed `plotdoc.from_manifest`, deleted, then `unreferenced: 0`. A whole-word count misses a name two modules share: `plotdoc._config_name` (house.py has its own) was found by hand and deleted. vulture is not installed in the stack's env: nothing installed.


## P6.3 The live doc and the work dirs · XS
- **Acceptance:**
  - `docs/live/scorched-earth.md`:
    - **Now holds:** one form; an old key is an unknown key; `migrate`, `records`, `score`, `deck`, `stats` and `setup --project` are gone; `[errand] configuration`; statistics of format 3 only;
    - **No longer holds:** every stable sentence that names `heimdall migrate`, `records upgrade`, `[file] schema`, v2, or "is now" (found with `grep -rln "migrate\|schema = 2\|records upgrade" docs/stable/`, each page in **Stable pages need**);
    - **Decisions:** one per decision-log row that a reader may rely on, each with the next free V id (the index's [V id rule](../00_Index.md#the-v-id-rule));
  - the index's rewrite check holds in both work dirs: `heimdall check` is clean, and `heimdall status <A>/<E>` runs for each AE that has Runs.
- **Files:** `docs/live/scorched-earth.md`, and the regenerated `docs/MAP.md`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q -m "not slow"`, then `taskset -c 0-5 nice -n 10 python -m pytest -q -m slow` alone, then in each work dir `heimdall check`, and `heimdall status <A>/<E>` for each AE under `results/` that has Runs.
- **Seam:** `tests/runner/test_docs.py`, as [a live-doc step's seam](../00_Index.md#a-live-doc-steps-seam) names it.
- **Blocked by:** P6.2.
- **Log:**
  - 2026-11-28: the fast suite: 3 failed, 2749 passed, 1 error. The error was this session's own edit of
    `tests/fixtures/work/README.md` landing during the run (the fixtures guard saw it), not a test writing there. The
    failures were `docs/MAP.md` not regenerated, and two tests that still read a record without `format` as format 1
    (`test_house`, `test_lifecycle`): they now give a format, or expect the refusal. Rerun: 26 and 624 passed.
  - The slow suite is deferred to round 04's close, which runs it once over both rounds: it holds the tree for half
    an hour, and round 04's first step edits `cli.py`, which its subprocesses load.
  - Work dir 1: `heimdall check` fails on the files of `configs/legacy/` whose `[errand].assignment` is not their
    folder (as before this round: they wait on the developer); the rest is ok. Work dir 3: `check` fails on two files
    of a dialect older than v2 that sit unmerged in its git tree (`UD`), so assumption 2 keeps them unwritten; they wait
    on the developer with its conflict-marked file. `heimdall status <A>/<E>` takes an errand file today, not a results
    AE: each AE answers "not planned: no errand file", as it did before this round. Round 05 makes AE a target.
