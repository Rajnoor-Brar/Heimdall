# Implementation issues: what the restructure rounds left open

Consolidated 2026-11-29 from rounds 01 to 11: each round's `Implementation_Issues.md`, `Postponed.md`, the held steps of its phase logs, and the index's ledger. The round folders are deleted. Their full text is in git at `b0459bc` (`git show b0459bc:.plans/implementation/<round>/<file>`).

Each entry gives what is open, why, when it is done, and its source. "Ask-first" marks an item that `docs/rules/invariants.md` holds for the developer's word. Work dirs are numbered in `~/Himinbjorg/workdirs.toml`'s order.

## Held for the developer's word

### H1 Round 04's work-dir write: `[errand] plot` → `draw`
- **What:** P6.1's dry run is done; the write is not. It changes 148 files in work dir 1 and 3 in work dir 2. All 831 changes are `plot = [sets]` → `draw = [sets]`. The report is `forge/rewrites/04/report.txt`.
- **Why held:** it writes into work dirs (ask-first). Until it is written, `heimdall check` refuses those files' `[errand] plot`.
- **Done when:** the developer's word is given, then: check `heimdall runs` for a live run in that work dir (the lesson of round 09, W5); back up; write; `--verify`; `heimdall check` is clean.
- **Source:** round 04, P6.1.

### H2 `heimdall plot RUN --plan` writes files
- **What:** `--plan` writes a record's missing plot document and recipe (`write_documents`) before `--plan` is read. Round 08's dry run wrote 42 files this way (21 `plot.toml`, 21 `report.toml`) under work dir 1's `results/`. They were kept on the developer's word.
- **Open:** should `--plan` say "would write" and write nothing? The recommendation is yes: the help says `--plan` draws nothing, and every rewrite's dry run relies on that.
- **Done when:** decided; if yes, a test that `--plan` leaves the results tree unchanged.
- **Source:** round 08, P5.1.

### H3 `plot_style.chosen` and `schema.NATIVE` contradict
- **What:** both describe a v2 file's top-level `"default"` as native and a v3 file's as not. No reader tells the two apart, and v2 is gone (round 03).
- **Open:** rewrite both docstrings for v3 only, or remove the distinction if nothing depends on it.
- **Done when:** one meaning, written once, and a test if behaviour changes.
- **Source:** round 11, P4.1.

### H4 `tests/reference/v2_configs/` is still present
- **What:** N1 approved deleting it, but the deletion was refused at the prompt. No test or code names it now (`grep -rn v2_configs tests framework`, 2026-11-29).
- **Done when:** the developer confirms; `git rm -r tests/reference/v2_configs`. Ask-first (`tests/reference/`).
- **Source:** round 03, P6.

## The work dirs' own state

Work dirs hold the developer's studies. Each item below needs a write there, so each is ask-first.

