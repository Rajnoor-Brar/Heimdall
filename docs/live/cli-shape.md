---
id: live-cli-shape
summary: The command line has one spelling for each thing it does: -D overrides, --sets picks sets, --plan looks, --yes confirms.
affects: everyday, tools-overview, glossary
---

# The command line's shape (live)

## Now holds

- `-D KEY=VALUE` (or `--define KEY=VALUE`) overrides one value for this command, in the file's own names (`-D errand.events=100`), repeatable. It is on `run`, `status`, `clean`, `check` and `cluster`, declared once (`cli_parse.add_overrides`), and read as `args.overrides`. A Run's snapshot keeps the overrides it ran with, and `reproduce`, a queued run and a cluster job are handed them as `-D`.
- `heimdall rank AE|AER --sets NAMES` ranks those sets (comma-separated), as `plot` and `stats` take it; left out, every set found. `rank` takes no abbreviation of an option, so `--set` is unknown there too.
- `--keep WHAT` is one flag, declared once (`cli_parse.add_keep`), on `run`, `cluster`, `plot` and `stats`; each takes its own words (`cli.KEEPS`): `logs`, `journal`, `work`, `cache` on run and cluster, `cache` and `style` on plot, `cache` on stats. A word another command takes is refused: `--keep style is plot's`. `--logs` and `--journal` stay as run's shorthands.
- `--plain` is the top parser's alone, and parses anywhere on any command: plain lines, no live view, no colour, no links.
- `--plan` is the one look: on `run`, `plot`, `stats`, `report` (its sources, sections and figures), `clean`, `library` (prune and adopt's default made explicit; with `--yes` refused), `cluster` (the job scripts and sbatch lines, nothing submitted) and `build` (`make -n`), each with what it would do and nothing done. `plot`, `stats` and `--keep style` with `--plan` write no plot document either: a Run (or an errand's across document) that has none is said, `plot: would write <its plot.toml> …`, and left out of the plan (V434). `--yes` is the one confirm, on `clean`, `library`, `setup` and `bifrost`; `--list` lists, on `recognise` alone.
- A target is named by G3's words: `AER` one Run (`rank`, `diff`, `tag`, `show` and `log` as `AER[/POINT[/TOOL]]`), `AE|AER` either (`plot`, `stats`, `report`, `rank`), `CONFIG` an errand file (`run`, `check`, `cluster`, `clean`; `status` takes `CONFIG|AER`), `JOB` a job. No metavar is `RUN` or `RECORD`; the help sentences are `cli_parse.AER_HELP`, `AE_HELP` and `TARGETS_HELP`. The glossary has AE and AER.
- `heimdall rank <A>/<E>/across` ranks the errand's own statistics, as `plot` and `stats` name that document.
- `--points SEL` filters, with one help (`cli_parse.POINTS_HELP`): on `run` and `cluster` the points run, on `plot` the members every set draws (`heimdall plot <AER> --points 1,2`). The page set it once made is `plot --sets points=SEL` (last in the list): one set of those points, in SEL's order.
- The machine's commands live under their nouns: `heimdall stack doctor [--quick] [--record] [--matrix]` checks the stack, `heimdall stack status` lists each package's version, and `heimdall build [--framework] GOAL…` makes any goal (`docs`, `<path>/<X>.exe`), with `--plan` as `make -n`. A work dir's `heimdall build` with no goal first says what it makes, on stderr, from `make -s list` (nothing compiled): `build: 3 module program(s) and 2 Rivet plugin(s), make -j 6; what is up to date is not made again`, then make's own lines. A first build of an example's plugins takes minutes, and make gives no total.

