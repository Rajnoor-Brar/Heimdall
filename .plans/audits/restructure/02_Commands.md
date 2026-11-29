# 02 · Commands: what to keep, and one shape for each

Source: `Prompt.md`'s title ("decommissioning of heimdall <commands>") and its CLI item: plot acts on a Run folder with only a TOML for its options; `runs` is the good example; a user should not have to remember many commands, their argument permutations and their interactions. Stage 1, read at `fc70439`.

## What holds today

`cli.parser()` (`cli.py:53-498`) declares **41 commands**. `_main` (`cli.py:4186-4333`) dispatches them through 42 `if args.command ==` branches, and `cli.py` reads its options through 126 `getattr(args, "…")`.

| Group | Commands | Note |
|---|---|---|
| A job | `run`, `plot`, `cluster`, `reproduce` | |
| A job's life | `runs`, `watch`, `stop` | `runs` acts through flags: `--resume`, `--again`, `--dispatch`, `--forget`, `--resume-queue`, `-i`, `--jobs` |
| A Run's numbers and pages | `rank`, `report`, `overlay`, `diff` | |
| A record | `status`, `show`, `log`, `tag`, `records`, `library`, `clean` | |
| Errand files | `check`, `ls`, `explain`, `migrate` | |
| Help | `help`, `context`, `docs`, `where` | |
| Machine | `setup`, `doctor`, `tools`, `build`, `make`, `stack`, `image`, `bifrost`, `recognise` | |
| Shell verbs | `refresh`, `quit`, `cd` | handled by `gjallarhorn.sh`; the parser only lists them |
| Retired stubs | `stats`, `score`, `deck` | only refuse (I-26) |

## Findings

### 2.1 Six commands exist only to refuse or to move old things · high · confirmed by reading
`stats`, `score` and `deck` only print a refusal; `migrate` (`migrate.py`, 1,720 lines) and `records upgrade` only rewrite old forms; `setup --project` only refuses. With the developer's "no legacy, scorched earth" (file 06, 6.1) they go, and `--help` lists no command that only refuses. If 01's `stats` stage is taken, `heimdall stats RUN` comes back as a command that measures, in the stub's place. **Overlaps** I-25, I-26. **Check:** `heimdall --help` lists none of them; `grep -n "retired" runner/cli.py` finds nothing.

### 2.2 `plot`'s target means something different under each flag · high · confirmed by reading
`plot_targets` and `style_sync` (`cli.py:2229-2241`, `2412-2430`): plain `plot` takes CONFIG [CFG], a record `<A>/<E>/<R>` or a folder; `--stats-only` also takes `<A>/<E>` (each of its Runs); `--style-sync` takes `<A>/<E>/<R>` or `<A>/<E>` and a second config; `--across` takes the errand and ignores which Run. Six flags are refused against each other (`cli.py:2198-2219`). The prompt's model: `heimdall plot RUN [STYLE.toml]`. **Proposed:** `plot RUN… [--with FILE.toml]`, where RUN is `<A>/<E>/<R>` or `<A>/<E>` (each of its Runs), and FILE's `[plot]` is laid over the Run's document for this drawing (`--plot FILE` today, `cli.py:119`). `--across` becomes the target `<A>/<E>/across`; `--style-sync` becomes `--with FILE --keep` (write FILE's tables into the document); `--stats-only` becomes the `stats` stage (01, 1.1). A CONFIG no longer names a plot target. **Check:** `plot --help` shows one positional form, and a test parses each form once.

### 2.3 The job's life is split across three commands with three ways to name a job · medium · confirmed by reading · closed 01/P4.2
`watch` and `stop` take a positional config or run reference, `--pid N` and `-i RUN` (`cli.py:279-287`, `361-367`); `runs` takes `-i RUN` and its actions as flags. The prompt names `runs` as the model. **Proposed:** `heimdall runs [RUN] [ACTION]`, with ACTION one of `watch`, `stop`, `pause`, `resume`, `again`, `dispatch`, `prioritise`, `forget`, `jobs M`, and RUN in its one form (`N`, `pid:N`, `id:<tail>`; `cli.run_ref`). `heimdall watch` and `heimdall stop` stay as one-word aliases of `runs RUN watch` and `runs RUN stop`, or go (gate Q2.2). **Overlaps** I-71. **Check:** one parser for RUN, used by every action; `--pid` and `-i` gone.

### 2.4 One verb, many spellings: dry run, confirm, list · medium · confirmed by reading
A look without writing is `--plan` (run, plot), `--dry-run` (run's alias, records, migrate, clean, cluster, build, library), `--list` (report, and its alias `--dry-run`); `migrate` defaults to a dry run with `--apply`, `library` and `clean` with `--yes`. `--list` also lists things (`recognise --list`, `migrate --list`). **Proposed:** `--plan` for "say what it would do" everywhere, `--yes` to do what asks; `--list` only lists. **Overlaps** I-36 (`heimdall plan`), I-70. **Check:** `grep -c '"--dry-run"' runner/cli.py` is 0.

### 2.5 A run reference's help is written twelve times · low · confirmed by reading · closed 01/P4.1
"a run: N, pid:N or id:<tail>" is in 12 help strings of `cli.py`, beside 11 `metavar="RUN"`. One `run_ref` argument type, with its help once. **Check:** `grep -c 'N, pid:N or id:<tail>' runner/cli.py` is 1.

### 2.6 Machine commands overlap · low · confirmed by reading
`doctor` and `status --stack` and `stack doctor|status`; `build` and `make`; `image` and `stack`. Already I-71. Listed for the gate's command table.

### 2.7 `_main` is a 42-branch chain · low · confirmed by reading
Also its start runs three layout probes for old work dirs on every command (`cli.py:4199-4214`), which 6.1 deletes. A table `{name: handler}` filled where each command's parser is made. **Overlaps** I-71. **Check:** `grep -c "if args.command" runner/cli.py` is under 5.

## The command set this file proposes

For gate Q2.1. Kept: `run`, `plot`, `stats` (back, as a stage: 01), `report`, `rank`, `overlay`, `diff`, `runs`, `cluster`, `status`, `show`, `log`, `tag`, `library`, `clean`, `check`, `ls`, `explain`, `help`, `context`, `docs`, `where`, `setup`, `tools`, `build`, `stack`, `image`, `bifrost`, `recognise`, `reproduce`. Gone: `score`, `deck`, `migrate`, `records`, `doctor` (into `stack doctor`), `make` (into `build TARGET`), and `watch`, `stop` unless kept as aliases. That is 30 commands where there are 41.
