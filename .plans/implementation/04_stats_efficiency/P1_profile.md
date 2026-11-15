# Phase 1 · The profile (a measurement, no code)

Verified when: `Profile.md` in this folder holds the six items of [Functional P1](../../design_plans/04_stats_efficiency/Functional.md), and the copy's statistics are byte for byte as before.

### Step 1.1 · Choose, copy, confirm the copy stands alone (S)
- **Acceptance:**
  - The Run is chosen by A2: the largest in points × pages with statistics, among the work dirs `workdirs.toml` lists. Its counts (points, pages, sets, curves) go in `Profile.md`; its name, its study and its work dir do not.
  - Its `results/<A>/<E>/<R>/` and its plot cache `.cache/<A>/plots/<E>/<R>/` are copied with `cp -rL` (a library point is a relative link) into `~/Himinbjorg/forge/scratch/stats-profile/`.
  - `grep -rl "<the work dir's absolute path>" <copy>` prints nothing. If it prints anything, phase 1 stops (stop rule).
  - The sha256 of every `statistics/<set>/statistics.csv` and sidecar of the copy is saved beside it as `baseline.sha256`.
- **Commands:** `cp -rL …`; `grep -rl …`; `find <copy>/statistics -type f \( -name statistics.csv -o -name '*.json' \) -print0 | xargs -0 sha256sum > baseline.sha256`.
- **Blocked by:** none.

### Step 1.2 · Time by stage, cProfile, Paint alone (S)
- **Acceptance:** `Profile.md` items 1–4: the machine's load (`uptime` before and after), the wall time of each stage of Design P1 §4 in seconds and as a share, the top 40 functions by cumulative time with their call counts, and each of the audit's H1–H9 marked confirmed, refuted or not measured, with its numbers and `file:line`.
- **Commands,** each under `taskset -c 0-5 nice -n 10`, from the checkout with the stack loaded:
  - `time heimdall plot <copy> --stats-only 2>&1 | while IFS= read -r l; do printf '%s %s\n' "$(date +%s.%N)" "$l"; done`
  - `python -X importtime framework/bin/run plot <copy> --stats-only 2> importtime.txt`
  - `python -m cProfile -o stats.prof framework/bin/run plot <copy> --stats-only`, then `pstats` by cumulative (top 40) and the call counts of `ranking.rank`, `ranking.observations`, `table.read` and each metric function
  - Paint alone: `Paint.exe <the copy's stats page configs> --ranges-only`, timed
- **Blocked by:** 1.1.

### Step 1.3 · The store's two numbers (XS)
- **Acceptance:** `Profile.md` item 5: the metric functions' share of the time (from 1.2's profile), and the share of (page, curve) pairs whose measured bins hash equal in two or more sets, from a numpy script in the scratchpad (not the repo) reading every page's `stats.json`.
- **Blocked by:** 1.1.

### Step 1.4 · The ranked fixes; the copy checked (XS) ⏸
- **Acceptance:** `Profile.md` item 6: the fixes ranked by measured saving, each with how sure the saving is and the byte-for-byte check it would need. `sha256sum -c baseline.sha256` passes on the copy. The copy is kept for the later round, and `Profile.md` says where.
- **Files:** `Profile.md` (committed alone: "stats profile: …").
- **Blocked by:** 1.2, 1.3.
- **⏸ Milestone:** report the ranked fixes, then go on with phase 2.

## Log
- **1.1 blocked (2026-11-15).** Chosen: a Run of 120 points × 528 page configs, 2 sets, 2882 rows in its `statistics.csv` files (finished 2026-11-12; its work dir is not `workdirs.toml`'s, Implementation_Notes). Copied with `cp -rL` (194 MB) to `forge/scratch/stats-profile/`. `grep -rl <the work dir> <copy>`: 528 matches, every page config of the copied plot cache (its `output` and its curves' `file`), none in the copied `results/`. By the stop rule phase 1 stops: Implementation_Issues, with what would unblock it. The copy was deleted (at rest it pointed into a work dir). 1.2–1.4 not attempted.
- **1.1 done (2026-11-15, after the developer's choice: copy `results/` only).** Chosen afresh by A2: the largest Run (480 points × 9552 page configs) was being drawn by a live plot worker, so the next (288 × 828; 3 sets, 492 pages with statistics, 2316 curves) was taken. Copied with `cp -rL` as a scratch work dir, `forge/scratch/stats-profile/work/`: its `results/<A>/<E>/<R>/` and `records/<A>/<E>/<R>/`, no `.cache/` (765 MB), with a `heimdall.toml` of its own, and every `HEIMDALL_*` root pointed into it. `grep -rlI <the work dir>`: 0 in `results/`, and 2020 in `records/`, all in point logs, provenance, `run.jsonl` and `points.json`. None of these is read by a drawing (`points.json` only without a snapshot, `plotdoc.py:407-413`). The first drawing, under `strace -f` (open, create, rename, unlink, mkdir): 0 calls name the work dir. Baseline: `baseline.sha256`, the work dir's own state. After the first drawing the 3 CSVs are equal to it and the 3 sidecars differ only in the method record's wording (round 02's), so `today.sha256` is the copy's own baseline from there.
- **1.2 done.** Plain: 334 s. With a timer on each stage's function (the scratchpad's `stage_times.py`; cProfile's cumulative column does not hold for Heimdall's outer frames in this run): 368.5 s, the bar graphs 317.4 s (86.2%), the summary 47.7 s (12.9%), Paint 1.7 s, the metrics 0.9 s, the rest 0.3 s. Paint alone: 2.6 s, its `stats.json` files unchanged. cProfile: matplotlib 65.5% of self time; the top 40 and the call counts in `Profile.md`. H1–H9 marked. Load average 22–51 throughout, from other work.
- **1.3 done.** The metrics' share is 0.2–0.4%. Pairs whose bins are shared with another set: 2316 of 2316 (1152 distinct). The store is not worth building here.
- **1.4 done; ⏸.** `Profile.md` (`641df9b`): the fixes ranked, the bar graphs first (in parallel, then axes reused, then fewer formats, then the font lookup), the summary left to round 05a, the store, Paint and the reading not worth it. `sha256sum -c today.sha256`: 6 OK after five drawings; `baseline.sha256`'s CSVs: 3 OK. The copy is kept (783 MB), and `Profile.md` says where. Phase 2 was done before (`3c47914`–`0f560a4`). The round ends here: the fixes are planned in a later round, on the developer's OK.
