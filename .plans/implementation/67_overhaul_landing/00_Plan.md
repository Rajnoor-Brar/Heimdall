# Round 67 · The landing (design 31, round 7)

Stage 3. It starts after round 66's review and the merge (round 66's Q0 a), and puts the overhaul where the work is: the work dir's Runs rewritten, both clusters on the new tree, the docs true, the overhaul's scaffolding gone. Its decisions are answered already (round 61's L4, L5, L8, L9 (a); round 66's Q3 a, Q5 a); what they left is § The gate.

**Status: written 2026-12-22 as far as it can be, while round 66 runs. Nothing built.** What waits carries **⧗** and the step it waits for; the pickup fills each before anything runs.

Phase files: [P1 the work dir](P1_workdir.md) · [P2 the clusters](P2_clusters.md) · [P3 the stable docs](P3_docs.md) · [P4 clean-up and close](P4_close.md).

## The gate

**Answered 2026-12-22:** Q1 (a) · Q2 the session commits · Q3 a zip on the removable drive · Q4 (a), the archives moved to the removable drive · Q5 (a).

- **Q1 · When the work dir is rewritten.** From the merge on, `main` refuses each old Run and each errand file holding `parallelism`, so the work dir is not usable until P1 ends.
  - (a) **Recommended.** P1 follows the merge at once, in one sitting, when no Run is live; the dry run on a fresh copy is done the day before.
  - (b) Later, at your time; until then a worktree at `heimdall-2-final` serves the work dir.
- **Q2 · The work dir's own git.** Answered: neither; **the session commits.** Your edits of the moment are committed first, by path, so the script's changes make a commit of their own. Not pushed. The script changes about 20 tracked errand files there, some already holding edits of yours not committed.
  - (a) **Recommended.** The changes stay uncommitted, each file backed up, the diff shown; you commit them with your own.
  - (b) A file with no edit of yours is committed there by itself; the others stay.
- **Q3 · The backups.** Answered: **a zip on your removable drive.** Links stored as links (`zip -y`), as exFAT holds none; tested by unpacking it here and comparing checksums; only then is the copy here removed, at P4. One of everything the script moves or changes, beside the work dir.
  - (a) **Recommended.** Kept until you say, listed in Notes with their size.
  - (b) Deleted at P4, once every Run verifies.
- **Q4 · Archives made before the merge.** Answered: (a), kept on the removable drive, moved there with their checksums compared. They hold old Runs, and `reinstate` brings them back as they were.
  - (a) **Recommended.** Left as they are, their checksums with them. The script is proven on one reinstated in scratch, and `reinstate` says when what it brought back needs it.
  - (b) Each is unpacked, rewritten and packed again.
- **Q5 · The crystallise's commits.** 82 of the 112 stable pages drifted at round 65's end. `docs/rules/work.md` asks for one commit.
  - (a) **Recommended.** A commit a folder (P3's parts), the live docs deleted in the last; the rule changed to allow it.
  - (b) One commit.

**Assumptions** (correct any):
- A1. One work dir of this PC is rewritten. The other real one is left out, on your word (2026-12-22); it holds no Run. Scratch entries of the registry are not work dirs.
- A2. Pythia 8.319 and Rivet 4.1.5 are not built (your word, 2026-12-22): listed in the recipes, the defaults as they are.
- A3. No Run is fetched from a cluster or pushed to one between P1 and that cluster's own rewrite: the two sides would hold two forms.
- A4. `hpc` before `param`, each only after the one before verifies: this PC is the easiest to put right.
- A5. Nothing is drawn or measured by this round in a work dir. Your first drawing of each study measures its statistics again once (V687).

## What was found (2026-12-22, read-only)

- **F1.** The work dir's Runs are all of the old form, almost every point a link into the library inside its records. Two assignments were archived that day on your order, so P1 counts again. The disk had 58 GB free; the records are about 1 GB.
- **F2.** 21 of its errand files hold `parallelism`; its git tree has uncommitted changes.
- **F3.** The merge rebuilds no app by itself: no C++ source differs between `main` and `overhaul`, and the build's rules only moved. `make -n all` lists one app to build on `main` as it is, so `make all` and `make test` are not run in this round.
- **F4.** `hpc`: its checkout at `273667c9` with three untracked items (round 66's Q3), Slurm 23.11.1, 3.0 TB free. `param`: `lab.sif` with the checkout bound over it, Slurm 20.11.8. Their work dirs are not read yet.
- **F5.** The stable pages to rewrite, by folder: guide 24, internals 25, tools 14, setup 10, examples 6, start 3.

## The steps

| Phase | Steps | Size | Blocked by |
|---|---|---|---|
| P0 | pickup: ⧗ filled; round 66's review defects | ⧗ the review | the merge |
| P1 | P1a the dry run on a copy · P1b the real one · P1c the checks | S, S, S | P0 |
| P2 | P2a `hpc` pulled and installed · P2b its work dirs · P2c `param` | M, S, M | P1c |
| P3 | P3a–P3f the stable pages, by folder · P3g decisions, live docs, `CRYSTAL.toml` | M each, S | P0 (P1 and P2 not needed) |
| P4 | P4a clean-up · P4b close | S, S | P1–P3 |

P3 writes only docs, so it may run in a session of its own beside P2.

## Stops

- P1b, P2a, P2b and P2c each start on your word: they write to your work dirs and to the clusters.
- A Run that does not verify, an app's or a point's identity that moves, a base solve that does more than add packages or downloads past 400 MB (L4 a), a changed host key: stop, with the output. Nothing is repaired by hand.

## Always, never

- **Always:** dry run first; a backup before a write; no live Run and an empty `squeue` first; go light.
- **Never:** a rebuild of an app, a module or the stack; a link followed into the library; a work dir's name in git; `git clean`.

## Decisions

| Id | Decision | Why |
|---|---|---|
| RD1 | The way back is written per phase and tried in P1a | a rewrite that cannot be undone is not run on the original |
| RD2 | App and library hashes are taken before and after | the one proof that nothing will rerun |
| RD3 | The clean-up waits for both clusters | the worktree and `venv3` are the fallback until then |

## Fog

- ⧗ Round 66's review: its defects, and any that change P1 or P2.
- ⧗ The forms P12a's dry runs refuse, if any.
- ⧗ Each cluster's work dirs, their Runs and free space: read at P0 from its registry, over `ssh`, read-only.

## Progress

- 2026-12-21: outlined with round 66's plan.
- 2026-12-22: the errand files' `parallelism` added (I-300). Written in full but for what waits on round 66; Q1–Q5 asked and answered.
- 2026-12-22, the developer at round 66's end: the Run that the rewrite leaves until `--accept` names it is left out. A "more or less clean slate" was meant; trouble with the library or an existing Run is "no big deal". The pickup proposes from this what P1 may drop, and whether a Run that does not verify is left out instead of stopping the round (§ Stops stands until then).
