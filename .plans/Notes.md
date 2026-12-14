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

## Facts about the developer's files (2026-12-01)

- **Your work dirs were rewritten for one drawer** (round 24 P3.7, on your word; record `20261201-124551`, script `forge/rewrites/mpl_only.py`, backups in `forge/backups/mpl_only/`): the first work dir's 355 files lost their `[plot] backend` lines (9 configs, 212 snapshot configs with their digests, 134 plot documents); the second had none. `--verify` exits 0: 142 files refused before now load; 17 were refused before and after for older causes (`[prelim]`, `exclude`, imports), untouched. No identity hashes `[plot]`, so no point reruns.
- **Older drawings stay where they were:** a Run's `plots/<set>/root/` and `mpl/` (and a set's `statistics/<set>/figures/`) are read by nothing now; `heimdall clean` lists them, and only you remove them.
- **Yours to delete, when satisfied:**
  - `~/Himinbjorg/apps/Paint.exe` (live, so the rounds left it; no checkout from round 24 on runs it);
  - `~/Himinbjorg/forge/backups/mpl_only/` and `forge/rewrites/mpl_only/`, once the rewrite is accepted;
  - `~/Himinbjorg/forge/scratch/mpl-only/` (the copy of a real study's Run, about 1 GB) only after rounds 25 and 26, which time against it.

## Facts about the developer's files (2026-12-02)

- **`[plot.output] numbers` is on by default** (round 35): every page drawn since writes `<page>.numbers.csv` beside it, in your work dirs too (one of them already has them). `numbers = false` in a config's `[plot.output]` stops it.
- **Your macOS OpenGL change to `recipes/base.toml` is committed** (`b6e27b3`, on your word): the four GL packages for the Linux platforms only.
- **`~/Himinbjorg/machine.toml`'s `base_pypi = ["iminuit"]`** now duplicates `python_packages`' iminuit (`7edb13d`); yours to drop when the base is next made.
- **In `.plans/`:** `Matplotlib.pdf`, `RootVmlp.pdf`, `RootVmpl.md`, yours, left alone (committed since: 2026-12-13's facts).
- **Yours to delete, when satisfied:** `~/Himinbjorg/forge/scratch/mpl-only/` (the copy of a real study's Run, about 1 GB, and `iminuit-site/`, which the rounds' test runs put on `PYTHONPATH`): rounds 25–35 are closed.


## Facts about the developer's files (2026-12-13)

- **`.plans/` holds files of yours, committed in your catch-all commits:** `Matplotlib.pdf`, `RootVmlp.pdf`, `RootVmpl.md`, `Stat_metrics.md`, `Stat_vis.md` (`472ff85a`; `Stat_metrics.md` is the research note the stats audit read), left alone. `b5d8c250` ("build fixes") had brought back `.plans/Prompt.md` and `.plans/Audit/` (the audit of 2026-11-13, closed by `0a117eaa`); deleted again on your word, each item checked against the code: built (presets, `library = true`, run references, derived axes, the title slots, fills, polarities, the LaTeX summary, density, the stats stamps, `queued-to`), folded into `--stages` (`--no-stats`, the plot's report), or an issue (I-160, I-167, I-173–I-176).
- **Round 49's `pre`/`post` rewrite needs no run:** of the work dirs in `workdirs.toml`, only a real study's `configs/legacy/` (history, not read) and the scratch `sites-demo` write `pre` or `post`. The script stays at `~/Himinbjorg/forge/scratch/round49/rewrite_pre_post.py`.
- **A set measured before round 50** (round 52's I11: a real study's 480-point set, its stratum still `cell`) refuses its views (`KeyError 'stratum'`) until measured again (`--restat`), on your order. Round 53 moves a set's folder (`statistics/<set>/numbers/`) at its next stats run; nothing was moved by the rounds.
- **Round 57's rewrite ran on work dir 1** (P8.3, your word): 215 files, backup `forge/backups/stats_forms/workdir-1-20261212-212540.tgz`.
- **Yours to delete, when satisfied:** the checkout's `forge/scratch/round52/`, `round56/`, `round57/`, `round58/` and `~/Himinbjorg/forge/scratch/round49/`, `round51/` (the milestones' copies and drawings); on `hpc` the machine.toml backups `.bak-20261206*`, `.bak-20261207`; on `param` `~/bin/heimdall.bak-20261207`, `~/.bashrc.bak-20261207`.

## Off-plan decisions awaiting your yes

Each is what the code does now. The live docs that marked them "Off the plan" were merged into the stable pages at the crystallise of round 24 (`27565fd`, the live docs deleted in `9b5a5db`), where they read as plain fact; their old wording is in git at `9b5a5db^:docs/live/<file>`. A yes needs nothing; a no becomes an issue.

- **Rounds 40–58 (closed 2026-12-13):** each implementer's choices, in its live doc's Decisions, or in the stable pages since round 50's crystallise (`b64d9aac`) for rounds 40, 45, 46 and 49. Those that change what you see or rely on:
  - **40:** with nothing set, the vocabulary's labels show where a site names `pdf`, `energies` or `sqrts` (`PDF`, `$E$`, `$\sqrt{s}$`; an axis adds `[GeV]`), and a derived axis's default part reads `$E$ (part 0) = 41` where it read `beam1 = 41` (the plan's "today's bytes" and its L6 disagreed; L6 taken). A no: the vocabulary's labels become the names (one line in `schema/quantities.toml`).
  - **45:** `run --stages points` on a login node is refused as every run-only option is (`_to_slurm` tested for a stage `run` no list can hold); a pause does not end a prepare wait, a stop does; the run log and `plot`'s Recorder are written off the bus too.
  - **46:** the copies' folder stays `shards/` (your word of 2026-12-13); `[slurm]` keeps the registry kind `cluster` and the page `settings/cluster.md`; `--with slurm --plan` typed is the submission's dry run; `hpc`'s mix at `cores = 40` gives 4×8 + 4×2 (D4's cap), where P5.1 asked 4×8 + 16×2 (that is 64 CPUs: please confirm); `base_glibc` unset by default, not the host's (else the lab PC's base would re-solve); the image's binaries are its own, so its points pool only with the same image's, and its Sherpa is conda-forge's (no OpenLoops, BlackHat, Recola); the image's Whizard is 3.1.8 (hepforge's bot check refuses a build's fetch); the image plans through a relay of Slurm's six commands, not a `submit.sh` (V583, closing I-86); `[slurm.sync_job]` for the sync job's resources; rsync `--copy-links`; a copies' merge now checks its event count.
  - **49:** a member with one product keeps `yoda = "…"` (documents byte for byte); `before`/`after` keys on a configuration too; an assembly's stamp by paths, sizes and mtimes.
  - **51:** a HEPData archive keeps the `.tar.gz` it is served as; a TProfile read as a TH1 of its means.
  - **52:** a view is one PDF of pages; `[layout] page = "a4"` by default; `[parallel] loss_inversed`'s reading (the loss falls from the top on every axis): one line flips it if meant the other way; `[consensus] legend_at = "bottom"` by default; `[layout.marker]` widths in pt across.
  - **54:** a spare's attempt is `stopped`, cause `spare`; a run with N shards complete merges and runs no more; the local `heimdall runs` counts spares among shards (I-261).
  - **57:** answered at P8.3 (the rewrite, `trim` no gate, Best by value in the default report); still for your yes: `objects_by = "decorrelated"` is recorded mode; the explorer's page is written in the stage's process, unstamped; its data `explorer.data.json`; Results name the summary's sections (`include = ["summary.<id>"]`); the per-source summary copies gone; `[report.layout]`'s `figure_columns` and `contents_depth` (not `columns`, `contents`).
  - **58:** `pdf_sets` is your 29 and the six the repo reads; `CT18NNLO`, the `MSTW2008lo*_nf3/nf4/nf4as5` sets and `nNNPDF30_nlo_as_0118_A208_Z82` left out (a work dir's config may name one); LHAPDF's `--with-pdfsets-path` is kept and does nothing (its sets go to `{install}/data/LHAPDF`); the helper hash moves `hdf5`, `madanalysis5`, `madgraph` once; MadGraph's HEPToolsInstallers rewrite is a patch (the old one crashed on Linux on `._*.sh`); `gjallarhorn.sh` refuses a Himinbjorg with no base; a scripted build keeps the saved `[install]` answers; the bootstrap's pixi is a throwaway in `~/.pixi`, removed once the build sets pixi up in Himinbjorg (replaces V513; someone's own `~/.pixi` gains only `bin/heimdall-python`, removed after).
- **Brigid (2026-12-12, from round 43's Postponed):** `~/Github/Brigid`, the developer's LaTeX template suite, weighed as the base of Heimdall's document TeX (its `report`/`article` class copied in as one standalone file and pinned, `\BrigidSetup` written from `[layout]`, `heimdall.sty` on top), and as a target for exporting views and tables into papers. Deferred by the developer until Brigid is mature. `heimdall.sty` stands on its own; the TeX writer is one module (`documents/tex.py`), so the switch stays cheap.
- **Rounds 36–37 (2026-12-02):** each in its live doc's Decisions or Now holds (`runs-controls`, `command-groups`):
  - V484 force jobs: a shed point's end is its own point event, `state: "requeued"`, its attempt `stopped`, cause `requeued`; V485 clean; V486 the grand queue: a relaunched member keeps its place by `HEIMDALL_GRAND_PLACE`, and `run --queue` is not a `[heimdall]` preference; V489 the recent runs listed before the current list (your word).
  - V487 the groups, with round 37's three assumptions: an alias's `now …` line on a terminal only, never in a worker; a stored argv in the group form, a bare `stats` read as `u-res stats`; the table in `groups.py`, at rank 5 (not 0: doc:runner's cap). Also: `heimdall list` and `heimdall archive`, never top-level, refused with their new spelling, not aliased; an image's launch line keeps the user's command as typed.
  - V488 the archive: another work dir's roots are its own folders (the `HEIMDALL_*` variables only for this shell's); a second archive in the same minute `-2`; off a terminal the word is refused without `--yes`. Its links are checked on the archive's own paths since the review (`102eb7b`). Open: I-210, whether a non-empty `reports/<A>/` refuses too.
- **Rounds 25–35 (2026-12-02):** each in its live doc's Decisions (`docs/live/`):
  - V490 a fresh figure per page; V491 round 25's open questions at their defaults: fonts embedded under fonttype 42, which costs the stats stage about 37 s on the copy and makes poppler warn on every page PDF ("Mismatch between font type and embedded font file"; readers draw them right). A no: bar graphs back to Type 3 (`mpl-native`).
  - V492–V496 the bar graphs' pool, `bars.py` in four, best by value, the untrimmed best (your word), the PDF's top pages (`stats-speed`); V497 axes; V498 the legend on a private matplotlib attribute; V499 Rivet's reference by search; V500 pads; V501 fits; V502 canonical.
  - V503 sweep colours: `curves.colour_by = "auto"` past 8 curves is the default, so a page of more than 8 values of one quantity is coloured with a colour bar in place of legend entries (your question of 2026-12-02 on a 13-curve `ptmin_curves` page). `[plot.curves] colour_by = false` keeps the palette and legend. A no: the default `false` (`sweep-colours`).
  - V504, V506, V507 the landscape; V505 the working file and `numbers.csv` on by default (`working`).
  - Every set is measured again once at the first stats run after round 34 (the stamp's new fields).
  - The recipes of 2026-12: every newer release taken, ROOT 6.42's builtins and system packages as `docs/live/recipes-2026-12.md` says (your word: all bumps, recipes only).
- **Round 24 (2026-12-01):**
  - V476: a page's document holds YODA names and LaTeX labels only; a reader of an older one may find Paint's `object` (`decisions`, `internals/engine.md`).
  - V477, on your "resolve all": every metric is the registry's, from the measured bins; the engine's totals are measurements beside them (they agreed within 1e-9). I-148 done.
  - V204 kept, on your "resolve all": a page mpl cannot draw leaves its traceback in the drawing's log folder (`2cdef62`, `9b5a5db`).
  - `[tlatex]` removed from `latex.toml`, on your "resolve all" (no work dir set it).
  - A report section's `backend` key is retired with the folder level (an unknown key); Paint's G6 rescue went whole.
  - `overlay` writes a `.root` input's objects as YODA Scatter2Ds (exact digits) beside its documents, so the engine reads one kind of file; their raw entries are not read (I-205).
- **Round 23 (2026-12-01):**
  - V471: a non-finite number in `ranges.json` is `null` (Paint printed `-nan`).
  - V472: mpl's ratio window is Paint's; two fixture pages changed (the data page's ratio window), checked against Paint's page.
  - The engine keeps sequential float sums and C's `log10`, `pow`, `sqrt` (`engine/cmath.py`), so its answers equal Paint's exactly, not within 1e-12 (V470's wording).
  - On the engine, mpl voids an overlay's bins as Paint did, and an Estimate's NaN value is 0 as App_yd2rt made it (mpl drew a gap). Neither shows on the fixture.
  - The goldens are 88 pages (about 664 KB), from a scratch generator, not a fixture errand.
- **Round 22 (2026-11-30):** V468, `--no-stat-bars` as its own context variable; it is not a `[heimdall]` preference (`cli_parse.NOT_PREFERENCES`, the study's key `[stats] bars` instead); the measuring's line says `bar graphs off`.
- **Round 21 (2026-11-30):** `repeats` keyed by level first, `{level: {tool: {message: count}}}` (`internals/events.md`); `shellrc` keeps its own writer (`recipes/build_stack.py` loads it by path); a tool's own status line passed on unchecked (`events.foreign`); `house_status._local` reads a zoneless ISO time as UTC (`internals/provenance.md`).
- **Round 13 (2026-11-30):**
  - the disk floor checked in `configure.commit`, `cmd_plot` and `cmd_stats` (a plain drawing is refused too); `build_stack.MACHINE_TABLES` takes `disk`; the stamp unlinked explicitly;
  - `jobqueue.ask` takes a run's id; a cancel of a never-begun run says a pending ask instead of raising;
  - the registry's folder is `paths.runs_folder()`; `live_runs` compares registries resolved;
  - two 3.12-only f-strings rewritten to parse on 3.11; `record._folders` a `cast`; `runs.alive` None for a missing pid; `make check` runs pytest on the dev venv's Python.
- **Rounds 01–04 (2026-11-30):** V457, the folder's name built in `config_model.name_of`. (V462 accepted 2026-12-01.)

## Rounds

### Issues triage, 2026-12-13 (every open issue checked against the code at `1fdd9630`)
- **Closed, done:** I-44 (one `<!DOCTYPE`, in `documents/web/shell.html.j2`); I-60 (round 58: bytes, rate and time left; the base's bar read from disk); I-80 (round 58: `base = "system"` refused, `build_stack.RETIRED`); I-215 (round 43: the documents' colours from the look in `heimdall.sty.j2`, latexmk and lualatex; `palettes.toml`'s `[report]` kept by round 57's choice); I-222 (`install.sh --slurm --sbatch "--exclude=…"`; `bootstrap.sh` is gone); I-224 (the installer asks before the rc block, and a scripted build never writes it); I-230 (`guide/ranking.md`'s `code:` names the files).
- **Closed, no longer reproduces:** I-202 (`p` at a live drawing) and I-206 (rounds 22–24's slow failure): the whole slow suite passed at `1c884bdf` and at `1c866840` on a quiet tree. Cause of I-202 never found: reopen it if the test fails again.
- **Corrected:** I-187 (`clean --plan --yes` refused since; round 46's V569 contradicts the decided `cluster --plan` that writes nothing: your call), I-25 and I-29 (parts gone), I-214 (both defaults `viridis_r` now).

### Round 60, a run as a tree (design 29), 2026-12-14 (stages 3 to 5)
- **The review** (stage 4, 2026-12-14, at `a4cb7c02`), **by the session that built it, on the developer's order** ("review and close yourself"), so weaker than a fresh session's: the riskiest diffs read again (`run_phases.manage` and its resume, `launch.prune`, which deletes, `Stopper.heed`'s count); a probe of `manage` over child scripts. A user's run in a real study's work dir ran on the machine through both suites (load near 42).
- **Suites at `a4cb7c02`** (alone, light): fast 5159 passed, 7 skipped, 51:07; slow 173 passed, 32:09. Before the review, at `6a9d5fd4`, the slow suite had found two of the round's misses, fixed in `ba79c5e1`.
- **Verdict:** one defect, proven by the probe and fixed in `4f0acd60`: a phase's child that exited with an error and no carry (4) was followed by the finish, and the run exited 0 with "stats done"; now it ends the chain with its code, and a resume reruns such a phase. Left: I-267 (dead `run.jsonl` branch), I-268 (the frame on `hpc`), I-269 (two machine-dependent tests).
- **Built:** `02103246` … `4f0acd60`. A point's `.lock.holder` and `live.json`; every run a launch (`launches/<stamp>/launch.json`), a Slurm submission's folder there; a job's `state.json` and its account `jobs/<id>/events.jsonl`, no `run.jsonl`; a sibling's lock silent and a second pass; the reader and the watch of a launch from its state, a job in trouble named; `points.lock`; the worker as its run's manager, its phases child processes relayed and carried; `--resume` in the launch; asks down, counted once with their signals; a Slurm stop clean first. `machine.toml` `[runs]`.
- **Your decisions, 2026-12-14:** step 10 as (b), a relay first (V616); gate 4 answered: the socket kept for a local run's watch (V617, over design 29's decision 4).
- **Crystallised** (`a4cb7c02`, your order): the live docs run-tree and run-control into the stable pages of the same names; `run.jsonl`'s claims corrected in eleven pages; V615–V619.
- **Deleted:** the round's folder and design 29; in git at the close commit's parent.
- **Filed:** I-267 to I-269.

### Rounds 40, 45, 46, 48, 49, 51–58 and design 21, 2026-12-04 to 13 (stages 3 to 5, one review)
- **The review** (stage 4, 2026-12-13, at `1c866840`, by a session that built none of them): each round's notes, issues and phase logs read; the riskiest diffs read (`1c884bdf` the installer's `~/.pixi` removal, `f9d026ab` K1's re-read under the lock, `41d771b0` the contour duet, which came after the rounds' suites at `1c884bdf`); probes on a scratch copy of the fixture work dir: `spares = 2` beside `combine` refused naming `shard_events`, `shards = 4, spares = 2` planned as 6 shards of 250,000 with the first 4 merged and nothing written, `--with slurm --plan` refused without `[slurm] time`; `usable_cores` under `taskset` and `$SLURM_CPUS_PER_TASK`. Not every one of the rounds' ~330 commits was read line by line. Nothing else ran on the machine during the suites.
- **Suites at `1c866840`** (alone, light): fast 8 failed, 5115 passed, 7 skipped, 25:07, every failure known before the rounds (I-207's six, I-251's rt2yd page, I-248's calendar case); slow 173 passed, 20:03.
- **Verdict:** one defect, proven by a run: `paths.usable_cores` takes `$SLURM_CPUS_PER_TASK` over a narrower affinity (round 46 P5.2, against round 45's K3): I-257. Otherwise no defect against the plans.
- **Round 40, legend names and quantity labels** (design 20's R40): `bb588d2` … `ebbc4e6`. `legend.names`, a hidden quantity's key, `[quantities.<q>] label` and the vocabulary's labels on every reader-facing site, `axis_label` (V537–V541).
- **Round 45, concurrency** (the concurrency audit's K1, K7, K2, K3, K4): `f9d026ab` … `5807d311`, `0c40c625`, `3e8e455f`. A point re-read under its lock; a live submission refused beside `--here`; a stop heard in a prepare wait; cores from the affinity; file-writing subscribers off the bus (V562–V567). K5 is I-258.
- **Round 46, sites and shards** (design 19 P2–P5, design 22 P0–P6): `00c6f49` … `5585324`, `df5f579` (partitions); P8.2 and P9.4 done on `hpc` 2026-12-13 (`hpc` at `b5d8c250`). `[slurm]` and `run --with slurm`; shards as runs of a point's chain with mergers (hadd, rivet-merge), merged points' identities (the combine fixture's, approved); workers pulling points in a mix; `[sites.<site>]`, twins, `retrieve`, `unify`; the sync job; the image on `param` through the shim's relay (V568–V586). Closes I-86, I-236 (the seeds' test passes since P6), I-239.
- **Round 48, the image's host** (your request, 2026-12-07): `f9bad7b`; `param` runs the current checkout over the image, `gjallarhorn` from its rc block; P3 by round 54 P7's pull.
- **Round 49, plot inputs and chain scopes** (design 23): `666354a` … `81d224f`. Several products a point drawn as one, `before`/`after` in place of `pre`/`post`, plotting's off switch, ROOT inputs.
- **Round 51, plot input formats** (design 25): `6ad019f` … `cd0c328`, `f1bc6da1`. `.yoda.h5`, tables and ROOT files as reference data, `heimdall utils hepdata`, the `rt2yd` tool. Left: I-251 to I-253.
- **Round 52, the stats views layout** (design 26), with your later asks: `d95a3162`, `5e3f8e6f`, `7e911aab`, `e6a2cdf3`, `e96ea4c8`, `472ff85a`, `41d771b0` (the contour duet, V603). Left: I-254 to I-256.
- **Round 53, the statistics folder** (your request, 2026-12-08): `01e387c`, `2a3e143a`; a set's tables and stamps in `statistics/<set>/numbers/`.
- **Round 54, spare shards** (design 27): `8cca4b2c` … `37bc601f`, pushed in `b5d8c250`; P7 planned on `hpc`. `spares = K`, the first N complete merged (V596). Left: I-261, I-262.
- **Rounds 55 and 56, pareto over category pairs and a file's texts placed** (your requests, 2026-12-09): `472ff85a`, `00f83398` (plots-sets.md names `titles.file_native`, your order).
- **Round 57, the report, the gallery, the explorer** (design 20's R43 E-6 to E-8, R42's A14): `bac5fb32` … `49f0cf1e`. The report on the documents engine, the old renderers gone, `[report.layout]`, the sets' gallery in the one shell, `costs.csv` and `explorer.json`, `heimdall.js`'s chain held to Python, `statistics/<set>/explorer.html` (V600–V602); the rewrite ran on work dir 1. Left: I-263.
- **Round 58, one recipe system, one installer** (design 28): `37efd2fa` … `8bc2b1f1`, `1c884bdf`. One file a recipe with `[releases]` and `[[when]]`, helpers hashed (closes I-61), the system base retired, `./install.sh` and `recipes/install.py` the one way in (native, an image, from an image), the clutter gone. Closes I-246 (`standard.toml` parses) and I-247 (`py.py` deleted). Left: I-264; lines in I-55, I-57, I-82, I-209.
- **Design 21, colour maps** (built 2026-12-03 in one session, `ee33491`): quick-reviewed by its suites since (the colour-map tests pass); no defect.
- **Deleted:** the rounds' folders, design plans 19–28 and the audits cluster, concurrency, shards, stats (each homed by its design) and data in code (A1–A3 built by rounds 43 and 57, the rest I-265); in git at the close commit's parent.
- **Filed:** I-251 to I-266.

### Round 43, documents: the engine and the summary, 2026-12-12 (stages 3 to 5)
- **Source:** design plan 20's R43, E-1 to E-5 and E-4b (W1, W2), with round 50's close as its P0; on the developer's order. In git at the close commit's parent: `.plans/implementation/43_documents/` (kept as `forge/scratch/round57/closed/43_documents.tar.gz` in the checkout).
- **Commits:** P0 `191385b` `98a18e2` `7df6c90` `506f479`; P1 `8ae11a9` `b198c4e` `d0dce73`; P2 `b790c19`; P3 `bac564a`; P4 `98db6da`; P5 `2a41209` `da65a55` `269e0b1`; P6 `7bbf8d3`; P7 `8b65ea3` `a6d15c7`.
- **Built:** `framework/documents/`, one engine for documents (V597–V599): a tree from TOML (Document → Part → Section → block), prose as a Markdown subset, one web page in the one shell, a TeX project typeset by latexmk alone; the stats summary on it (`plot/figures/summary_engine.py`), results first, its sections numbered, three findings; the old summary pipeline gone. Heimdall's own TeX Live (`recipes/texlive.toml`, `.py`; `<stack>/texlive/2026/`, 202 MB), first on the stack's PATH, named by doctor's `tex · in use`. Landing it measures every set again once (the bootstrap is seeded by the numbers stamp).
- **Suites at the build** (P7.2, each alone): fast 4793 passed, 141 failed (38 the round's, fixed and rerun green; the rest known: `standard.toml`'s 77, I-207's 6, rt2yd, `test_runs`' calendar case), 7 skipped; slow 173 passed.
- **Review** (stage 4, at `a6d15c7`, in a clean worktree): **no defect against the plan.** Targeted tests: 983 passed, 1 failed (round 51's `rt2yd` tools page), 1 skipped (the system's lualatex).
- **Implementer's choices, for your yes:** blocks' fill returns data, no jobs (P5.1); the summary's caller stays in `plot/figures/summary_engine.py`, no runner module; prose alone keeps no section; the findings' three sentences; lualatex's PDF `/ID` from the document (`\pdfvariable trailerid`), not its path; the summary's typesetting follows its web-only views, its stamp the printed ones'; the glossary's words listed in `live/documents.md`'s "Stable pages need", not written into the stable glossary. Answered at P6.1: the pdflatex fallback kept, the report's renderers left for round 57.
- **Filed:** I-246 to I-250.

### Round 50, stats on the plot side, 2026-12-08 to 12 (stages 3 to 5)
- **Source:** design plan 20's R42, phases 6 and 7 (S-22 to S-28, A13; Z1–Z3), with round 44's summary defect and rounds 44 and 47's close as its P0; on the developer's order. In git at the close commit's parent: `.plans/implementation/50_plot_side/` (its untracked P7, P8 and Postponed kept as `forge/scratch/round43/closed/50_plot_side.tar.gz` in the checkout).
- **Commits:** P0 `c7246de` `3eb2cfe`; P1 `0b93e9f` `06e5424` `09eddd4`; P2 `7fb91ea` `506af56` `0e6a964` `63647fa`; P3 `fbd2ac5`; P4 `d59816b` `68ba31a` `2df073e` (`43baa52`); P5 `d7f69b3`; P6 `dafe74a`; P7 `6b44c1d` `f6845f7` `4980c7d` `6bdce2a` `2503d90`; after the hand-over `cbee888` `c581c99` `79d452e`, then P8 (its own entry below).
- **Built:** plot reads its numbers from a stat set (V592, `stat-sets.md`), `legend.flag`'s ♦ and the labels beside the names; the per-page bar graphs end, a set's spread being its `strata` view, and a report's sections name views (V593); `rank --within`, `--analysis`; four opt-in shape metrics and the `cct`/`tippett` aggregates (V594), `legacy_ranking` gone; batch for a plot set's page folder; round 42's bridges gone, each old form refused naming its new one, the rewrite script under `forge/rewrites/` (its dry runs found no old form in any work dir, so it never ran for real).
- **Suites at the build** (P7.2, each alone): fast 4860 passed, 15 failed (six of the round's, fixed and rerun green; nine known: I-237's draw-together, the two stable pages naming `bars.py`, I-207's six), 6 skipped; slow 172 passed.
- **Review** (stage 4, a quick review on 2026-12-12 at `2b6fef1`, at the developer's word): **no defect against the plan.** Targeted tests alone: 1071 passed, 1 failed (round 51's `rt2yd` tools page). One finding: V592 used twice, round 54's renumbered V596 by round 43's P0.2.
- **Implementer's choices, for your yes** (each in the stable pages since the P8 crystallise): the reader in `statstable.py` (the rank table at its cap); ♦ rather than ◆ (Pagella has no ◆); a row's `curve` is its label; `groups.RETIRED` for retired flags (I-238 closed); `[stats] bars` refused in `config._retired`; a key naming a view or a section; the shape metrics in `stats/metrics_shape.py` and their thresholds from 10⁴ draws; `bump_z` counting a normalisation.
- **Filed:** P8's four findings as I-242 to I-245.

### Round 50's P8, after the handover, 2026-12-08 (stage 3, on the developer's order)
- **Commits:** `e4921f5` (cell → stratum in the stats engine; `stats.table` format 5), `20c5380` (ruff clean over framework/), `4157d45` (I-240), `b64d9aa` (the crystallise).
- **The crystallise** (`b64d9aa`, CRYSTAL.toml at `4157d45`): every live doc merged into its stable owner and deleted. New pages: guide `sites`, `slurm`, `metrics`, `rank`; decisions `cluster`, `stat-sets` (split from `statistics` at the page cap). 104 decision notes into their areas, 47 shortened to the row cap; V160, V162, V35, V31, V247, V492, V504 marked superseded. The code's `doc:live-*` and `docs/live/` citations now name stable pages. Nothing was dropped as untrue; detail cut for the page cap is in the code it names, and the card checks' cache got a section of its own in `caches`. Round 44's "each in its live doc" choices are now in `decisions/stat-sets.md`.
- **Your work dirs' stat sets are format 4 until measured again:** each is refused saying `--restat` when read. Run on your order, per Run: `heimdall u-res stats <A>/<E>/<R> --restat` (the first work dir has 138 such Runs; the second none).
- **Findings, yours to settle:**
  - `docs/rules/code.md` says an old form is refused "with no rename table"; round 50's Z1 built rename tables that name the new form (`config_check.RENAMED`, `plot_figures.RENAMED`, `groups.RETIRED`). One of them changes.
  - "stratum" now names both a stat set's `within` strata and the marginals' peer groups (`[ranking] stratum_weights`, older). The glossary gives both; the settings key is not renamed.
  - `statstable.tables`/`write_set`, the plot-set page path, is reached by tests only since round 50's P1.
  - The sites and slurm pages describe workers, the mix and `spread` as tested against an emulated Slurm only; one real site ran a job a point.
- **Not done:** the scratch copy for a restat was gone; the rename script's real run was dropped, its dry run finding no old form.

### Round 44, stats' views, 2026-12-05 to 08 (stages 3 to 5)
- **Source:** design plan 20's R42, phase 5 and round 42's S-16 (Y1–Y6), with round 42's review defects as its P0; on the developer's order. Its files were never committed: kept as `forge/scratch/round50/closed/44_views.tar.gz` on the build machine.
- **Commits** (`f8ebf19`..`5b3a3df`, rounds 45 and 46's between them): P0 `b8b87e8` `fc7057c` `b797847` `b198a7b` `cb584d7` `fe11a87`; P1 `77a04ea` `01c59c0` `bf77cee` `f229880` `7c2e3b3` `43ff8d8` `8f10725` `2967d8d` (fixes `5142c3b`, `07a7773`, `34749aa`); P2 `6d8e477` `78c34dd` `800c9be` (`a899c40`); P3 `f5189e8` `0004573` `7a0434e` `e0b65f7` `cec0df3`; P4 `4cc9b9d` `ea8562a`; P5 `044c8b8` `efb8917` `fb0538d` `8dbd0c0` `962ada9`; P6 `6d8ef68` `99aa0cd` `0bc5c20` `5b3a3df`; after the hand-over, on the developer's order, `d80e6ef` (`[parallel] paths`) and `10317b6`.
- **Built:** the analyses on scipy and statsmodels (sensitivity, correlations, robustness, pareto, ensemble; V556); one colour scale's range (V557, `scales.md`); the forms and compositions, which draw tables and compute nothing (V558, V559); the views' catalogue as data, a set's `views` (V560); the views as the stage's drawing jobs, each stamped by its slice of the look; the landscape as the `duet` view; the summary laid out by its questions (V561, `views.md`). The base gained scipy 1.18.1, statsmodels 0.15.0, pandas 3.1.2, jinja2 3.1.6 and node 26.10.0 from the dry solve's lock, its hash unchanged (`e72f5fe16f62c76f`). Milestones: `forge/scratch/round44/study/{ranked,views,statistics}/`.
- **Suites at the build** (P6.2, each alone): fast 4625 passed, 11 failed (I-207's six, I-235's three, I-237's two), 6 skipped, 929 s; slow 166 passed, 1 failed (I-236), 952 s.
- **Review** (stage 4, a quick review on 2026-12-08 at `6a8fb7e`, at the developer's word): **no defect against the plan.** Targeted tests alone: 1461 passed (700 s). Every `framework/stats/**` file is in exactly one of `NUMBERS_CODE` and `DRAWING_CODE`. One small defect of the round's own (a failed view skipped the summary) was fixed by round 50's P0.1 (Z3).
- **Implementer's choices, for your yes** (each in its live doc): `[parallel] paths` (straight, smooth, field; not `lines`, plot's Paint word: `views.md`); the interaction rule, ANOVA with interactions while a residual is left, else main effects, else no row (V556, `stats-analyses.md`); `pareto` needing two categories with costs; a set measured again draws all its views (V444), so "a new point redraws only the changed views" holds for a table edited, not a set measured again (`views.md`).
- **Filed:** I-233 (the live base's `vdt` and `cfitsio`), I-234 (closed by round 50's P2), I-235, I-236, I-237. Closed: I-217 (`efb8917`).

### Round 47, watching a Slurm submission, 2026-12-07 to 08 (stages 3 to 5)
- **Source:** design plan 24 (approved and ordered built 2026-12-07). In git at the close commit's parent: `.plans/implementation/47_slurm_watch/`.
- **Commits:** P0 `282aa57` (V587), P1 `b6984f8` (V588), P2 `7d1d1d4`, P3 `849c880`, P4 `e5870ec`, P5 `512ead6`, P6 `e1579ce` `a54ea0c`, the slow suite `8143ccd`; `d4044c8` (docs).
- **Built:** `run` keeps to running; a submission's state, cancel and sync by `heimdall runs JOB|<A>/<E>/<R>`, the probe by `heimdall utils sites --probe`; a Slurm worker's events in `<submission>/events/<label>-<job>_<task>.jsonl`, never moved or cut; a submission's progress (points, shards, events, rate, ETA) in `heimdall runs` and the listing; `heimdall runs -w` following a submission from its login node; `heimdall log <A>/<E>/<R>` printing its workers' accounts; a dry run's Run marked `.dry`, taken back by the next configure.
- **Suites:** fast at `e1579ce` 4745 passed, 8 failed (seven carried, one a shared-scratch collision), 6 skipped; slow at `36c8c3b` (round 48's session) 170 passed.
- **Review** (stage 4, a quick review on 2026-12-08 at `6a8fb7e`): **no defect against the plan.** One finding filed (I-238).
- **Implementer's choices, for your yes:** `heimdall utils sites --probe`, `sites` being a `utils` command; no errand form for a submission (a Run is found by path, which an edit never moves); `cluster_watch.py` in the stable rank table's CLI row (your word allowed the one entry); P4 re-aimed from a point's log to the Run's, a point's account being whole already.
- **Filed:** I-238, I-239 (`hpc`'s pull, held while its submission runs).

### Rounds 38–39, the cluster safe on `hpc` and a site's role, 2026-12-02 to 05 (stages 3 to 5)
- **Source:** design plan 19's P1 (round 38) and the audit's A5 with round 38's P6 (round 39, "write implementation plan and implement right away"). In git at the close commit's parent: `.plans/implementation/38_cluster_hpc/`, `39_site_role/`.
- **Commits:** round 38 `a0b8cd8` … `92e545d` (`git log 1bd9da4..92e545d`, with the recipe fixes of P6.3: `04ed987`, `eca6f08`, `5f6c3a9`); round 39 `82bdf42`, `751b3ec`, `81fc7fa`, `466d228`.
- **Built:**
  - `threads = 0` and `[cluster] image` refused; the guard fails closed;
  - `--status` and `--cancel` from the record; a tool's `cores = 0`; the CPUs a job asks for, explained;
  - `recipes/bootstrap.sh`; `heimdall cluster --probe` (V508–V517, `docs/live/cluster-hpc.md`);
  - a site's role: a login node sends runs and builds to Slurm, `--here` keeps them (V518, V519, `docs/live/site-role.md`).
- **On `hpc`:**
  - the stack built in eight jobs (each failure and its fix in the round's issues, now I-220–I-226);
  - the Demo's 4 points and finish run (`docs/live/cluster-hpc-proven.md`);
  - Sherpa from `@primary` built as a job from the login node (job 176228).
  - `hpc`'s rc block kept (the developer, 2026-12-03).
- **Suites:** at round 38's pause, fast 3939 passed, 7 failed (I-207's six and one of the round's, fixed in `67bda2f`); slow 159 passed. At round 39's P1–P4, fast 3997 passed, 7 failed (I-207's six and `test_encoding`, fixed before the commit).
- **Review** (stage 4): a quick review in the implementing session, at the developer's word ("quick review and clear them", 2026-12-05), not another session's. At `619e6d0`, `test_cluster`, `test_cluster_probe`, `test_bootstrap`, `test_site`, `test_parallel` and `tests/integration/test_cluster_emulated.py` gave 96 passed. V508–V519 are each in their live doc. The implementer's choices (round 38's notes) are in V510, V513–V515. One more is for your yes: a stable page's cell, `internals/runner.md`'s rank row naming `cluster_probe.py`, edited without an order to crystallise because `test_docs` holds the table to `RANKS`.
- **Homed elsewhere:**
  - the login node's locks not meeting the nodes' (V516) is round 45's K7;
  - the rest of design 19 is round 46;
  - I-87 is closed (a real Slurm; nodes share `flock`, the login node does not: V516).
- **Filed:** I-220–I-226.

### Round 42, stats' numbers, 2026-12-05 to 06 (stages 3 to 5)
- **Source:** design plan 20's R42, phases 1–4 (X1), with round 41's review defects as its P0; on the developer's order "implement round 42". Its files were never committed: kept as `forge/scratch/round44/closed/42_stats.tar.gz` on the build machine.
- **Commits:** P0 `b49164b` `48881ab` `a520d04` `331006c`; P1 `5a2dcf4`; P2 `a6f11e0` `15b9120` `d45ff6b`; P3 `8ca475e` `5a86ecf` `66a18b0` `48c4b80` `1944981` `9104a98`; P4 `622df0c` `d55fb36` `5ac739d` `296b628` `ff830e0` `43ae5cc`; P5 `f9307d5` `5446cf6` `9e9ce22` `078a8f2` `beb97e9`; P6 `cdff1f8` `c9215a3`; after review, `e18812d` (`log_mean`). Review fixes, round 44's P0: `b8b87e8`, `fc7057c`, `b797847`; and `b198a7b`, `cb584d7` for two of its issues.
- **Built:** a number belongs to (point, observable, lens) (V547); the measurement store, one pool job a point, content-addressed, and the Run table (V548); stat sets apart from plot sets, stats before plot (V549); the ensemble as a set's diagnostic (V550); the ranking chain, bit-equal to the old ranking on its defaults (V551, `stats-chain.md`); `ranking.py` cut into seven files; the analyses' registry and its tables (V552, V553, `stats-analyses.md`). `[stats] centres` reaches the metrics (I-192, `5a2dcf4`); a reference is an identity per row, no `_flat` (I-155, `5ac739d`); the detail tables read the engine's numbers (I-156, `078a8f2`); the landscape's table moved to `stats/` (I-216, `48c4b80`). Milestones: `forge/scratch/round42/study/ranked/{all,antikt}/`.
- **Not built:** sensitivity, correlations, robustness, pareto and ensemble (P5.3): pypi.org unreachable for the base's packages; carried to round 44's P1 on numpy (Y1).
- **Suites at the review** (`f8ebf19`, each alone, the developer's hunks in the tree): fast 4352 passed, 7 failed (I-207's six and `test_landscape`'s map, the developer's `landscape_map` hunk), 6 skipped in 520 s; slow 165 passed in 899 s.
- **Review** (stage 4, another session): **three defects**, each proven and fixed by round 44's P0: `stats/analyses/` in no numbers stamp (`b8b87e8`, P0.1); the store's job and the Run table's metrics in no key (`fc7057c`, P0.2); a Run measured before the round failed `rank` on its format-3 folders, and `rank` stripped an absolute path's `/` (`b797847`, P0.3, V555). Read and found sound: the store's jobs and stamps, the YODA sha cache, the stage order, the chain's bit-equality tests, the registry.
- **Implementer's choices, for your yes** (each in its live doc): `[stats] sets` is a list (the sets computed) or a table (declared, `[stats] compute` choosing) (V549, `stats-sets.md`); a `like` set's plot reference and `[stats] reference = "curves"` become the lens's fallback, data first (`stats-sets.md`); a reference shown as `data (<file>)`, the CSV keeping its identity (`stats-sets.md`); the set's weights reach the chain only when it declares any (`stats-chain.md`); a set's `analyses` names stat analyses, not Rivet ones (`stats-analyses.md`); the `observables` column shown only where a point is short (`stats-chain.md`).
- **Filed:** I-227 to I-232. Closed: I-155, I-156, I-192, I-216.

### Round 47, fills and hatching, 2026-12-05 to 06 (stages 3 to 5)
- **Source:** the developer's request of 2026-12-05 (customising fills and hatching; "might as well add them"), stages 2 and 3 in one, its gate G1–G4. Its file was never committed: kept as `forge/scratch/round44/closed/47_fill_hatch.tar.gz`.
- **Commit:** `53ac04c` (the keys and their drawing one concern).
- **Built:** `hatch_colour`, `hatch_alpha`, `hatch_width` in a curve style and a `curves.between` entry, `[plot.curves] hatch_width`; `fill_style = "solid+hatch:<pattern>"`; a `curves.between` entry's `fill_style`; `[plot.curves] band_style` for every band, a fit's too; one helper drawing fills, shading and bands (`backend._looks`, `_shade`); the legend's box drawn the same; V554 (`fills.md`). A page drawn before is byte-identical (12 files, png, pdf, svg).
- **Suites at the build** (`53ac04c`): fast 4352 passed, 7 failed (the carried six and `test_landscape`'s map), 517 s; slow 165 passed, 904 s. At the review (`f8ebf19`): as round 42's.
- **Review** (stage 4, another session): **no defect.** Probed: a hatch colour with its own alpha and no `hatch_alpha` drawn at that alpha; a labelled `outline` shading's edge and box in its colour; `band_style = "solid+hatch:/"` a solid at `band_alpha` under a hatch at the line's alpha.
- **Implementer's choice, for your yes:** a legend handler keeps a box's hatch width, which matplotlib's copy of a patch drops (`fills.md`).

### Round 41, drawing and looks, 2026-12-04 to 05 (stages 3 to 5)
- **Source:** design plan 20's R41 (approved 2026-12-04; the design stays open for rounds 42–44 and 43), on the developer's order "do implementation planning for next round" and "implement round 41 now". The round's files were never committed: kept as `forge/scratch/round42/closed/41_drawing.tar.gz` on the build machine.
- **Commits:** `791b0e7` … `3044fe5` (21, `git log 6866e04..3044fe5`). Review fixes, round 42's P0: `b49164b`, `48881ab`, `a520d04`; the close after them.
- **Built:** drawing as jobs: one graph a pass, one forkserver pool a command, `[plot] workers` its budget, a job's failure its own, a stop that keeps what was whole (V542, V543, `docs/live/drawing.md`); one vocabulary of looks, `framework/schema/look.toml`, stats' own `framework/stats/style.toml` (V544, `looks.md`); plot, stats and the report's drawings on the graph, sets in parallel; two stamps, the numbers' without the look and a drawing's own in `stamps.json`, `--redraw` (V545, V546, `stamps.md`). Three sets' stats: 16.9 s at one worker, 4.2 s at six.
- **Suites at the review** (`3044fe5`, each alone, the developer's uncommitted hunks in the tree): fast 4137 passed, 6 failed (I-207's six), 3 skipped in 539 s; slow 163 passed in 973 s.
- **Review** (stage 4, another session): **three defects**, each proven and fixed by round 42's P0: a report's drawing kept through a stats look change (`drawn.key` held neither stats' look nor its code: `a520d04`, P0.3); a run's stop never reached drawing (`heimdall stop` waited for the whole pass: `48881ab`, P0.2); a stop left `.part` files (`b49164b`, P0.1). Read and found sound: `draw/graph.py`, `draw/stamps.py`, the pool's environment restore, mend and slots, `measure._tables`' stamping.
- **Implementer's choices, for your yes** (each in its live doc): a landscape draws again on any colour (I-217); the summary is not typeset again for a key its TeX does not hold (`stamps.md`); a report drawing's key holds the resolved looks, so any stats look change draws the whole report drawing again, plot pages included (`stamps.md`).
- **Filed:** I-214 to I-219; a line in I-207.

### Rounds 36–37, runs control and command groups, 2026-12-01 to 02 (stages 3 to 5)
- **Source:** design plans 17 (runs control; its small items 1–3, 6, 8, 9 built before it without a round) and 18 (command groups, the archive), approved 2026-12-01 ("okay to all, implement"). In git at the close commit's parent: `.plans/implementation/36_runs_control/`, `37_command_groups/`, `.plans/design_plans/17_runs_control/`, `18_command_groups/`.
- **Commits:** 36: `e2e6d18`; 37: `4093dd7`; after them on your word: `3d8cd01` (recent runs first, V489); plans `45b5429`, `3f93e71`. Review fixes: `102eb7b`.
- **Built:** `runs --jobs JOB M --force` sheds the least advanced points back to the run's todo (V484, `stopping.py`); `runs --clean` with `--older`, `--all`, `--state`, `--plan` (V485); the grand queue, `run --queue`, `runs --queue-slots K`, `runs --merge Q1 Q2` (V486); the command groups `utils`, `u-res`, `u-rec`, `u-lib`, `u-env`, the moved names hidden aliases until 2027-01-01, 689 spellings in code, tests and docs (V487, `groups.py`); `u-lib archive` and `reinstate` (V488, `archive.py`).
- **Suites at the review**, each alone, your sweep of a real study running on other cores (load about 37) and no other pytest: fast at `fed075e`, 14 min: 6 failed, 3895 passed, 3 skipped; the six are I-207's palette floors. Slow at `102eb7b`, 31 min: 159 passed, none failed.
- **Review** (stage 4, by the session that built the rounds, on your order; the fresh session waived as at rounds 25–35). Read both rounds' notes, issues and logs, and the diffs, riskiest first: the grand queue's waiter and slot count, the shed loop in `run_points`, `archive.py` whole, the clean selection, the parse. Probed: a crafted archive against scratch folders; reinstating over an existing report; mypy and ruff as `make check` runs them; the grouped CLI with an option before the group, a group's `-h`, an alias's `--help`, `heimdall library` bare. Not proven by a run: `--force` and the grand queue on a real study (their tests use real processes on scratch tools). **Three findings:**
  - **a crafted archive wrote outside the work dir**: a chain of links, each inside `records/<A>/` as a path, led a file out (probe: a file in the work dir's parent). Fixed in `102eb7b`: a member under one of the archive's links, and a link through another, are refused; nothing is written through a link the target holds. Three tests, each failing on the old code.
  - **mypy failed `make check`** on `runs.py:722` (round 36's issue, found by rounds 25–35's review): fixed in `102eb7b`.
  - **reinstating overwrote an existing report** in `reports/<A>/`: as the gate approved (Q9 names records and results), against its "no merging": I-210, your decision.
- **Filed:** I-210, I-211 (the aliases' removal, 2027-01-01), I-212, I-213 (design 18's two later plans); a line in I-143 (`--merge`); I-147 respelled.

### Rounds 25–35, matplotlib only, and the recipes of 2026-12, 2026-12-02 (stages 3 to 5)
- **Source:** design plan 16 (approved 2026-11-30): P4 (round 25), P6 § A and § C (26), P5a–P5e (27–31), the catalogue's picks C1–C9, R1, F1, F5 with H6 (32–35); the developer's request for newer releases. In git at the close commit's parent: `.plans/implementation/25_*` … `35_*`, `mpl_common.md`, `.plans/design_plans/16_mpl_only/`.
- **Commits:** `3d8cd01` … `46e9ef7` (`git log 3d8cd01^..46e9ef7`), then the close. Late on the developer's word: `b6af947` (landscape mean, worst, corner, csv). Review fixes: `de31491`, `46e9ef7`.
- **Built:** no pyplot, one tick grammar, embedded fonts, native titles, a log ratio pad (25); the bar graphs in a pool, `bars.py` in four (26); edge labels, grids, categorical and integer axes (27); the legend's gap, scale, fills, stacks (28); Rivet's reference data (29); `[[plot.pads]]` (30); `[[plot.fits]]` (31); canonical pages (32); sweep colours (33); the tuning landscape with mean and worst beside the best and its matrices in a csv (34); each page's numbers and its working file (35). Recipes: the releases of 2026-12-02 (ROOT 6.42.00 among them), unbuilt, their archives pinned; iminuit a framework package.
- **Copy:** round 26's stats stage 207 s → 144 s, bar files byte-identical; round 33: 0 pages changed (no page of the copy has more than 7 curves); round 35: 0 of 2952 drawn files changed, 492 `numbers.csv`.
- **Suite at the review** (`7edb13d`, alone, 25 min): 13 failed, 4044 passed, 3 skipped. Six were the recipes' (`test_stack_build`), fixed in `46e9ef7`; the rest known: the palette floors (I-207) and I-178. At the close (`606a6ad`, alone, 31 min): 6 failed (I-207's six), 4054 passed, 3 skipped; I-178 passed. After the close, on your word: `2a39f55`, the side curves marked once, at their lowest loss.
- **Review** (stage 4, by the session that built the rounds, on your order; Q2's fresh session waived). Read every round's notes, issues and logs, round 35's readers, round 34's stamp, round 33's paging, the recipes and the stack digest; probed what lists `plots/<set>/`, the copy's curve counts, `stack status` before and after the recipes, ROOT 6.42's apt and Homebrew names, mypy. **Five findings, each fixed:** a report took `<page>.working.<fmt>` for a page (`de31491`); 8 archives unpinned and 6 stack tests failing (`46e9ef7`, each archive downloaded once on your yes); `base = "system"` lacked ROOT 6.42's gl2ps, nlohmann_json, xxhash, and the Mac pcre2 and ftgl too (`46e9ef7`); the landscape's side best counted vetoed points (`b6af947`); a recipe comment wrong on vdt (`46e9ef7`). Said, not changed: nearly every built package reads `changed` in `stack status`. Unproven until built: I-209.
- **Filed:** I-207, I-208, I-209; a line in I-178; mypy's `runs.py:722` in round 36's issues. Closed: I-168 (pool built, `bars.py` off `LEFT`, figure reuse declined as V490, one format declined by Q14).

### Rounds 22–24, matplotlib only, 2026-12-01 (stages 3 to 5)
- **Source:** design plan 16 (approved 2026-11-30): § B and P4.1 (round 22), P0–P2 (round 23), P3 (round 24). The rounds are in git at this entry's commit's parent: `.plans/implementation/2{2,3,4}_*/`, with design 16's P0–P3 files.
- **Commits:** 22: `7d11c97`, `0f02ed4`, `c407859`, `a0257c1`, `d94b373`; log `3d2384c`. 23: `c090626`, `16d44d7`, `aeae42f`, `f75c3a2`, `0e9490c`, `fc6f84e`, `8dee026`, `7e77184`, `c4bc68f`, `dbcea08`, `82b5b84`, `e462fd5`, `a6a2ba6`, `412d7cc`, `1c575e5`; log `4ee0eaf`. 24: `a0899ce`, `b323977`, `21d48a4`, `10367ed`, `7679890`, `f549f18`, `1d3d8af`, `da0dfdb`; after it, on your "resolve all": `fd20973`, `3d2cf28`, `2cdef62`, `67e3d15`, `6634b1a`, `9b5a5db`, the crystallise `27565fd`, `5129b3c`, `d611c72`; logs `c94301c`, `0705995`, `8222b5b`.
- **Built:**
  - `[stats] bars` and `--no-stat-bars` (plot, stats, report): tables and summary without bar graphs, the switch in the stamp (V468); mpl's pool bounded by the process's affinity and `[plot] workers` (V469);
  - Paint's answers frozen in `tests/golden/paint/` (88 pages); `framework/plot/engine/`, Paint's arithmetic in Python, equal to Paint's on every golden and on the copy's 492 pages (V470); mpl and the statistics on it; PDF and SVG without a date, so a page redrawn is the same bytes;
  - Paint retired: `[plot] backend` an unknown key, pages at `plots/<set>/`, Paint's sources, tests and the ROOT merges deleted, `overlay` on uproot, the style in `framework/plot/style/` (V473–V476); style bounds refused at `check` (I-195); one metric source (V477, I-148); the stable docs crystallised.
- **Copy compared** (round 23's ⏸, your word): all 984 mpl pages byte-identical, the three sets' `statistics.csv` byte-identical; the engine 0.6 s for 492 pages' numbers against Paint's 67 s.
- **Suites at the review** (`d611c72`, each alone; no other pytest): fast 3586 passed, 3 skipped (6 min 48 s); slow 123 passed, 1 failed (26 min 5 s), not clean: from 16:54 another session's uncommitted edits (`stages.py`, the Rivet tool, CLI files) were in the checkout, and the one failure, Herwig's point folder missing in `test_three_generators_one_page_per_spectrum`, ran while they landed, with your run in another work dir holding 24 Rivet processes (load 47). It passed alone at once. To rerun on a quiet tree: I-206. (Earlier rounds' slow counts, 181–186, held Paint's tests, deleted in round 24.)
- **Review** (stage 4, 2026-12-01, by the session that planned the rounds, not one that built them). Read: the three rounds' notes, issues and logs; the diffs of the bars switch and its readers, the pool, `stats/table.py` (I-148), `house_clean.older_drawings`, `overlay`. Probed: `--no-stat-bars` parsed on plot, stats and report and reaching `measure` through `cli.py:431`; `[stats] bars = false` and the flag each turn bars off; `_cores()` under `taskset -c 6-7` gives 2; ROOT is in the stack, so the PyROOT overlay test runs, not skips; a grep for Paint and ROOT plotting left only comments citing deleted files as history. **Verdict: one low finding, the slow suite pending (I-206):** a ROOT input to `overlay` no longer voids by `min_entries` (I-205; the old overlay read `__entries`, `835d461:framework/runner/overlay.py:55-56`). A fresh session's review of `7d11c97..d611c72` is still possible.
- **Filed:** I-205, I-206; a line in I-200 (`recipes/base.toml:45`); round 23's ratio note carried into round 25's plan. Closed: I-148, I-162 (moot), I-195.
- **Carried to round 25:** mpl's ratio pad draws asymmetric errors, the engine's ratio is symmetric (its plan's Found).

### Round 21, the records, 2026-11-30 (stages 3 to 5)
- **Source:** the records audit (R1–R21, with its volume file) and I-203, I-197, I-184, as the design plan `15_records` (approved 2026-11-30, two gates). The audit, the plan and the round are in git at this entry's commit's parent: `.plans/audits/records/`, `.plans/design_plans/15_records/`, `.plans/implementation/21_records/`.
- **Commits:** `b71f6f4` to `b807da5`, 31 commits. P1 `b71f6f4`, `3415609`; P2 `d24b0ac`, `002ef90`, `55e9e04`, `f6ed6f6`, `c3b0936`, `566f796`; P3 `cdef609`, `f032a64`, `24c7924`; P4 `8fa3a62`, `36acca4`, `844aea7`, `15bf0f7`; P5 `3f1a2be`; P6 `98bab9f`, `8274ec6`, `139dd4a`, `669bc2a`; P7 `4ccfcd0`, `68ed853`; P8 `c749c2a`, `c16cd58`.
- **Built** (the live docs since merged into `internals/events.md`, `provenance.md` and `runner.md`):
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
- **Off-plan decisions awaiting your yes:** in § Off-plan decisions above.

### The config forms, rounds 01–04, 2026-11-30 (stages 3 and 5)
- **Source:** I-201, the developer's eight suggestions of 2026-11-29, as the design plan `14_config_forms` (approved 2026-11-30; in git at this entry's commit's parent, `.plans/design_plans/14_config_forms/`, the rounds beside it in `.plans/implementation/0{1..4}_*/`).
- **Commits:**
  - 01 runs and assignments: `a08c416`, `b087d4d`, `fbc04ef`, `526630a`, `f9fb6c7`, `459f69a`; log `22576cf`.
  - 02 library modes: `deb94e6`; logs `22576cf`, `ce4b7d4`.
  - 03 one grammar: `01204a3`, `af57940`, `90b6bc8`, `a5ab0c3`; logs `ce4b7d4`, `5f354d2`, `7e77a88`, `7943a27`, `af6d69e`.
  - 04 names and identity: `59c2ae7`, `19b63c5`, `49512f0`, `f71ff6c`, `624e5a2`, `795861f`, `12ac6ae`, `57c93cf`, `a451c24`, `f42c6f9`; logs `af6d69e` to `72303b9`.
- **Built** (the live docs since merged into the stable pages):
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
- **Off-plan decisions awaiting your yes:** in § Off-plan decisions above (V462 accepted 2026-12-01).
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
- **Off-plan decisions awaiting your yes:** in § Off-plan decisions above.

### The reviews of rounds 01–12, 2026-11-29 (stage 4)
- **Source:** I-179, and I-138's sweeps folded in (the wrap-up's Q2, Q3). Five sessions that implemented none of the rounds, from the briefs of the wrap-up plan (in git at round 13's close's parent, `.plans/design_plans/13_wrap_up/00_Plan.md`); briefs and verdicts in git at this entry's commit's parent (`.plans/design_plans/13_wrap_up/reviews/`).
- **Suites** (review A, at `8e43556`, each alone): fast 2908 passed, 11 skipped; `tests/integration -m 'not slow'` 206 passed; slow 182 passed. A user's sweep in a real study's work dir ran meanwhile (load 45–52).
- **Held:** no identity or seed moved over rounds 06–11 (193 fixture points, the seed forms too); round 11's cuts are moves (AST, and 111 drawn files byte for byte old against new); the figure classes keep every single-fault rule; every look key is drawn by both backends; a late watcher's snapshot equals an early one's; the queue keeps its order under four asks at once; the legacy gate catches a 5 % shift.
- **Verdicts, all not sound:** A (03, 05, 10) four medium, five low; B (06, 07) two medium, one low; C (08, 09) one medium, four low; D (11, 04) one medium, five low; E (01, 02, 12) one high, one medium, four low. Filed as I-186–I-200 and lines in I-25, I-148, I-166, I-183. The high one: a `--priority` ask overwrote a pending cancel, and the cancelled job ran (I-186).
- **Settled at the close:** I-25's `[file].master` is live (the text was wrong); V436 rewritten to the code, on the developer's word (Q18); compares once a job, `cluster --plan` writes nothing, an old `tag` file refused (Q17, Q19, Q20).

The earlier rounds' records (round 12, the restructure rounds, the Prompt audit's rounds, Grand Ranking, canonical cards, round 1) are in git: `git show 85ce241:.plans/Notes.md`.
