# 04 · The command line around the app

The CLI is the app's other face and its engine: every form is made from its parser. Its answers were read at `COLUMNS=80`, from a fixture work dir ([probe](evidence/probes/cli.py)). Paths are under `framework/core/cli/`.

**What is good:** it answers in 0.3–0.4 s; its own errors say what, where and a hint; a mistyped command gets "did you mean"; a moved command says where it went; `--json` exists.

## UI-34 · `heimdall --help` is a wall that leaves out the app

**P1 · confirmed by running.**

It is 84 lines. It wraps its first half at 80 columns and not its second, whose widest line is 198. Its order is no order of use: `cd`, `refresh` and `quit` come before ranking, comparing or cleaning. It never says that `heimdall` with no word **opens the app**, which is the first thing a new user needs.

**Improve:** one screen, by what one wants to do, the rest one step away:

```text
heimdall                      open the app
heimdall run ERRAND [CONFIG]   plan and launch      --plan to see it first
heimdall runs [RUN] [-w]      what ran, what runs   -w to watch
heimdall plot RUN…            draw its pages

results   stats rank report overlay
records   show log status diff mark reproduce clean
library   list verify prune adopt archive reinstate
sites     site retrieve unify sites
work dir  setup check ls explain tools build
machine   where stack image bifrost docs

heimdall help WORD   one command or group       heimdall help --all   everything
```

The short names in it wait on UI-35; the shape does not.

**Closes when:** the help fits 24 × 80, and names the app first.

## UI-35 · The group names are a code to learn

**P2 · judged by reading · asks to reopen V487 and V620.** Grouping, and refusing the bare names, were the developer's decisions; this says what they cost.

`u-res`, `u-rec`, `u-lib`, `u-env` and `utils`: three differ by one or two letters, and the `u-` says nothing. The app does not use them for its pages (Results, Records, Library, Machine) but prints them in every line, so one learns both. `heimdall where` knows exactly what was meant, exits 2, and tells the user to type `heimdall u-env where`.

Command names are unique by rule (`groups.py:12`), so the group adds nothing the parser needs.

**Improve:** accept every command without its group; the groups become headings in the help. The long forms stay as silent aliases: scripts, docs and stored command lines hold them.

**Closes when:** `heimdall where`, `rank` and `clean` run, the old forms still do, and the app composes the short ones.

## UI-36 · `heimdall runs` hides the live Run and speaks another clock

**P1 · confirmed by running.**

- **The live Run is last.** Rows are sorted by the time of their last line, and a live Run's is its beginning. In the fixture it stands under 23 ended ones, off the screen. The app puts it first.
- **Times are machine times:** `2026-12-22T10:00:00+00:00`, in UTC. The app says `today 15:30`, in local time. The two look like different Runs.
- **It lists everything** by default. The help says "the latest found".
- **Limits are flags named by number:** `--5 --10 --20 --50`. Four flags do what `-n N` would, and none gives 30.
- No filter by state, name or mark; no points; no colour of state; no heading.

**Improve:** what is going first, then the latest 20, in the app's words and local time, with points and duration. `-n N`, `--since 7d`, `--state failed`, and a name part as a filter. `--json` keeps the exact UTC stamps. The app and the CLI should call one function for this list.

```text
RUNNING  Demo/jets/02_pdf             1/4  today 15:30  12 m
FAILED   Demo/seed_sweep/01_default   1/3  today 16:30   1 m  2 failed: rivet exit 1
DONE     Demo/jets/01_single          3/3  today 16:30   1 m
```

**Closes when:** the live Run is the first row, and app and CLI show the same rows, order and times.

## UI-37 · Two ways of being refused

**P2 · confirmed by running.**

| Typed | Answer |
|---|---|
| `heimdall rnu` | `no command 'rnu'` · did you mean 'run'? |
| `heimdall run Demo/jet` | no errand file, where it looked, the lookup rule; **not** "did you mean Demo/jets?" |
| `heimdall show Demo/jets/01_singel` | no record, where; **no hint** |
| `heimdall plot` | argparse's five lines of usage, then `error: … AE\|AER` |
| `heimdall version` | did you mean 'verify'? There is no way to ask the version |

Errands and Runs are what one mistypes most, and their names are at hand: completion already reads them.

**Improve:** the nearest names for errand, configuration and Run, through the completion readers. All refusals in the one form. A missing Run lists the latest three. `heimdall --version` gives version and commit.

**Closes when:** a table test of one typo a kind gets the right name back, and no raw argparse error is left.

## UI-38 · `-r`, `-s`, `-p` on `runs` are verbs disguised as flags

**P2 · judged by reading · asks to reopen V622**, which removed `watch` and `stop` on purpose.

`heimdall runs -s X` stops a Run, `-p` pauses, `-c TASK X` cancels, `-l X TASK` reads a log. One command, whose name is a noun, both lists and kills. `-s` twice, or `--force`, is kill. In the app these are words on buttons; in the CLI, single letters beside `--5`.

**Improve:** `heimdall stop RUN`, `pause`, `resume`, `kill`, `cancel RUN TASK`, `watch RUN`. The flags stay. If V622 is to hold, the least is a heading of its own for these flags in `runs --help`. The app's own fallback (`_send`, `ui/app.py`) then composes a line that can be read.

**Closes when:** each act of the app's buttons is a command of the same word.
