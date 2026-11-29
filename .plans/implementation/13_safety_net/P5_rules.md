# P5: the suites named; the rewrite rules; the flaky test (I-164, I-183, I-178)

`docs/rules/work.md` is a rules page, edited in place. `docs/stable/internals/testing.md` is stable, so its change goes in a live doc: `docs/live/suites.md` (`affects: testing`, `issue: I-164`).

## P5.1 The suites by their commands (XS)
- **Acceptance:** `work.md`'s implementation round's end and its review name the suites by their commands:
  - **fast:** `python -m pytest -q -m 'not slow'` from the repo's root, which holds `tests/integration`'s unmarked tests through `pytest.ini`'s `testpaths`, about 22 min;
  - **slow:** `python -m pytest -q -m slow`, alone, about 50 min;
  - each with the stack loaded, under `taskset -c 0-5 nice -n 10`, after `pgrep -af pytest` is empty.

  `docs/live/suites.md` says the same for `testing.md`.
- **Files:** `docs/rules/work.md`, `docs/live/suites.md`.
- **Check:** `heimdall build --framework docs && python -m pytest -q tests/runner/test_docs.py`.
- **Blocked by:** P0.
- **Log:**
  - 2026-11-29, **blocked**: never failed in 5 alone + 5 joint runs (`scratchpad/hunt.sh`): alone 65 passed ×5; joint 3040 passed ×5, run 1's one failure being this round's stale `docs/MAP.md`. Nothing to bisect. The runs and what stays open are in `Implementation_Issues.md`; I-178 stays.
  - 2026-11-29, `7c8b36a`: `docs/rules/work.md` gains `## The suites`, each by its command, and stage 3's exit and stage 4 name them; live doc `docs/live/suites.md`. One commit with P5.2: both are paragraphs of the same page and the same live doc. Check: `tests/runner/test_docs.py`, 595 passed.

## P5.2 A work dir's rewrite, by rule (XS)
- **Acceptance:** `work.md` gains a section "Rewriting a work dir" holding I-183's rules and the reviews' findings. A rewrite script:
  - reads `heimdall runs` first, and refuses a work dir with a live run in it;
  - refuses a file no TOML parser reads, such as merge-conflict markers;
  - rewrites keys, not prose inside a string;
  - backs up whatever it writes, `--files` too;
  - lets no later dry run overwrite an earlier one's record: a record is named by its time, and `--verify` takes the record named;
  - keeps a seam's paths apart from a real backup's;
  - calls no command whose `--plan` writes (I-187's list, until it is fixed).

  The scripts under `forge/rewrites/` are not changed: they are history, and `forge/` is not the repo's.
- **Files:** `docs/rules/work.md`.
- **Check:** `python -m pytest -q tests/runner/test_docs.py`.
- **Blocked by:** P0.
- **Log:**
  - 2026-11-29, `7c8b36a` (with P5.1): `## Rewriting a work dir` in `docs/rules/work.md`, the rules a rewrite follows. Check as P5.1's.

## P5.3 The test that fails among others (M, may end blocked)
- **Acceptance:** `test_the_runs_together_by_their_marks` (`tests/integration/test_plot_stage.py:1013`) passes in the fast suite from the root, and no command deselects it.
- **Method:**
  1. Run `python -m pytest -q tests/integration/test_plot_stage.py` alone, then `tests/runner tests/integration/test_plot_stage.py -m 'not slow'`, up to 5 times each, until it fails.
  2. Bisect the files before it: halve `tests/runner`'s list each time.
  3. Diff the two dicts it compares at the failure: add a temporary print in a scratch copy, never the checkout.
  4. Fix the leaking state at its cause, the earlier test's. Never by resetting it in this test.
- **If it never fails** in 5 + 5 runs, or the cause is not found within the step: the step is `blocked`. Its `Implementation_Issues.md` entry has the runs, the bisection so far and the two dicts. I-178 stays.
- **Files:** found by the method.
- **Check:** `python -m pytest -q tests/runner tests/integration/test_plot_stage.py -m 'not slow'`, passing twice in a row.
- **Blocked by:** P0.
- **Log:**
