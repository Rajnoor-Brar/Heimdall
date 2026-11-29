# Wrap-up: every open issue to built, decided, dropped or the developer's hands

Stage 2, the design plan. Source: the developer's request of 2026-11-29: "other than pushing commits, let wrap up other things, everything". Every issue in [Issues.md](../../Issues.md) and every entry of [Notes.md](../../Notes.md) is read and given a home below. **Approved 2026-11-29** by the developer in chat ("yes"), with the gate's answers below.

## What "wrapped up" can mean here

`.plans/` will not end empty. Some issues need the developer's hands, machines or files. Some wait on an event by decision: I-135 rides with the next identity change, and I-80 is blocked on the Mac. So at the end:
- each buildable issue is built and reviewed;
- each decision is a decision note, or a dropped issue with why;
- each idea is built, kept as an idea, or dropped;
- what is left is one list: the developer's hands and the waiting issues.

## Found while planning (re-checked at `157db87`)

- **I-170 has moved.** `plot._paint_batch` already reads Paint with `encoding="utf-8"` (`framework/runner/plot.py:187`). Seven files still call `text=True` without an encoding, and the cause is still unfound.
- **I-29's names have moved.** `plot.BACKENDS` is now `plot_figures.BACKENDS` (`plot_figures.py:18`), beside `report_sources.BACKENDS` (`:38`). `tools.ENV`, `plot_data.objects_of`, `raws_of` and the two `_sha` stand as written. So does `{repo}` (`recipes/build_stack.py:136`).
- **I-44's writers are fewer.** Three files hold `<!DOCTYPE`: `plot.py`, `figures/webpage.py`, `viewer.py`. The issue says five writers.
- **I-41's key is still read.** `plot_points` is read by `session.py:257` and named in four of `plot_checks.py`'s messages.
- **I-139 and I-154 stand:**
  - I-139: `house_status._states` is read from `cli_runs.py:295,313`, and `complete.NAMES` is rewritten at `:103`.
  - I-154: `rankcmd.runs_of`'s `good` takes every finite loss (`rankcmd.py:205`).
- **I-59 stands.** `doctor.support_file()` writes into the checkout's `recipes/support/`, which holds one row.
- **I-58 stands.** `~/Himinbjorg/apps/` has no `.source`.
- **None of the tools I-13, I-76 and I-77 need is in the base:** ruff, mypy, pytest-xdist and jsonschema. The base's Python is pixi's (`~/Himinbjorg/base/.pixi/envs/default`), and its packages come from `recipes/settings.toml`'s `python_packages`. Adding a package there re-solves the base, which is live state.
- **I-88's physics comparison is in part done.** I-79's measurement shows the conda base's stack gives the same physics, as far as 5000 events can tell. Its other parts remain: a tracked multi-platform lock, a bootstrap for Python < 3.11, and the GL viewers.

## The program: one round at a time, in the index's order

Each round is a stage-3 folder `.plans/implementation/<NN_slug>/`. It is written at the round's pickup, decision-complete from this gate's answers, and reviewed by another session before its close. Sizes are rough.

