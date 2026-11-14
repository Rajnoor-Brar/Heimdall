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