- The run path reads a `RunRequest` (`framework/runner/request.py`), frozen, built once by `RunRequest.of(args)`; a worker's execution from its Run's config/, a look's passed-over `[heimdall.run]` keys and a cluster's planning vary it by `dataclasses.replace`. A command that plans as `run` does builds one: `RunRequest(config=…, overrides=(…))`.
- The run's orchestration is `framework/runner/session.py`: planning (`build_plans`), the refusals, `run_command` (each configuration's stages), a worker of its own, the queue and its commands. It never imports `cli`. `relaunch_entry` and `resume_queue` stay in `cli`: they parse a recorded command line with today's parser.
- `_main` calls `HANDLERS[args.command](args)`: `cli.HANDLERS` holds each command's handler by its name, and the parser binds none, so it needs no command's module. A test patches a handler in `cli.HANDLERS`, and a moved name where it is looked up.
- `--json` on `status`, `runs`, `ls`, `library list`, `tools` and `stack status`: a list of objects, one per row, keyed by the columns (`house_render.render`; a non-finite number is null). The keys: `status` (a row a stage) `config`, `configuration`, `run`, `tag`, `running`, `point`, `state`, `when`, `size`, `why`; `runs` `number`, `id`, `kind`, `host`, `work`, `config`, `configurations`, `records`, `state`, `started`, `ended`, `points_completed`, `points_total`, `points_failed`, `queue`, `queued_to`, `pid`, `log`; `ls` (a row a configuration) `config`, `run`, `sweep_runs`, `configuration`, `runs`, `about`, `error`; `library list` `assignment`, `entry`, `coordinates`, `events`, `seed`, `complete`, `made_by`, `linked_by`; `tools` `tool`, `from`, `category`, `status`, `packages`, `folder`; `stack status` `package`, `version`, `how`, `folder`. `show`, `diff` and `rank` keep their own.

- The command set, each in one form: `run`, `plot`, `stats`, `report`, `rank`, `overlay`, `diff`, `runs`, `cluster`, `status`, `show`, `log`, `tag`, `library`, `clean`, `check`, `ls`, `explain`, `help`, `context`, `docs`, `where`, `setup`, `tools`, `build`, `stack`, `image`, `bifrost`, `recognise`, `reproduce`, and the aliases `watch` and `stop`; the shell's verbs `refresh`, `quit` and `cd` aside (`test_the_command_set`).
- `heimdall run --help` says the two ways a sweep of runs goes: on a terminal (or `--detach`) a queue, a job, an entry and a log a configuration; with `--plain`, a pipe, cron, a Slurm job or `HEIMDALL_DETACH=never`, one process, one job and one entry (`session.py`, `session_queue.live`).

## No longer holds

- `--set KEY=VALUE` on any command: an unknown option. `rank --set SET`: an unknown option. `--dry-run` on any command, and `report --list`, `rank --across`: unknown options. `plot --points` as one set of those points: it filters every set now. `heimdall doctor`, `heimdall make` and `status --stack`: no such command or option, answered as any unknown word is (no table of moved commands, round 12) (the stack builder's own `stack build --dry-run`, a script's flag passed on, stays).
- A work dir's first `heimdall build`, after `setup --example`, shows make's lines and no total.

## Decisions

- **V434** `--plan` writes nothing, a missing plot document included: it is said as one it would write and left out of the plan, not built in a scratch place to plan from, so a dry run of a work dir writes nothing there (round 08's wrote 42 documents).

- **V417** One renderer for the listings' JSON (`house_render.render`); on a terminal, `runs` and `status` keep their blocks (a run's commands, log and colours, which a table would drop), and `tools` and `stack status` are its tables.

- **V416** `doctor`, `make` and `status --stack` fold into `stack doctor`, `build` and `stack status`: one noun for the stack, one command for make, and nothing said twice.

- **V415** `--plan` and `--yes` are the one look and the one confirm; each command's default is as before, so a rename changes no behaviour.

- **V414** `plot --keep style` is checked against plot's own words in `main`, never handed to a run's keep words, which refused it.

- **V413** `-D` is the override's one spelling, declared once with one help: `--set` meant both an override and, on `rank`, a set, and was declared seven times.

## Stable pages need

- Done with round 05's last step: no stable page names a removed spelling (`--set`, `--dry-run` but the stack builder's own, `heimdall doctor`, `heimdall make`, `status --stack`, `rank --set`, `--across`, `report --list`), and V119 names V416. What is left to crystallise is this page's Now holds and Decisions.