| Round | Issues | Size | Ask-first inside |
|---|---|---|---|
| 13 safety net | I-186 (first: a cancelled job runs), I-164, I-170, I-178, I-129, I-77, I-124, I-183, I-196, I-198, I-199, I-13, I-76 | L | dev tools (Q5) |
| 14 retirements and nits | I-25, I-29, I-30, I-68, I-41, I-139, I-172, I-191, I-193, I-194, I-200 (but Paint's), I-130's note, I-150 | M | work dir 2's card (Q15: yes) |
| 15 session and CLI | I-187, I-188, I-189, I-190, I-197, I-132, I-184, I-166, I-167, I-160, I-141, I-142, I-105's wording, I-177 | M | none |
| 16 ranking | I-192, I-154, I-156, I-155, I-159, I-169, I-136's notes | M | none |
| 17 plot model | I-195, I-200's Paint parts, I-44, I-133, I-162, I-185, I-168 | L | Paint rebuild for I-162 and I-185 (plot-only, safe by the invariants) |
| 18 packages | I-50, I-51, I-52 | L | none |
| 19 stack | I-55, I-56, I-58, I-59, I-60, I-61, I-62, I-65, I-57, I-63, I-66, I-88's lock and bootstrap | XL, split at pickup | the downloads move (Q7), MadGraph's interface (Q8), digests (Q6) |
| 20 roots | I-75, I-86 (with the fake runtime) | M | none |

I-138's sweeps went to the reviews (Q3). The reviews of rounds 01–12 ran on 2026-11-29 (I-179); their findings are I-186–I-200 and lines in I-25, I-148, I-166, I-183, and their verdicts are in git (`.plans/design_plans/13_wrap_up/reviews/`, the commit before its deletion).

## The developer's hands (no round does these)

- **By hand in terminals:**
  - I-07: detach, watch and ssh, and `--resume-queue` after a real reboot;
  - I-131: TAB completion on the lab PC and the cluster;
  - I-88: ROOT's and Geant4's GL viewers, opened once.
- **Their machines:**
  - I-82: the Mac;
  - I-85: a real Apptainer image, which downloads a base image and builds the stack inside;
  - I-87: a real Slurm.
- **Their files:**
  - I-180, I-181, I-182: work dirs 1 and 2;
  - Notes' list of scratch and backups to delete, about 7 GB.

## Waiting, by decision

- I-135 hashes `{prepared}` as a token with the next identity change.
- I-80 is blocked on I-82.
- I-95 and I-96 change the identity, so they stay ideas.
- I-103 and I-104 are physics set-ups the developer chooses.

## Gate

Asked and answered 2026-11-29. Every answer took the recommendation.

| Q | Asked | Answer |
|---|---|---|
| Q1 | ideas | build I-141, I-142, I-105's `--plan` wording, I-177 in round 15; drop I-175, I-176; the other 18 stay ideas |
| Q2 | reviews | a fresh session the developer starts, from a brief in the round's folder: rounds 01–11 (I-179) and 12 first, then each new round |
| Q3 | I-138's sweeps | folded into the reviews: each runs the dead, duplicate and structure sweeps over its round's files; I-138 closes with them |
| Q4 | order | the index's, rounds 13 to 20, with the reviews of 01–12 before round 13 |
| Q5 | dev tools | a separate venv on the base's Python at `~/Himinbjorg/devtools/`, its files and sizes named before fetching; the base and its lock untouched |
| Q6 | digests | versioned: an old-version stamp reads as current, so nothing rebuilds until rebuilt for another reason |
| Q7 | downloads | both: `forge/downloads/` renamed to `~/Himinbjorg/downloads/` (the old place read for a release); Geant4's data through the downloader from the files on disk |
| Q8 | MadGraph | I-66 in round 19, its download named first, built detached and light |
| Q9 | scoring | I-136's rules all accepted as decision notes; `area` kept |
| Q10 | reference | a cell's reference is its object's path plus its file's sha256, a column of a format-4 table; the label rule kept for older tables |
| Q11 | thresholds | "bad" is the 95th percentile of a metric for a true curve under its own errors, by toys; the target in the registry's `why` |
| Q12 | merges | the `merge` post tool retired, `plotmerge` → `bundle`, the `merged` figure a set; old names refused with the new one in the hint |
| Q13 | `only`'s log | kept in `records/<A>/<E>/<R>/` as built; a decision note in round 14 |
| Q14 | bar formats | both kept; parallel bar graphs, one figure a layout, fonts once; PNGs byte for byte |
| Q15 | work dir 2 | yes, in round 14: the card backed up, its `= 0` line deleted, every configuration `--plan`ned |
| Q16 | Notes | the six round records leave in round 13's first commit; the facts stay |
| Q17 | compares (review D) | once a job: a queued sweep's last member draws it; `plot-stage.md:50` corrected (I-189) |
| Q18 | V436's wait (review E) | kept: a twin waits for its entry's lock, whoever holds it; V436 rewritten to say so (the note had said another session's was not waited for) |
| Q19 | `cluster --plan` (review A) | writes nothing; prints each script and the sbatch lines (I-187) |
| Q20 | an old `tag` file (review A) | refused when read, and `tag` as a label key, naming the file; no work dir holds one (I-194) |

**The second gate's assumptions** (from the reviews; correct any): a queue lock per user (I-197); below a row's width the live view drops the bar, then the rate, and never wraps (I-190); a style bound has one source both backends and `check` read (I-195); the free-space floor is a `machine.toml` key, default 1 GB (I-198); I-186 builds first in round 13.

## Assumptions (correct any)

1. Nothing is pushed.
2. Nothing in the program rebuilds App_Pythia, App_yd2rt, a module program or a Rivet plugin, or changes what an identity or seed hashes. Paint may be rebuilt in round 17.
3. `tests/reference/` is unchanged.
4. No work dir is written, except work dir 2's card (Q15).
5. Each round runs in its own session or sessions, with implementation autonomy for that round. Each stops at its end for its review, and its close follows the review.
6. A stale claim in an issue is corrected in the issue's text at its round, as in the list above.
7. Builds and suites go light (`taskset -c 0-5 nice -n 10`); a long build starts detached.

## Decision log

| Decision | Chosen | Why |
|---|---|---|

## Always / Never

- **Always:** the index's order; one round at a time; each round's live doc in its commits; a test that fails on the old code first.
- **Never:** push; rebuild a binary in an identity; change identity or seed hashing; write a work dir unasked; rewrite Himinbjorg's live state without a backup and a yes.

## Progress

| Round | Status |
|---|---|
| gate | answered 2026-11-29 |
| approval | 2026-11-29 |
| reviews of 01–12 | done 2026-11-29: all five not sound; filed as I-186–I-200 |
| round 13 | written ([13_safety_net](../../implementation/13_safety_net/00_Plan.md)); not started |
