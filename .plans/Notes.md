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
  - the config forms' work-dir writes (2026-11-30): `~/Himinbjorg/forge/backups/cf02_library_rename/` (round 02's one line) and `forge/backups/cf03/workdir-{1,2}-20261130-133458.tgz` (round 03's 293 and 1 files); `forge/rewrites/cf03/` (the script, its `.bak`, its records and report), and the old code's worktree `forge/scratch/cf03-old` (`git worktree remove forge/scratch/cf03-old`).
- **256 library entries of work dir 1 fail `heimdall library verify`** (2026-11-10): no Run proves them, so their `identity.json` is the old form; each is linked only by points stale before the remake. A run of their Runs makes new entries, and `library prune` then removes the old ones.
- **A real study's config fails `heimdall check`** on a set naming a pdf that is no value of `pdf` (`[plot].sets[12].curves[1].pdf`, seen 2026-11-15 and again 2026-11-29). It is the study's file, so Heimdall does not change it.

## Facts about the developer's files (2026-11-30)

- **Both work dirs were rewritten to the points grammar** on your order (round 03, P2.7): 156 files of work dir 1 (16 configs, 139 record snapshots and their digests) and 1 of work dir 2. Names, order, identities and baselines kept, but one configuration's 48 point names (a sum names by first appearance), which you accepted. 7 files the old code already refused were left by hand (I-181, I-180).
- **Work dir 1's one `library = "only"`** is `"fill_only"` (round 02, on your order).
- **Identities moved** (round 04, on your yes): every recorded point whose Pythia card holds display settings (4,749 of work dir 1's 5,810), and every Sherpa, Herwig and MadGraph point, generates again when next run or looked up in the library. Old Runs stay drawable.

## Rounds

### Round 23, the engine, 2026-12-01: ⏸ at P2.7, the copy to compare (stage 3)
- **Where:** `~/Himinbjorg/forge/scratch/mpl-only/` (scratch, never committed). `copy/` is a copy of a real study's Run with its points; `env.sh` points every `HEIMDALL_*` root into it and names the Run as `$REL`. Source it, then any command reads the copy, never your work dir. `both.toml` is the copy's own `[plot]` with `backend = ["root", "mpl"]`, given by `--with`.
- **What was done:** drawn and measured by the old code (P0.4: `hashes.txt`, `stats_before/`), then again by this round's (P2.7, `draw_new.sh`). `compare_full.py` compares the two: all 984 mpl pages are byte-identical to P0.4's, and the three sets' `statistics.csv` are byte-identical (`statistics.json`'s numbers too). The engine against Paint's answers: 0 differences on the 492 pages and the 88 goldens (`compare.py`).
- **Times** (`times.txt`): drawing root+mpl 146 s, as before (145 s); `stats --restat` 175 s, as before (about 176 s). Paint's `--ranges-only` is gone from it (Paint took 67 s for the 492 pages' numbers, the engine 0.6 s), so the restat's time goes elsewhere; where was not measured (the 495 bar graphs are the likely part, round 26's subject).
- **To compare:** the pages under `copy/results/$REL/plots/<set>/` (`root/` beside `mpl/`, and `index.html`); each set's `summary.pdf` under `copy/results/$REL/statistics/`, and `stats_before/` for the old; `heimdall rank $REL` with `env.sh` sourced. The fixture's two changed pages (P2.2, the data page's ratio window, now Paint's) are listed in `changed.txt`, the old ones in `fixture_mpl_old/`.
- **A stable page is out of date:** `docs/stable/internals/plot-backends.md` names `framework/plot/mpl/transforms.py`, deleted in P2.2, so `test_docs::test_the_code_a_page_names_exists[stable/internals/plot-backends.md]` fails. Stable pages are yours to order changed; recommended: crystallise it at round 24, when Paint goes and the page changes anyway.
- **Round 24 waits for your word.**

### Round 21, the records, 2026-11-30 (stages 3 to 5)
- **Source:** the records audit (R1–R21, with its volume file) and I-203, I-197, I-184, as the design plan `15_records` (approved 2026-11-30, two gates). The audit, the plan and the round are in git at this entry's commit's parent: `.plans/audits/records/`, `.plans/design_plans/15_records/`, `.plans/implementation/21_records/`.
- **Commits:** `b71f6f4` to `b807da5`, 31 commits. P1 `b71f6f4`, `3415609`; P2 `d24b0ac`, `002ef90`, `55e9e04`, `f6ed6f6`, `c3b0936`, `566f796`; P3 `cdef609`, `f032a64`, `24c7924`; P4 `8fa3a62`, `36acca4`, `844aea7`, `15bf0f7`; P5 `3f1a2be`; P6 `98bab9f`, `8274ec6`, `139dd4a`, `669bc2a`; P7 `4ccfcd0`, `68ed853`; P8 `c749c2a`, `c16cd58`.
- **Built** (in `docs/live/records.md` and `event-volume.md`):
  - the Run's folder named in `points.json`, the run-started event and the registry, and `heimdall status` showing it (I-203);
  - streams that grow with points, not events: σ once a minute in the run log, the hub's backlog bounded, a repeated message said once and counted in `repeats`, heartbeats kept in the reader (V463, V464);
  - `points.json` relative to its Run, with `roots` and a portable `config_file`; every record format 3 (V465);
  - `fileio`, the one writer and reader at rank 0; `workdirs.toml` changed under a lock; readers say what they passed over; a lock for each user, old `.tmp` files pruned, the greeting resolved (V466, I-197);
  - the Recorder writing over a fresh read; `events.KINDS` checked in the suites; one encoder; a newer stream said; `status.jsonl` one file a run (V467, I-184);
  - a cut status line resynchronised and counted (`status_lines_lost`);
  - the rules written once in `records.md`; `library.INDEX_VERSION`.
