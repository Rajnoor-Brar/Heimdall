# Audit of `Prompt.md` (restructure): index

Written 2026-11-16. **Stage 1 (source)** of `docs/rules/work.md`: each item of `.plans/Prompt.md` read against the code at `fc70439`, each finding with a severity, a verdict, the issue it overlaps and the check that would close it. No code was changed and nothing is committed. Next: the gate below, then design plans for what the developer picks.

**How it was read.** From the code, not the docs (as `work.md` § Auditing asks): `cli.parser()` and `_main` against the handlers; the schema (`framework/schema/`) against `config.py`'s checkers; `base.toml` against both backends; the queue's code against its tests; `Issues.md` for overlaps. Four claims were proven by running throwaway scripts against the code (none kept): the queue fork (3.1), `stop` on a queued run (3.6), the live view's height (4.1), the dead-code sweep (7.3). The machine's own Python was used, which has `rich` but not `tomli_w` (stubbed for 3.6); no stack, no suite, no drawing.

**Where this is.** The prompt says `.plans/audit/<slug>`; `work.md` says `.plans/audits/<slug>/`. This follows `work.md`.

## The files

| File | Prompt item | Findings |
|---|---|---|
| [01](01_Stages.md) | run, plot, stats, report independent but coordinated | 5: the stages call each other; ten switches decide which runs |
| [02](02_Commands.md) | decommissioning commands; the CLI's shape; `plot RUN [toml]` | 7, and a proposed set of 30 commands for 41 |
| [03](03_Queue.md) | `--priority`, `prioritise`, the queue's line; stop and forget | 7: two proven defects, two designs, the verb table |
| [04](04_Watch_Progress.md) | watch with many points; progress tracking | 4: one proven, one confirmed |
| [05](05_Backends.md) | mpl and root alike; matplotlib's features; palettes | 4: mpl refuses 29 of 40 style keys |
| [06](06_Config_Schema.md) | schema vetting; scorched earth; TOML layout; logic as data | 6 |
| [07](07_Code_Health.md) | file size; recomputation; dead code; chains; boilerplate | 6 |
| [08](08_Vocabulary.md) | vocabulary | 8 |

## What matters most, in order

1. **`stop` on a queued run does nothing** (03, 3.6, proven): `runs -i` offers it, `cmd_stop` cannot find the waiter, so only `forget` and `dispatch` act on a queued run.
2. **Two runs queued to one run start together**, while `runs` shows them as places 2 and 3 of one line (03, 3.1, proven).
3. **The live view loses its keys and its bottom points past about five running points** (04, 4.1, proven on a 24-row console).
4. **The statistics count is done before the slow part begins** (04, 4.2): the count reaches its total, then about six minutes of bar graphs pass with no count.
5. **mpl draws through rivet-mkhtml's `.plot` model and refuses 29 of 40 style keys** (05, 5.1). On the developer's word, mkhtml's look becomes a style preset over a backend that honours every key.
6. **The stages are not units** (01): plot measures, plot can build a report, the report draws, and ten switches in three places decide which runs.
7. **"run", "set" and "points" each mean several things** in the CLI (08, 8.1–8.3), and `stop`/`forget` overlap by state (03, 3.7).
8. **The legacy layer**: two dialects, a rename layer, `migrate`, probes on every command (06, 6.1), against a rule in `code.md` that requires them.

## Contradictions found

- **`code.md` against the prompt.** "A breaking config form: refuse the old form with a hint, and teach `heimdall migrate` to rewrite it" against "no legacy support, scorched earth". The developer's word decides; `code.md` is then changed (Q6.1).
- **The previous audit against this prompt on `stats`.** The Prompt audit of 2026-11-13 folded `heimdall stats` into `plot --stats-only` and retired the command; this prompt wants independent stages. 01 proposes `stats` back as a stage of its own (Q1.1).
- **`runs` offers what `stop` cannot do** (03, 3.6): the code's offer contradicts its own handler.

## The gate

Each question has a recommendation; one more gate at most follows, for questions that depend on these answers.

| Id | Question | Recommended |
|---|---|---|
| Q1.1 | Stages as units (`points`, `plot`, `stats`, `report`), `run` a list of them, `heimdall stats RUN` back as a command | yes |
| Q1.2 | One stage key, `[errand] stages = […]`, and `--stages`; `[errand] plot`, `stats`, `[plot] statistics`, `make_report`, `--no-plot`, `--no-stats`, `--only`, `--stats-only` gone | yes |
| Q2.1 | The command set of 02 (30 commands): `score`, `deck`, `migrate`, `records`, `doctor`, `make` gone | yes |
| Q2.2 | `watch` and `stop` as one-word aliases of `runs JOB watch|stop`, or gone | aliases |
| Q2.3 | `plot RUN… [--with FILE.toml]`, a CONFIG no longer a plot target; `--across` a target, `--style-sync` → `--with … --keep` | yes |
| Q2.4 | `--plan` for every look, `--yes` for every confirm, `--dry-run` and `--apply` gone | yes |
| Q3.1 | `--queued-to JOB` means "last in JOB's queue" | yes |
| Q3.2 | 03's verbs: `stop` (running; followers then start, `--hold` keeps them), `cancel` (queued: out unrun, followers move up), `forget` (out of the list only) | yes |
| Q3.3 | `--priority` and `prioritise` as 03 designs them, `prioritise` an action of `runs` | yes |
| Q4.1 | The live view fitted to the terminal: keys and a summary line always, points shortened to one line each, then "… and N more" | yes |
| Q5.1 | mpl drawn from the page document and `base.toml`; mkhtml's look a preset, `heimdall:mkhtml`; is it the default for `backend = "mpl"`? | a preset, not the default |
| Q5.2 | Which of 05's matplotlib rows to take now: dpi, size, background, pad aspect, ticks, scales, label positions, grids, fonts all; secondary axes later | yes, secondary axes later |
| Q5.3 | Secondary axes: mpl only (and refused for Paint), or both (Paint by `TGaxis`) | both, later |
| Q5.4 | Palettes as `presets/palettes.toml`, named (`distinct`, `rainbow`, `similar`, `mkhtml`, `paint`); which is the default | `distinct` |
| Q6.1 | Scorched earth: old keys are unknown keys, no rename tables, no `migrate`; `code.md`'s rule replaced | yes |
| Q6.2 | Old Runs' v2 snapshots: (a) rewritten once by a script outside Heimdall, dry run first (a write into work dirs); (b) refused; (c) a v2 reader kept | (a) |
| Q6.3 | `[plot]` regrouped by object (`[plot.axes.x]`, `[plot.ratio]`, `[plot.output]`), page keys and style keys in one tree | yes, in its own round after Q5.1 |
| Q8.1 | *job* (the registry's, `JOB`) and *Run* (the folder, `RUN`) as two words | yes |
| Q8.2 | The override `--set KEY=VALUE` renamed; to what (`--with`, `-D`) | `-D KEY=VALUE` |

**Assumptions,** for the developer to correct: the real work dirs are still on the machine at `~/Himinbjorg`'s `workdirs.toml` paths and hold v2 snapshots (I-21 says so; not checked here); a rename of a CLI option needs no refusal for a while (scorched earth); nothing outside Heimdall scripts `heimdall runs --forget`.

## Not done here

- Nothing was run on the lab PC: 4.1 on a real terminal, 5.1's look against mkhtml's, 4.3's untimed steps.
- The vocabulary table of 8.6 is a design plan's work.
- No finding was written to `Issues.md`: that is stage 5's job, after the rounds.
