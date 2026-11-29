# Notes

What the developer has still to read and is not a task. Rules: [work](../docs/rules/work.md) (the pipeline's stage 5). Tasks are in [Issues.md](Issues.md).

An entry leaves when the developer has read it: a decision accepted is already in `docs/stable/design/decisions/`, and one rejected becomes an issue. Every off-plan decision up to the restructure rounds was accepted on 2026-11-29.

## Facts about the developer's files (2026-11-29)

- **`~/Himinbjorg/workdirs.toml` lists two work dirs.** A third, a folder in another session's `/tmp` scratchpad, was forgotten on 2026-11-29 (`heimdall recognise --forget`, G7); the file before is `workdirs.toml.bak-20261129` beside it. Work dirs are numbered in this file's order, so the one round 03 called work dir 3 is work dir 2 now (I-180).
- **Work dir 1 has 56 uncommitted changes and an untracked assignment folder**, the developer's own work in progress; round 04's write (2026-11-29) went on top of them, each file backed up first. Its files that fail `heimdall check` are the study's own (I-181).
- **Yours to delete, when satisfied:**
  - `forge/backups/04/workdir-1.tgz` (round 04's write) and `forge/rewrites/04/` (its report, `report-round04.txt`, `verify.txt`); `forge/rewrites/03/` and `09/` keep only `rewrite.py`, for I-180;
  - `~/Himinbjorg/forge/scratch/`: `stats-profile/` (783 MB, I-168's, until it is done), a real study's tars (452 MB) and small ones (`05a/`, `05b/` and `grand-ranking/` deleted 2026-11-29 when the disk filled);
  - `~/heimdall-baselines/` (4.3 GB: `pre-adopt-*`, `pre-remake-20261110`, `pre-sync-20261111`, `pre-restructure`);
  - the canonical cards' remake left `.format1` copies in work dir 1.
- **256 library entries of work dir 1 fail `heimdall library verify`** (2026-11-10): no Run proves them, so their `identity.json` is the old form; each is linked only by points stale before the remake. A run of their Runs makes new entries, and `library prune` then removes the old ones.
- **A real study's config fails `heimdall check`** on a set naming a pdf that is no value of `pdf` (`[plot].sets[12].curves[1].pdf`, seen 2026-11-15 and again 2026-11-29). It is the study's file, so Heimdall does not change it.

## Rounds

### Round 13, the safety net, 2026-11-29 to 30 (stages 3 to 5)
- **Source:** the wrap-up plan's round 13: I-186, I-164, I-170, I-178, I-129, I-77, I-124, I-183, I-196, I-198, I-199, I-13, I-76, and Q16.
- **Commits:** P0 `2f1f1f4`; P1 `d5c3cec`, `6aebafa`; P2 `eee3634`, `df0723b`, `0277753`, `69ba9c4`; P3 `69e5d3e`, `dca0dac`, `3bd77d5`, `b26b0c1`; P4 `2f56de5`, `9b17e9f`, `7fffe80`, `884597d`; P5 `7c8b36a`; P6 `82e4af7`, `85bc4fe`, `a593c8a`, `87b1077`, `cec6d2d`, `521e0d6`; P7 `722eda2`, `fa8277c`; logs `689bcc9`, `1005499`, `aa09b36`.
- **Built:**
  - one guarded queue-ask writer, `jobqueue.ask`, so a pending ask is never replaced and a cancelled job no longer runs (V441, `docs/live/queue-asks.md`);
  - a full disk said in one line, a `[disk] free_gb` floor, and a set's files, the across document and the cluster scripts written whole (V442 to V444, `disk.md`);
  - a hub's greeting names its registry, so tests see only their own runs; every subprocess read names UTF-8, checked by AST; the shell tests run on a conda root (V445, `test-scope.md`);
  - pins for an identity's hex, a seed, `wait_turn`'s two exits, the compare test's real types, `scan_value`, `projection-y` and the sheet's refusals;
  - `work.md` names the suites by their commands and the work-dir rewrite rules (`suites.md`);
  - the dev venv `~/Himinbjorg/devtools` (ruff, mypy, pytest-xdist, jsonschema), `pyproject.toml` enforcing ruff's `E9` and `F`, mypy on `runs.py`, `record.py`, `identity.py`, and `make check` (V446, `static-checks.md`);
  - a scratch root for each xdist worker (`suites.md`).
- **Blocked:** P5.3, I-178 never failed in 10 runs (it stays open).
- **Review:** on the developer's order, by the session that implemented it (2026-11-30, at `aa09b36`), not a fresh one. Every code diff was read, riskiest first. Fast suite from the root: 3184 passed, 3 skipped (6 min 53 s). Slow suite, alone: 182 passed, 1 failed (17 min 23 s): `test_p_at_a_live_drawing_pauses_nothing_and_says_so`, which also fails at the round's base, `85ce241` (I-202). Only the suites' own runs were on the machine.
  - Probed: the floor, the full-disk line and `[disk]`'s refusals against a scratch `machine.toml`; ruff and mypy pass; the ruff fixes change no behaviour (renamed loop names shadow nothing); the AST check finds no `from subprocess import`.
  - `-n 4`, four runs: three passed (2978 passed, 2 skipped), one had 3 failures (I-76 stays open).
- **Verdict: not sound,** one medium and two low. Medium: `-n 4` is not yet reliable (I-76). Low: a greeting's registry is written unresolved (a line in I-197); `recipes/devtools.txt` pins the four tools, not their dependencies (a line in I-88).
- **Off-plan decisions awaiting your yes:** each is in its live doc's Decisions, marked "Off the plan": `queue-asks.md`, `disk.md`, `test-scope.md`, `static-checks.md`.

### The reviews of rounds 01–12, 2026-11-29 (stage 4)
- **Source:** I-179, and I-138's sweeps folded in (the wrap-up's Q2, Q3). Five sessions that implemented none of the rounds, from the briefs of the wrap-up plan (in git at round 13's close's parent, `.plans/design_plans/13_wrap_up/00_Plan.md`); briefs and verdicts in git at this entry's commit's parent (`.plans/design_plans/13_wrap_up/reviews/`).
- **Suites** (review A, at `8e43556`, each alone): fast 2908 passed, 11 skipped; `tests/integration -m 'not slow'` 206 passed; slow 182 passed. A user's sweep in a real study's work dir ran meanwhile (load 45–52).
- **Held:** no identity or seed moved over rounds 06–11 (193 fixture points, the seed forms too); round 11's cuts are moves (AST, and 111 drawn files byte for byte old against new); the figure classes keep every single-fault rule; every look key is drawn by both backends; a late watcher's snapshot equals an early one's; the queue keeps its order under four asks at once; the legacy gate catches a 5 % shift.
- **Verdicts, all not sound:** A (03, 05, 10) four medium, five low; B (06, 07) two medium, one low; C (08, 09) one medium, four low; D (11, 04) one medium, five low; E (01, 02, 12) one high, one medium, four low. Filed as I-186–I-200 and lines in I-25, I-148, I-166, I-183. The high one: a `--priority` ask overwrote a pending cancel, and the cancelled job ran (I-186).
- **Settled at the close:** I-25's `[file].master` is live (the text was wrong); V436 rewritten to the code, on the developer's word (Q18); compares once a job, `cluster --plan` writes nothing, an old `tag` file refused (Q17, Q19, Q20).

The earlier rounds' records (round 12, the restructure rounds, the Prompt audit's rounds, Grand Ranking, canonical cards, round 1) are in git: `git show 85ce241:.plans/Notes.md`.
