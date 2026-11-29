# P5: the view, the words, the rewrite

Verified when:
- the queue's place is on a job's first line;
- the queue's words are one set;
- `[heimdall]` keys have one spelling;
- the work dirs are rewritten to it, or nothing needed rewriting.

## P5.1 The queue's place on the first line · XS
- **Acceptance:**
  - `[2] host | work | queue 7f3a 2 of 4 | config`: the place sits before the config, so `_cut` (`house.py:731`) cuts the config first;
  - the state line no longer carries it.
- **Files:** `framework/runner/house.py` (`:755-768`), `tests/runner/test_runs.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_runs.py -k queue`.
- **Seam:** `test_runs_lists_a_queue_with_its_places_and_what_each_waits_for`, asserting the place on line 1 and its absence from line 4, and also at a width of 60.
- **Blocked by:** P4.2.
- **Log:**
  - 2026-11-25:
    - `runs_listing`'s first line is `[N] host | work | queue <q> P of L | config`. The place comes before the config, so `_cut` cuts the config first. The state line no longer carries it.
    - The test is in `tests/runner/test_queue.py`, not test_runs.py. It asserts the place on each `[N]` line and nowhere after it.
    - The plan's width of 60 is not a cut here: the fixture's lines are shorter. The test cuts one character short of the longest line instead, and the place stays whole.
  - Checks:
    - `pytest -k queue` on test_runs and test_queue: 43 passed;
    - then test_runs, test_live, test_queue and test_docs: 799 passed.

## P5.2 The queue's words · S
- **Acceptance:**
  - a queue has a **head** (running) and **places**; a job is **queued**, **held** or **cancelled**; a waiting job is **behind** `<job>`;
  - `_queue_say`, the state line (`after X` → `behind X`), help and hints use these words; "queued after", "predecessor" and "queued to" are in no user string;
  - the glossary gains the rows **head**, **place**, **behind**, **held**, **cancel**, **JOB**.