### W1 Work dir 3's conflicts
- **What:** four files had uncommitted changes when round 03's rewrite ran: the `Makefile` and three configurations. They were later written on the developer's word, but three files stay unreadable (round 03's P1 log). In round 09, one configuration of work dir 3 was restored from `forge/backups/09/workdir-3.tgz` and keeps its old non-look keys. It fails `heimdall check` before and after.
- **Done when:** the developer resolves the conflicts in their own git, then the rewrites of rounds 03, 04 and 09 are run on those files alone (`rewrite.py --files …`).

### W2 Work dir 1's files that fail `heimdall check`
- **What:**
  - 16 errand files are the study's own failures (round 03);
  - three plot documents are refused for `backend = "yoda"` and a `color` key (round 03, P3.1);
  - `legacy/common.toml` is a v2 file with `[prelim]` and `[static]`, imported by a v3 file, and it is refused (round 06, P6.2);
  - 7 comment lines name old options and are fixed by hand (round 05, P6);
  - a missing import (round 09's checks).
- **Done when:** the developer fixes or deletes them. They are not Heimdall's to change.

### W3 Work dir 1 during round 09's write
- **What:** a study was running in work dir 1 while round 09 rewrote it. Its snapshot config and plot document were rewritten under it. At its end, its code (loaded before the round) may write its plot document in the old spelling.
- **Done when:** after that run ends, `forge/rewrites/09/rewrite.py --files <its plot.toml>`, then `heimdall plot` on it.

### W4 Work dir 1's round 09 backup is partial
- **What:** the seam overwrote the backup. It was rebuilt for 408 of 415 files (`forge/backups/09/workdir-1-recovered.tgz`). The 7 not recovered are listed in `workdir-1-unrecovered.txt`.
- **Done when:** the developer accepts the 7, or restores them from the study's own git. Then the backups under `forge/backups/` can be deleted (they are disposable once satisfied).

### W5 A rewrite must check for live runs first
- **What:** round 09's write ran under a live run (W3). The rewrite scripts do not check.
- **Done when:** every future `forge/rewrites/<round>/rewrite.py` refuses to write a work dir that `heimdall runs` shows live, and the index's "work-dir rewrite" procedure says so. This goes into the next plan that has a rewrite.

## Code

### C1 A points-only run writes no baseline
- **What:** a run with `--stages points` of a numbered configuration writes no baseline (`write=stages_of(request) != {"points"}`, `session.py` and `session_queue`), so the next run is numbered 02.
- **Done when:** decided whether a points-only run should claim the number; then a test.
- **Source:** round 03's issues. Still true at `e8d4f6b`.

### C2 Steps counted for no one
- **What:** an in-process command's steps reach no bus: `library adopt`, `library verify` and `clean` show no count.
- **Done when:** each prints a count, or it is decided that they need none.
- **Source:** round 02's notes.

### C3 A rate under 1/s is printed `0/s`
- **What:** the live view rounds a slow rate to zero.
- **Done when:** a rate under 1/s is printed per minute, or with a decimal.
- **Source:** round 02's notes.

### C4 `setup --example`'s first build has no count
- **What:** it runs without a count. A total is not known before the build starts.
- **Done when:** a count, or a line naming the log to follow. New issue for `Issues.md`.
- **Source:** round 02's Postponed (the audit's 4.3).

### C5 `status.jsonl`: one file a run
- **What:** `--journal`'s `status.jsonl` is still appended run after run, and `watch --file` scans it for its last run. `run.jsonl` is already one file a run, with its window.
- **Done when:** `status.jsonl` follows `run.jsonl`, and the roughly ten tests that read it are moved. New issue for `Issues.md`.
- **Source:** round 02's Postponed.

### C6 Secondary axes in both backends
- **What:** `axes.secondary = { x = "<expr>" }`, drawn by matplotlib's `secondary_xaxis(functions=…)` and Paint's `TGaxis`.
- **Done when:** both backends draw it, with tests in both. New issue for `Issues.md`.
- **Source:** Q5.3; round 08's Postponed.

### C7 The flaky `test_the_runs_together_by_their_marks` (I-178)
- **What:** it fails now and then in the fast suite and passes in its own file. The failing line compares page documents after the mark is cleared with never-marked ones. The fast suite deselects it.
- **Done when:** the pair is rerun until it fails, the two dicts are diffed, and the cause is fixed.
- **Source:** round 08's issues; I-178.

### C8 The issues that stay open in `Issues.md`
- **I-25**, its remaining lines: `machine.py` adopt, `build_by_hand.txt`, the shell's quit, `heimdall_status`, `stash`, `forge` and `stack` (round 03's Postponed).
- **I-28:** record files with a `format = N` key (round 03's Postponed).
- **I-48**, its other lines: a scan's x must be numeric; sheets have no shared title or legend (round 08's Postponed). The heat-map line is done.
- **I-50:** the package moves, one at a time: `core/`, `stack/`, `config/`, `plan/`, `run/`, `draw/`, `session/`, `machine/`, `cli/`. The families are named for them in `docs/live/code-health.md`, and the rank check is ready (round 11's Postponed).
- **I-167:** lazy imports for short commands. **I-168:** the bar graphs are 86 % of a statistics pass. Both are throughput, not structure (round 11's Postponed).

### C9 `plot/figures/bars.py` is over 800 lines
- **What:** the one entry in `tests/runner/test_sizes.py`'s `LEFT`. It is a plugin loaded by its path, so a cut would make a second plugin file, and its tests reach its private names.
- **Done when:** I-168 reworks it, or the plugin loader takes a package.
- **Source:** round 11, P2.

## Docs

### D1 Stable pages out of date after round 08
- `plots-figures.md:122` still says a heat map is "Paint alone": both backends draw one now.
- `plots-curves.md:15` gives `colour = "kBlue+1"`, and `plots-sets.md:95` says colours may be ROOT names or numbers: a colour is `#rrggbb` or `#rrggbbaa` only now (N8).
- Checked 2026-11-29 by `grep` on `docs/stable`. The `logy` examples the round 08 notes named are already gone.
- **Done when:** each is fixed with `test_docs` green. This is crystallising, which is ordered separately (D2).

### D2 The live docs need crystallising
- **What:** each round wrote a live doc (`docs/live/`: `job-queue`, `live-view`, `scorched-earth`, `stages`, `cli-shape`, `v3-model`, `schema-walk`, `mpl-backend`, `plot-style-keys`, `plot-tree`, `vocabulary`, `code-health`). Each one's "Stable pages need" names its targets.
- **Done when:** on the developer's order, after the reviews (R1): each live doc joins its stable pages and is deleted.

## Review

### R1 Every round waits for its review (stage 4)
- **What:** rounds 01 to 11 are built and verified by their own checks. None has been reviewed by another session, as `work.md` requires.
- **Done when:** a session reviews each round's commits against its plan (at `b0459bc`) and files any finding in `Issues.md`.