- **Suites:** at `b807da5`, fast 3306 passed, 3 skipped; slow, alone, 185 passed, 1 failed, I-202 (older than this round).
- **Review:** quick, on the developer's order, by the session that planned and closed it, not a fresh one. Read: the risky diffs (the run log's throttle, the hub's keep, the repeat key and counts, the manifest's writer and reader, the Recorder's fresh read, the `_local` change). Every read of a manifest path goes through `record.manifest_path` (grep). **Verdict: no finding.** A fresh session's review of `b71f6f4..b807da5` is still possible.
- **Filed:** I-204 (`Status.hh` and App_Pythia at the next rebuild, held). I-203, I-197, I-184 done.
- **Done on your order:** `docs/stable/internals/runner.md` has `fileio.py`'s rank row, with three phrases tightened to keep it under its cap (11,995 bytes).
- **Off-plan decisions awaiting your yes** (each in its live doc's Decisions, marked "Off the plan"):
  - `repeats` keyed by level first (`event-volume.md`);
  - `shellrc` keeps its own writer; a tool's own status line passes unchecked (`events.foreign`); `house_status._local` reads a zoneless time as UTC (`records.md`).

### The config forms, rounds 01–04, 2026-11-30 (stages 3 and 5)
- **Source:** I-201, the developer's eight suggestions of 2026-11-29, as the design plan `14_config_forms` (approved 2026-11-30; in git at this entry's commit's parent, `.plans/design_plans/14_config_forms/`, the rounds beside it in `.plans/implementation/0{1..4}_*/`).
- **Commits:**
  - 01 runs and assignments: `a08c416`, `b087d4d`, `fbc04ef`, `526630a`, `f9fb6c7`, `459f69a`; log `22576cf`.
  - 02 library modes: `deb94e6`; logs `22576cf`, `ce4b7d4`.
  - 03 one grammar: `01204a3`, `af57940`, `90b6bc8`, `a5ab0c3`; logs `ce4b7d4`, `5f354d2`, `7e77a88`, `7943a27`, `af6d69e`.
  - 04 names and identity: `59c2ae7`, `19b63c5`, `49512f0`, `f71ff6c`, `624e5a2`, `795861f`, `12ac6ae`, `57c93cf`, `a451c24`, `f42c6f9`; logs `af6d69e` to `72303b9`.
- **Built** (each in its live doc):
  - a run a chain of attempts, its id the first attempt's (V447, `run-chains.md`);
  - an assignment apart from its folder (V448, `assignment.md`);
  - `library = true | false | "fill_only" | "existing_only"`, `"only"` refused naming `"fill_only"` (V449, V450, `library-modes.md`);
  - one value spec for sets, `fixed` and `--points q=`, and a quantity's bundles (V451, V452, `bundles.md`);
  - `points`, one expression, `{}` a product and `[]` a sum; `vary`, its rows and `exclude` retired, fixtures and both work dirs rewritten (V453 to V455, V462, `points-grammar.md`);
  - `[plot] only_import_used`: a Run's document keeps the looks and sets its points use (V456, `trimmed-document.md`);
  - one count tag; the serial recorded in points.json and the run-started event; a Run's folder `<prefix tags>_<folder>_<suffix tags>`, the defaults giving every fixture's folder as before, a configuration no serial names having one Run (V457 to V459, `appendixes.md`);
  - `[card] inert` (Pythia's `Init:show*`, `Next:*`, `Print:*`, `Stat:*`) out of the identity, and a prepare dir hashed as `{prepared}` or `{prepared:<tag>}`; the golden file regenerated, 192 of 193 entries moved, exactly those named before the change (V460, V461, `inert-keys.md`). I-135 done.
- **Suites:** at round 04's last commit, fast 3268 passed, 3 skipped; slow, alone, 184 passed, 1 failed, I-202 (open, older than these rounds). Each round's own counts are in its plan, in git.
- **Not reviewed:** closed on the developer's order (2026-11-30) before stage 4. A fresh session's review of `a08c416..72303b9` is still possible.
- **Filed:** I-203 (`heimdall status` names a Run by its key); lines in I-130, I-133, I-180, I-181, I-202; the wrap-up gate's Q12 rename marked superseded in the implementation index.
- **Off-plan decisions awaiting your yes** (each in its live doc, marked "Off the plan"):
  - V457: the folder's name is built in `config_model.name_of`, not `tools_point` (the import rank);
  - V462: a retired `vary` is refused by the schema's unknown-key check, whose did-you-mean is by spelling, not `points`.
- **Other calls made alone, recorded:** design P8's open question answered (App_Pythia calls `stat()` after its sidecar is read, so no `Stat:` key changes its output); round 04's name list taken at `19b63c5`, the code just before it, not the plan's `aa09b36`; P2.5's `cards.md` is no page, so `tool-contract` is named.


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