- **Files:** `framework/runner/jobqueue.py`, `framework/runner/house.py`, `framework/runner/cli.py`, `docs/live/job-queue.md`, `docs/stable/design/glossary.md` (through the live doc's **Stable pages need**, not edited).
- **Check:** `grep -n "queued after\|predecessor\|queued to " framework/runner/*.py` finds no string shown to a user (docstrings may keep the words), and `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_queue.py tests/runner/test_runs.py tests/runner/test_docs.py`.
- **Seam:** the existing tests' asserted strings, updated.
- **Blocked by:** P5.1.
- **Log:**
  - 2026-11-25:
    - The user strings say **behind**, **place** and **head** in:
      - jobqueue.py: the waiter's `say` lines, `_cancelled`, and `prioritise`'s "already first, behind its head";
      - house.py: the state line's `behind [N]`;
      - cli.py: the help of `--queued-to`, `--priority`, `--cancel`, `--dispatch`, `--prioritise`, `--resume-queue` and `STOP_HOLD_HELP`; the queued and held prints; cancel's and prioritise's prints; two refusals of `queue_run`.
    - `--queued-to`'s help no longer says a stopped run holds its follower. That has been wrong since P3.2; it now says `heimdall stop --hold` holds it.
    - The glossary rows are in the live doc's **Stable pages need**.
  - Checks:
    - the grep finds only docstrings and comments: jobqueue.py:132 and :152, cli.py:2844;
    - test_queue, test_runs, test_docs and test_live: 799 passed;
    - the slow `tests/integration/test_detached_runs.py`, two of whose strings changed: 12 passed.

## P5.3 `[heimdall]` keys in snake_case only · XS
- **Acceptance:**
  - `dest_of` no longer turns `-` into `_`, and a dashed key is refused as unknown with `did_you_mean` naming its snake_case form;
  - the docs and tests write `queued_to`, `no_plot` and so on.
- **Files:** `framework/runner/cli.py` (`heimdall_flags`, `:3917-3923`), `tests/runner/test_flags.py`, `tests/integration/test_gates_run_sweep.py`, `tests/integration/test_detached_runs.py`, `docs/live/job-queue.md`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_flags.py`, and `grep -rn "queued-to *=" tests docs framework` prints nothing.
- **Seam:** `test_flags.py`: `queued_to` taken, `queued-to` refused naming `queued_to`.
- **Blocked by:** P5.2.
- **Log:**
  - 2026-11-25:
    - `heimdall_flags`' `dest_of` no longer turns `-` into `_`. A dashed key whose snake_case form is an option is refused: "a [heimdall] key is written in snake_case", hint "did you mean 'queued_to'?". `_options()` still names each option by its snake_case form.
    - Moved to `queued_to`:
      - the relaunch's `--set heimdall.run.queued_to=false`;
      - the hints and prints naming `[heimdall.run] queued_to`;
      - `_file_queues`, which now reads `queued_to` alone.
    - Tests: test_flags, test_queue and test_live now write `queued_to`, `no_plot` and `no_stats`.
    - `test_a_dashed_key_is_refused_naming_its_snake_case_form` covers `queued-to` and `no-stats`.
    - test_gates_run_sweep.py and test_detached_runs.py hold no dashed key, so they are unchanged.
  - Checks:
    - test_flags, test_queue and test_live: 109 passed; test_docs and test_runs: 710 passed.
    - `grep -rn "queued-to *=" tests docs framework` finds:
      - the seam test's own dashed key (test_flags.py:110), which the plan's seam asks for;
      - runs.py:667's `--queued-to=`, a command-line option;
      - stable pages, recorded in the live doc's **Stable pages need**: errand-file, run-queue, runs-listing, and the decisions log, which is history.

## P5.4 The work-dir rewrite · XS (⏸ only if the dry run finds a change)
As [the index](../00_Index.md#the-work-dir-rewrite-g5-g6-how-every-round-does-it) describes.
- **What it rewrites:** in each work dir's `configs/**/*.toml` and every `records/*/*/*/config/*.toml`, a `[heimdall]` or `[heimdall.<command>]` key holding `-` becomes its snake_case form. Nothing else.
- **Acceptance:**
  - `forge/rewrites/01/report.txt` exists;
  - if it is non-empty, the round stops at ⏸ with the report's path, and after the developer's word the backups are written and the files rewritten;
  - `heimdall check` is clean on every errand file of each work dir.
- **Files:** none in git, as [the index's rewrite](../00_Index.md#the-work-dir-rewrite-g5-g6-how-every-round-does-it) says: `$HEIMDALL/forge/rewrites/01/`, `$HEIMDALL/forge/backups/01/`, and after the word the work-dir files the report names.
- **Check:** `heimdall check` on each errand file of both work dirs, run from each work dir, and the report's file count equals the backup tarball's (`tar tzf … | wc -l`).
- **Seam:** [the index's rewrite seam](../00_Index.md#the-work-dir-rewrite-g5-g6-how-every-round-does-it), in `$HEIMDALL/forge/scratch/01/work`, seeded with:
  - one errand file's `[heimdall.run]` holding `queued-to = 2` (the value of `tests/runner/test_flags.py:98`). The write makes it `queued_to = 2`, and nothing else in the file changes.
- **Blocked by:** P5.3.
- **Log:**
  - 2026-11-25: **nothing to rewrite.**
    - **The script.** `forge/rewrites/01/rewrite.py` has three modes: `--dry-run`, the write, and `--verify`, plus `--out` for a seam's outputs.
      - Each change is made on the parsed TOML and on the text, and the reparsed text must equal the parsed change.
      - It reads configs/**/*.toml and records/*/*/*/config/*.toml.
      - Unlike round 08's script, its dry run runs no heimdall command. A key's spelling touches no identity, and `plot --plan` once wrote into a work dir.
      - `--verify` runs `heimdall check` on each errand. It fails on a `[heimdall]` refusal and lists any other failure as not this rewrite's.
    - **The seam,** in `~/Himinbjorg/forge/scratch/01/work`, a copy of tests/fixtures/work, with configs/Demo/jets.toml seeded with `[heimdall.run] queued-to = 2`:
      - the dry run listed exactly that file, `[heimdall.run]: queued-to → queued_to`;
      - the write changed that one line, with a backup holding that one file;
      - `--verify` passed (exit 0). Eight errands failed `heimdall check` on the copy's unbuilt modules and Rivet plugins, not on `[heimdall]`;
      - `heimdall check Demo/jets` on the dashed file is refused: "a [heimdall] key is written in snake_case", "did you mean 'queued_to'?";
      - run again with no seed, the report was empty (0 bytes).
    - **The work dirs:** the dry run over the three work dirs of workdirs.toml left `report.txt` empty (0 bytes).
      - A separate scan agrees: work dirs 1, 2 and 3 have 284, 6 and 4 such files, and none has a `[heimdall]` table at all.
      - Nothing was backed up or written.
    - **`heimdall check`** was not run on the work dirs. Nothing was written, and the index's step 2 closes an empty report so.
