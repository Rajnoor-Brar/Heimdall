---
id: decisions-run
summary: why a run plans and records as it does: records, logs, serials, stages, the command line
---

# Decisions: a run

The full account of each is at tag `docs/pre-rebuild`, in `docs/07_Record.md`.

- **V23** `.complete` and provenance live with the record, not the products. Overturned V14. Layout now per V157.
- **V74** `heimdall plot` and `heimdall u-res overlay` each take only their own options; housekeeping commands and the Python kit.
- **V111** Provenance across two repositories: each revision and dirty flag, Heimdall's and the work dir's.
- **V132** Work-dir output is split by lifecycle, with a point lock. Layout now per V157.
- **V149** A run keeps little unless told: a finished point's working folder is trimmed.
- **V157** One `records/` tree; points in `points/`.
- **V158** A run's snapshot: a record is a config, and pages come from what was recorded, so a run replots after its cards change.
- **V195** What a run saves is clean: each line a tool prints is cleaned before it is matched, shown or saved.
- **V200** Every attempt is recorded with its cause, and the run's constants too.
- **V201** A digest of every tool's output: head, tail and every matched line. `--logs` had been 90–99 % counters.
- **V202** `run.jsonl`: a run's own log in its record; `heimdall log`.
- **V203** `filters.toml` gains new kinds; a failed tool is asked for its reason.
- **V204** The plot stage's failures are logged the same way.
- **V223** A Run may carry a tag; it distinguishes Runs when drawn together.
- **V234** A combined run's plot stage and a listed row's curve order no longer crash.
- **V235** A resume reads the last record's config snapshot, never the live `configs/`; a missing or unreadable one refuses with the command to run by hand.
- **V242** `heimdall show` reads the record alone and recomputes nothing; σ is what the tools reported. `heimdall log` stays as the shorthand.
- **V243** Record formats are one number for the record files together. `records upgrade` stamps files only, the layout moves staying `migrate --layout`'s; every reader that acts on a record checks it, `show` does not.
- **V322** A chain chosen by a quantity puts every tool its values can choose in the baseline, so a change to a tool's base card changes the baseline of a configuration that fixes the quantity to another tool.
- **V323** `serial = {}` is `append_last`; the mode is a configuration's, inherited like the serial, so a configuration's table replaces `[errand]`'s whole.
- **V324** `config/` is written before `pool_points` and the points.json, and a cluster's submission writes it, so a point that fails, or runs on a node, has its record of what it was given.
- **V325** `[writes.<tag>].card` holds the lines of the point's swept values alone (an entry whose origin is `[quantities.<swept>]`); the runner's other lines are `[given.<tag>].runner_lines`.
- **V326** The newest of several matching Runs is the one whose baseline.toml was written last.
- **V327** S7's changed points need no new code to run in place: a stale point runs in its folder, and `library.link` replaces a link to another entry; only the count is new.
- **V328** `records upgrade` records a Run from its snapshot alone, with the identities its points completed with, so a point whose inputs changed since is counted changed, and runs again in place, on the next run.
- **V329** The covering set is greedy (the point adding most unseen (quantity, value) pairs, the lowest index on a tie); a line only a combination of values writes is caught at that point's start, not in configuration.
- **V330** A card rejected at a point's start is the attempt's cause `card`, like `prelim` a cause with no tool blamed.
- **V332** `--only pre`/`post` naming a stage a configuration has not is refused in configuration for a run of one configuration; in a sweep of runs that configuration is skipped, as before. Under V411, `--stages pre` or `post` alone.
- **V333** A worker executes its Run's `config/`, never today's `configs/`; a point whose identity is not what configuration recorded fails at its start, cause `changed` (like `card`, no tool blamed), rather than running on new inputs in a Run configured for the old.
- **V334** `--resume-queue` relaunches every lost run that has its Run's `config/` from it, what was configured, whether it had begun to execute or not; today's `configs/` only for one with none recorded.
- **V335** A cluster job executes its submission's Run as configured (`heimdall run <A>/<E>/<R> --as-configured`), not the config file by path; the submission's entry is begun at acceptance, before `sbatch`.
- **V336** `paths.find_work` is memoised a process, keyed by its start and `$HEIMDALL_WORK`; what makes or renames a marker forgets it (`paths.forget_work`).
- **V338** The question is asked in `build_plans`, between `choose` and the plan, so the plan is the answer's (its folders, its complete points); `configure` carries the answer (`Configured.answer`) to the worker's argv and `commit` does the removal.
- **V339** An answer given (a flag) where no question is asked is no error: a command line that answers it in advance runs alike whether or not the Run has other points.
- **V340** `--serial-seen` fingerprints the Run's `config/` points as written at acceptance, so the worker refuses only when another command rewrote the Run between acceptance and its start.
- **V341** The question lists no changed points: they run again in place on `o`, and are said by the line a matching Run says.
- **V342** A reader of a config takes the Run of its baseline, so a plot after editing a config back draws the Run made with those inputs; where none matches, the file's last Run, said, rather than the largest number, which another file's run may hold.
- **V343** "This file's last" is by the snapshot's `config` name and its time: a Run another config file made under the same folder is never drawn for this one.
- **V344** `--why`'s nearest counts a tool's parts one by one, so a changed executable and a changed base card are two differences.
- **V345** `heimdall u-rec diff` compares `config/`'s `point.toml` only when both Runs have it for that point; one of each falls back to `identity.json` for both, never one against the other.
- **V346** A whole clean keeps an older serial's logs: with the runner numbering Runs by baseline, an older serial is a Run the config may go back into, not another configuration's leftovers.
- **V407** A job's stages are units with one outcome each (done, failed, halted), walked in order; only a failed `pre` stops the walk. `stages.py` never imports `cli`.
- **V410** `[errand] stages` is the one key that chooses a run's stages; the per-configuration set pick stays, as `draw`, since sets are defined once for a file and drawn by the configurations they fit. A per-configuration list of measured sets is gone: `[stats].sets` says it for the file.
- **V411** One selector: `--stages` replaces the default, never adds to it, and each of `plot`, `stats` and `report` runs its own stage by default, so a command does one thing unless told more.
- **V413** `-D` is the override's one spelling, declared once with one help: `--set` meant both an override and, on `rank`, a set, and was declared seven times.
- **V414** `plot --keep style` is checked against plot's own words in `main`, never handed to a run's keep words, which refused it.
- **V415** `--plan` and `--yes` are the one look and the one confirm; each command's default is as before, so a rename changes no behaviour.
- **V416** `doctor`, `make` and `status --stack` fold into `stack doctor`, `build` and `stack status`: one noun for the stack, one command for make, and nothing said twice.
- **V417** One renderer for the listings' JSON (`house_render.render`); on a terminal, `runs` and `status` keep their blocks (a run's commands, log and colours, which a table would drop), and `tools` and `stack status` are its tables.
- **V434** `--plan` writes nothing, a missing plot document included: it is said as one it would write and left out of the plan, not built in a scratch place to plan from, so a dry run of a work dir writes nothing there (round 08's wrote 42 documents).
- **V435** A points-only run writes its snapshot: it ran the Run's points, so the Run is its; only a cluster's points tasks skip it, where the submission wrote it and N tasks would write it at once.
- **V436** A point whose library entry another point of its run shares waits for the entry's lock, whoever holds it, this run or another session (2026-11-29), and then comes from the library: never skipped half-made. A point with no twin keeps `wait_held`'s rule.
- **V441** A queue ask never replaces a pending one: the writer is refused, try again after the poll. A second slot would change the ask file's format, and a 5 s retry is cheap; `prioritise` already refused so.
- **V442** A full disk is said, not traced: it is the user's to clear, and the file it stopped on is what they need to know.
- **V443** A free-space floor, `[disk] free_gb`, default 1 GB, refuses a run or a drawing before it writes: a part-written run on a full disk costs more than a refusal. It is the machine's (one disk, one setting), not a work dir's.
- **V444** A set's stamp goes out first and in last, and each of its files is written whole: `measure` keeps a set by its stamp, so a stamp left over a torn pair would keep it.
- **V447** A run's id is its first attempt's, and a resume or an `--again` adds an attempt to it: one run, one name, however often it is paused or repeated. No second id (a UUID) is made: the first attempt's id is already unique.
- **V465** `points.json` names `products`, `results` and `output` relative to the Run's folder in its own tree, and every record file is format 3 (gates A, B); `roots` keeps the absolute folders for post tools, which Heimdall never reads (gate J).
- **V466** `fileio` is the one writer and reader of records, at rank 0 with nothing of the runner imported, so every rank may use it.
- **V467** `status.jsonl` holds one run, as `run.jsonl` does (I-184): the runs before it are in `log/` beside it, named `status-<t>.jsonl`, cut by `[run] log.runs`.
