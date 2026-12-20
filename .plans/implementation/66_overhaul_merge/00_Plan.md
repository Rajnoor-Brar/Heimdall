# Round 66 · Migration, the drills on `hpc`, and the merge (design 31, round 6) · outline

Stage 3, from [design 31](../../design_plans/31_overhaul/00_Plan.md) ([07](../../design_plans/31_overhaul/07_Phases.md) P12, P13) and round 61's L3–L9, round 64's Q6 and round 65's Q2. **An outline:** its steps are named and ordered, their decisions answered; each step's acceptance, checks and files are written at the pickup, against round 65's end, because they depend on what rounds 64 and 65 build (the fog below).

**Status: outlined 2026-12-20 (the developer's word: 65 planned in full, 66 outlined). Nothing built.** Its full plan is written after round 65's review and close, then runs on the developer's order.

## Answered already

From round 61's gate (2026-12-19), each (a), and since:
- **L3** · the drills: `overhaul` pushed to `origin` as a branch, `venv3` made on `hpc` (about 70 MB), the partition your `[slurm]` names, two nodes, about ten jobs of at most 8 cores and 30 minutes. **Round 64's Q6 (your word, 2026-12-20):** they are the whole port's last phase, so here, on the finished tree.
- **L4** · the base, on each machine: design 07's dry solve on this PC; if the lock only gains packages (no app's hash moves) and the download is at most 400 MB, `base/pixi.toml` and `pixi.lock` backed up, installed, and the list committed to `main`; otherwise stop with the diff. `hpc`'s base the same, by the session that pulls the merge there. **Round 65's Q2 (if (a)):** this install removes `bin/heimdall`'s `venv3` lines.
- **L5** · old Runs: the rewrite script dry on a copy of each work dir in this PC's registry, then for real on each original, each backed up first, refusing one with a live run; on `hpc` the same at its pull.
- **L6** · the merge: once the review is clean and both suites pass at the merge commit, `overhaul` merged into `main`, the merge's first parent tagged `heimdall-2-final`, `main` and the tag pushed.
- **L7** · the image on `param`: a venv like `venv3` on `param`'s filesystem over the image's Python, on the image's path at run time; the image not rebuilt. Checked at the pickup: how the image finds Heimdall's code; if it holds a copy of its own, this comes back as a question.
- **L8** · crystallising: after the merge, the overhaul's live docs into the stable pages.
- **L9** · clean-up: after the merge and both machines' installs, the worktree removed, `~/Himinbjorg/venv3` and `forge/scratch/v3/` deleted, the branch `overhaul` deleted here and on `origin`.

**Assumption** (correct it): A31. The drills run before the review and the merge, so the merge rests on them; the work dirs' rewrite (L5), `hpc`'s base install, the crystallise and the clean-up follow the merge.

## The steps, in order

| Step | What | From |
|---|---|---|
| P0a | round 65's review defects | the pickup |
| P0b | a name clash names its cause: the quantity, its values and their shared tag, then a count and one example ([I-289](../../Issues.md), the developer's word, 2026-12-20); a message only, the golden unmoved | I-289 |
| P12a | `forge/rewrites/records_v3.py`: every old Run of a copied work dir mapped, every moved `identity.json` equal to a replan's; `--dry-run --verify all` | 07 P12a |
| P12b | the live docs: every page `docs --drift` lists (round 65's P10e2 list) rewritten or removed; `docs/MAP.md` regenerated; `--drift` empty | 07 P12b |
| P12c | G25's plan (the registry and the local queue) as its own design plan, not built | 07 P12c, round 65's Q4 |
| P12d | the base on this PC (L4), and the image's venv on `param` (L7) | L4, L7 |
| P7d2 | the drills on `hpc` (L3): `ssh hpc` answers, `overhaul` pushed as a branch, `venv3` there, `forge/drills/run.sh hpc`, every drill passing; ⏸ if `hpc` does not answer | round 64's P7d2, Q6 |
| ⏸ P13 | the review (another session), then on your word the merge, the tag and the push (L6) | 07 P13 |
| After | L5 the work dirs' rewrite; `hpc`'s pull and base install; L8 the crystallise; L9 the clean-up | L5, L8, L9 |

## Fog, written at the pickup

- P12a: the old record forms the script reads (every format version in your work dirs, read from copies) and the new forms after rounds 64–65; the replan check's cost on a work dir's size.
- P12b: the drift list, known only after round 65's switch.
- P12d: whether the lock only gains packages (a dry solve then); the image's way to Heimdall's code (L7).
- P7d2: `hpc`'s reachability and its Slurm's version then; the drills' script as round 64 built it.
- After the merge: the order of the two machines' pulls and installs, and the registry's entries during the rewrite.

## Progress

- 2026-12-20: outlined beside rounds 64 and 65.
- 2026-12-20: I-289 added as P0b (the developer's word: "put it in agenda for 66").
