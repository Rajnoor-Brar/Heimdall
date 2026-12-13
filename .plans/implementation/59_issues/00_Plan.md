# Round 59 · The accumulated issues, groups 1–4

Stage 3, from the triage of 2026-12-13 (Notes, "Issues triage"). Ordered by the developer, 2026-12-13: "lets deal with groups 1-4".

## The gate (2026-12-13, every answer the recommendation)

- **I-207:** the developer's colours stay; the floors are lowered to what the palettes measure, and the tests read the colour counts from `palettes.toml`.
- **I-187:** `run --with slurm --plan` writes nothing (the 2026-11-29 decision; V569 reversed): each script and its sbatch line printed. `report --init` refused with `--plan`. A test runs every `--plan` under a read-only work dir.
- **I-251** rt2yd's page is born stable (as hadd's). **I-210** reinstate refuses a non-empty `reports/<A>/`. **I-214** the look's file owns the colour map's default; the schema says `default`. **I-252** HEPData fetches send `User-Agent: Heimdall/<revision>`. **I-253** a record naming a Rivet analysis takes the analysis's names. **I-228** dropped. **I-243** both "stratum"s kept, the glossary tells them apart. **I-133** one merge a job: a set's `merge` at drawing, `combine` recorded; the `merge` post tool and `plotmerge` retired, the `merged` figure a set.
- **Stacks:** kept as built, no newer releases (the developer): I-209 and I-233 close by decision; I-204 stays held.
- **Ordered:** crystallise the live docs (I-219, I-231, I-250, I-266); fix work dir 2's card (I-150, backed up first); TAB completion by hand (I-131).
- **Standing:** no identity or seed moves; no rebuild; nothing pushed; `tests/reference/` untouched; go light.

## The execution map

| Phase | What | Verified when | Size |
|---|---|---|---|
| P1 | the fast suite's known failures: I-207, I-248, I-235 | their files pass | S |
| P2 | small fixes: I-257, D4 of design 29 (the Slurm script's HIMINBJORG and ROOTS written resolved), I-154, I-244, I-200, I-29, I-139, I-193, I-194, I-172, I-229, I-169, I-256, I-255 | each touched file's tests | M |
| P3 | CLI and session: I-187, I-188, I-189, I-190, I-191, I-132, I-210 | their tests | M |
| P4 | stack and cluster: I-223, I-225, I-226 | test_stack_build, test_cluster* | S |
| P5 | the decisions' code: I-214, I-252, I-253, I-133 | their tests | M–L |
| P6 | I-130's note; the crystallise with rt2yd's page and the glossary (I-251, I-243) | test_docs green | M |
| P7 | work dir 2's card (I-150); TAB by hand (I-131) | `--plan` of its configurations; completion seen | S |
| P8 | the suites; hand-over for review | fast, then slow | S |

**Stop rule:** a check failing outside a step's scope goes to Implementation_Issues, the step `blocked`, the work on.

## Progress

- 2026-12-13: written; gate answered.
- 2026-12-13: P1 done (`37668104`, `1076a8b3`, `93854492`); P2: I-257 (`b40c6fa5`), I-154 (`2151532a`), I-244 (`c62172bd`); I-200's dead items in the tree, uncommitted, with `test_docs` failing on round 59's own live doc and comment.
- 2026-12-14: design 29's gate moved its D4 here (P2).
- 2026-12-14: P2 done: D4 (`1a895b14`), I-200 (`97e3d8d0`, `4b0bcf5d`, `bfff6c95`, `f766d35d`), I-29 (`2272a13b`), I-139 (`0ece5282`), I-193 (`7070776e`), I-194 (`897010f0`), I-172 (`3a9b9fb1`), I-229 (`52fe79d6`, `332de354`), I-169 (`332de354`, its width half open), I-256 (`eefd177d`), I-255 (`ae0e7114`, its matrix half open). Findings in [Implementation_Notes](Implementation_Notes.md). Next: P3.
- 2026-12-14: P3 done: I-210 (`ff562f43`), I-187 (`f0890bc5`), I-188 (`1844aa8f`), I-189 (`7d1ee777`), I-190 (`6ddcf425`), I-191 (`29daf73b`), I-132 (`28527234`). The fast suite after I-191: 3580 passed. Next: P4.
- 2026-12-14: P4 done: I-223 (`25de3aa4`), I-225 (`04d836f0`), I-226 (`559ffa88`; its `--fetch-only` stays postponed). Next: P5.
- 2026-12-14: P5 done: I-214 (`231c334d`), I-252 (`3c822f75`; its real fetch asked), I-253 (`c0510d4e`), I-133 (`332d9aa1`; plotmerge held, asked). Next: P6.
- 2026-12-14: P6 done: the crystallise (`5e63945d`, `a7bb9a7a`): twelve live docs merged and deleted, internals/documents new, V597–V614, I-219, I-231 (the C++ table to cxx-kits), I-243, I-250, I-266, I-130's note; CRYSTAL at `5e82f324`; test_docs 669 passed. P7: I-150 blocked (work dir 2 mid-merge, nothing written), I-131 driven on both bashes, its key press the developer's. Next: P8.
- 2026-12-14: P8: the fast suite at `c0fcba09`: 5113 passed, 7 skipped. The slow suite: 172 passed, 1 failed: the emulated cluster's test still expected the finish log's old verdict (`combine, post, stats, plot done`), where I-188 names the stages that ran (`stats, plot done`); the test corrected, it passes. Round 59 is ready for review.

## Hand-over (for the review and the close)

Built: P1–P7 as the progress says; findings in [Implementation_Notes](Implementation_Notes.md). I-150 left held: the developer (2026-12-14) has High-Energy ignored. Questions, each with a recommendation:

1. **`rank`'s marginal table is over 80 wide** (I-169): drop columns on the terminal, JSON keeping them (recommended), or two-line headers.
2. **The contour form for `duet_matrix`** (I-255): keep the matrix and overview as grids (recommended); contours at 10 facets a row are unreadable.
3. **I-252 against HEPData itself:** one real `heimdall utils hepdata ins1116258` (a few kB, hepdata.net) to see the 403 gone: yes (recommended).
4. **`plotmerge`** (I-133): keep it, its page corrected (recommended): nothing else makes the sweep as one ROOT file.
5. **A merger in post** (`{ after = ["merge"] }`, I-133): keep it (recommended): the Demo's replicas and a real study's two configurations use it; "one merge a job" then means combine or a set's merge, a post merger being the study's own step.
6. **I-256 on the real case:** redraw the real work dir's duet that was said clipped (plot-only, into its results): yes (recommended).
7. **I-131:** a TAB pressed in your terminal, and on hpc once it holds this round.

Close (after the review): `Issues.md` closes the issues fixed here, and I-209, I-233 (decision), I-130, I-219, I-231, I-243, I-250, I-251, I-266; I-150 stays held.

