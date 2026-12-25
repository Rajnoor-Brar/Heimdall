---
id: live-test-run-fixes
summary: what the developer's test Runs of 2026-12-23 and 24 found, as it now is: a lost sbatch answer, jobs left, shared library shards, what a stop ends
affects: slurm, slurm-staff, live-runs, scale, failures
---

# What the test Runs found

**Now holds:**
- **An `sbatch` that fails may have queued its job.** Slurm is asked, at once and before each next try, for the job by its comment, `heimdall.<run>.<attempt>.<foreman>`; one found is taken as submitted. While `squeue` does not answer nothing is sent again, and that counts as a try. The launch asks for its overseer's job alike, by its name.
- **At most 8 `sbatch` at once.**
- **A Run's end cancels every job of its names** that is in no row, or whose foreman has not left, with a Warning `slurm.strays`. `heimdall runs -ss` cancels them too.
- **A library shard is made once.** A worker that has its lock looks again: one made since the launch planned it, by another point or another Run, is taken as it is, with an Info `task.shared`. A `--rerun` makes it again once, being older than that launch.
- **A merge links the library shards it reads** before it starts, whichever Run made them.
- **An attempt obeys only what is asked of it.** What was asked of one before it and never read, its overseer killed, goes into that attempt's logs as `asks.left/`.
- **A stop does not wait for another Run's integration.** A task that only waits for a prepare's lock goes back in the queue and costs no try, even when the lock comes free as the stop arrives; the next launch hands it out.
- **A tool has `[runs] first_line` (1800 s) until it first says anything**, or its `stall_after` when that is longer: Rivet says nothing until its plugins are loaded, which takes minutes on a busy shared disk. From its first line on, `stall_after` (300 s).
- **Statistics, plots and reports say how far they are**, by the page: a drawing job of many pages counts each as it is drawn, in the bar, the rate and the ETA. While they measure, the phase is said by name.
- **A plot set none of whose points this Run has is said, by name**, when the plot document is written and when it is drawn; it stays in `plot.toml`. `heimdall rec --keep style` puts back a set by its points' tags, a merged point's static values among them.
- **A foreman with nothing to do leaves**: up, holding no task and none ready, it goes once the others hold as many workers as the work left wants, with an Info `foreman.dismissed`; the last goes with the last task, before the statistics and plots. A foreman lost later is replaced as ever.
- **A stop withdraws the jobs still in the queue** at once, not when the tasks that run have ended; one that starts all the same is told to leave as it joins, and Slurm is not asked again about it meanwhile.
- **A launch asks before it waits.** Slurm and `live/overseer.lock` are asked first. It watches the last overseer's state for `lost_after` only when that one may still be at work: a process on another host, or a job no `squeue` here can speak of. It says so on stderr as it begins.
- **A Run submitted and not begun is `pending` or `starting`** in `heimdall runs`, with its overseer's job, and counts as live: its records are not cleaned. One whose job or process ended before it wrote a state is `lost?`, and says so.
- **A prepare says what it does.** Its tool's own filters read it, its last line stands where a count would, and a worker that waits for another's prepare shows `waiting` with the entry's name. The ETA says how many prepares the points wait for. `heimdall log <AER> <point> <tool>` gives the prepare's lines with the tool's.
- **The ETA is unknown once no point is left to run**, and names the stages after; it said 0 s.
- **`run.beside_live` is a Warning** (2), an Error before: it is on the screen, and in the log from `--log-intensity 3` on.
- **A launch that leaves out a shard already done is refused**, before anything is written: the point, its shards, and `--new-serial`.
- **Rivet is given a folder with the plugins its point uses, and no more**, `run/plugins/<key>/` in the Run's records, links to the work dir's. It opens every library of its path and its own for whichever analysis: 30 before, 2 now, and on a local disk it starts in 0.05 s, 2.1 s before. A point that uses one of Rivet's own analyses starts as before. No identity has it, and `commands.sh` still names the work dir's folder: the products are the same. `heimdall library archive` leaves `run/plugins/` out (I-358): `reinstate` refuses links that leave the archive, and a point makes the folder again as it starts.
- **A worker plans the Run once an attempt**, and is told the launch's options by its overseer: a try after its first read 16 files and opened `work.db` twice, now neither.
- **A foreman starts its workers `[runs] start_every` (0.1 s) apart**, and tries that fail together go back spread out: the first at once, each after it in the same minute after a random wait of up to `[runs] retry_spread` (1 s) for each before it. A worker that joins as its foreman ends is told to leave; it waited 60 s to be killed.
- **The slices of each pair (`duet_slices`) are drawn a job a pair, side by side**, and a last job joins them with poppler's `pdfunite` into the view's one PDF and one CSV: the same images, CSV and page order as one job made. 30 pages took 3.1 s, 8.3 s before. A pair drawn is kept when the drawing is stopped or another fails. Without `pdfunite`, or with one pair, one job draws them all.

**No longer holds:** a failed `sbatch` was taken as no job, and sent again after 1, 4 and 16 minutes whatever Slurm had. A shard that two points share was made by each in turn, over the entry the other's merge might be reading. A Run stopped with `-ss` and launched again stopped once more, on the old asks. Statistics said 0/1, then 1/1. A plot set with no point of the Run left `plot.toml` without a word. Foremen kept their cores through statistics, plots and sync. A launch after a kill slept 60 s without a word, and the Run then read `lost?` until its overseer wrote. A prepare, the wait for its lock and a stall looked alike. A Run submitted again with fewer shards stopped on `CHECK constraint failed`.

**Decisions:**
- **V768** A foreman's job is known to Slurm by its comment, not by a name of its own: the names stay one a size, as a user reads them in `squeue`. Gave up: cancelling the second of two jobs once both are seen, which leaves the cap passed meanwhile.
- **V769** What is shared is settled under the entry's lock, when its worker comes to it. Gave up: one task for a shard that several points need, which would change the graph and still not see another Run's.

**Stable pages need:** `slurm-staff`: submission, the end. `slurm`: what `-ss` cancels. `scale`: a shard shared by points of one Run, and what a merge links. `live-runs`: what a stop ends, `asks.left/`. `failures` (both): `first_line`. `tool-contract`: `[command] loads`. `housekeeping`: what `archive` leaves out, `run/plugins/`. `run-settings`: `start_every`, `retry_spread`.
