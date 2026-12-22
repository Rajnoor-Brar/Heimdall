---
id: live-overhaul-decisions-64
summary: the overhaul's decisions made by round 64's implementer (plots, the late stages, the readers, the drills), awaiting the developer's yes
affects: runner, plots, verify
---

# The overhaul's decisions, round 64

What round 64's implementer decided off its plan, numbered as the decisions are; each is what the code does now, and awaits the developer's yes (.plans/Notes.md). Earlier rounds' are in [overhaul-decisions](overhaul-decisions.md) and [overhaul-decisions-63](overhaul-decisions-63.md); [overhaul](overhaul.md) and [overhaul-readers](overhaul-readers.md) say what now holds.

**Decisions** (round 64, made by its implementer, 2026-12-20):
- V681 · In the Watch tab, `l` on a worker or point row opens that task's logs, and folds the staff's log elsewhere. The log screen starts at every criticality (a tool's lines are `info`), `+` and `-` move it; `runs -l` takes `--crit`, default `info` (`core/ui/app.py`, `core/ui/screens/logs.py`).
- V682 · `painter/` holds what draws and reads no plot TOML (today's `plot/engine`, `plot/mpl`, `plot/figures` but the summary, `plot/scale.py`, `draw/`); `plots/` the rest, each piece of which imports `painter/` or the errand (today's `runner/plot*.py`, `plotdoc`, `look`, `stats_pages`, `statstable`, `progress`, `measure*`, and the summary as `plots/summary/`). The style TOMLs are `schemas/style/`; `status.py`'s text helpers are `core/primitives/textlog.py`. `painter.figures.views.look_of` takes `layout_of`, so painter never imports plots.
- V683 · `reports/` sits a layer above `plots/` (pyproject's import contracts), since a report reads the plot document and its stages.
- V684 · The plot checks are handed to `planning.build_plans` as `checks` (`before(errand)`, `after(errand, configuration, plans)`), called where today's `session_plan` calls them; `run` and `--plan` pass them, a worker's `planned_run` none (the launch checked).
- V685 · `heimdall stage stats|plot|report` (`core/cli/late.py`, today's `stages.py` from `write_documents` on) plans the Run again, writes its plot document and runs that one stage over every point: a launch's `--points` narrows what runs, not what the Run draws. The report waits for the whole Run: until every point is finished, whichever launches ran them, it is skipped with the points named (`report: skipped, 2 of 8 points are not finished: …`), and the launch that finishes the last one builds it. A report asked for by its own command is built from what there is. Its progress is 0/1 then 1/1; the drawing lock names its holder by pid and Run AER.
- V686 · *Its sync half replaced in round 66: a stage job of its own ([overhaul-slurm](overhaul-slurm.md)).* `--plan` prints today's plot line.
- V687 · A statistics stamp hashes the stats code's text, and a copy's text differs (its imports), so the new tree's stamps and bootstrap seeds differ from `main`'s; at the switch every study's sets are measured again on their first drawing. The Demo's comparison masks digests and holds numbers to 1e-5 (`tests3/products.py`).
- V688 · The overseer writes the Run's `points.json` once the points are through and again at the end, from the Run planned again from its `configs/`, naming the work dir's errand file; a failure is a Warning `run.manifest_unwritten`, never the run's.
- V689 · A tool's outcome carries the cross section it reported (`ToolOutcome.sigma`), which `show` reads.
- V690 · A point's attempts are its tries in `work.db`, in today's attempt shape (`done` read as `ok`); `log AER` is each launch's `attempts.jsonl` lines, then its staff's lines, info and above; `status` takes a point's last failed or stopped try from `work.db`; `runs` with no flag lists every Run found until round 66's registry.
- V691 · `results` stays `core/tools/results.py` (rank 3), `runner/results.py` its shim. `utilities/diff`, `archive`, `reproduce`, `fetched`; `house_clean`'s clean part in `core/offices/clean.py`; `log_target` in `core/tools/targets.py`; `retrieve` and `site init|send|do` move with the offices (round 65).
- V692 · The new records change four rules: `clean` removes a stray `points/<p>/` only with `--records` and never `logs/`; an archive keeps `logs/attempts.jsonl` but leaves the logstreams out unless `--with-logs`; `unify` refuses a Run whose last launch has no `end` line and renames the copy's `work.db` `meta.aer`; `reproduce` runs the point through the new staff, stages `pre,points,combine`.
- V693 · `<site>:A/E/R` is read in place by the readers alone (`status`, `show`, `log`, `u-rec`, `u-lib`), never by `run`, `staff` or `stage`.
- V694 · The drills live in `tests3/drills/` (`forge/` is ignored by git), each at `[slurm] sizes = [6]` and `errand.threads = 1` (the Demo's point asks 6 cores), a 4 s lease and `lost_after` 60 s.
- V695 · The emulated Slurm has `scancel --signal` and `scontrol requeue`, and a job keeps the environment it was submitted with, as Slurm keeps it for a requeue.
