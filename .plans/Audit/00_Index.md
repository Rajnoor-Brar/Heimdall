# Audit of `Prompt.md`: index

Written 2026-11-13. **Stage 1 (source)** of the pipeline in `docs/rules/work.md`: each item of `.plans/Prompt.md` expanded into what is wanted, what holds today, what was found, the options with a recommendation, and the check that would close it. No code was changed, nothing was run but searches, and nothing is committed. The next stage is a design plan for the items the developer picks, after the gate below.

**How it was read.** From `docs/` first, as ordered: the generated reference (commands, settings, keys), the guide and internals pages each item touches, the live docs, Issues and Notes. Code was opened only where a design rests on one claim; each such claim carries its `file:line`. Anything not checked says so.

**Where this is.** `work.md` puts an audit in `.plans/audits/<slug>/`. These files are in `.plans/Audit/`, on the developer's word for this session. Either the folder is renamed or the rule gains a line.

**What this machine could not do.** It has no Himinbjorg, no stack and no work dir. So nothing was built, drawn, profiled or run through the parser, and `test_docs` was not run on these files. Item 6 and parts of item 5 are procedures for the lab PC, not results.

## The files

| File | Item | State |
|---|---|---|
| [01](01_Defaults_Config_Libraries.md) | Defaults, config and libraries | designed; four separate rounds; one probe open |
| [02](02_Plot_Command.md) | Plot command: output and run control | designed; the run-reference rule is in 2e |
| [03](03_Sets_Paging.md) | Sets and paging | three options, one recommended |
| [04](04_Labels_Fills.md) | Label slots and filled curves | designed; covers item 9 |
| [05](05_Stats_Report_Content.md) | Stats and report content | designed in part; the bug hunt needs the lab PC |
| [06](06_Stats_Efficiency.md) | Efficiency of the statistics | **not done here**: a procedure and nine hypotheses |
| [07](07_Daemon.md) | A daemon | the design, and a verdict against building it now |
| [08](08_Context_Command_Forms.md) | Command forms in the context | designed; the forms drafted, unverified |
| [09](09_Filled_Curves.md) | Filled curves | a duplicate of item 4: a pointer |
| [10](10_Queue_To.md) | `errand.queue_to` | designed; reverses a standing decision |

## What matters most, in order

1. **`library = true` as the default refuses every Run not yet adopted** (01, 1b). A point whose folder is the Run's own cannot be pooled (`library.py:95-99`), and the default makes every point a library point (`cli.py:509`). Every existing Run's next `heimdall run` would stop until `adopt` rewrites its records. It also breaks "a Run's folder can be copied anywhere and drawn", since a library point is a relative link.
2. **Emptying the built-in defaults is silent for every existing config** (01, 1a). Without a refusal and a `migrate`, a config that never wrote `[report]` or `[ranking]` gets nothing and is told nothing.
3. **`plot --no-stats` deletes the old numbers unless the clearing step is changed** (02, 2b). Drawing a set clears its `statistics/<set>/` first.
4. **Two default metrics score a very negative value as perfect** (05, 5e): `pull_autocorr`, whose best value is 0, and `chi2_sigma`. "Lower" means toward −∞ in the code today.
5. **`queue_to = <index>` in a file names a different run each time, and a resumed run would queue again** (10). It also reverses the 2026-10-25 decision that a file never names a target.
6. **"vs median" would mislabel the marginal's column** (05, 5a): it is a ratio to a mean of logs.
7. **The backends already shade differently** (04, 4b): one band is 0.25 or 0.3 in Paint and 0.2 in mpl, all fixed.
8. **A detached plot makes two drawings of one Run likely, and nothing was found that keeps them apart** (02, 2d). A new state word also reaches every checkout that reads `runs/`, so the registry's version must rise.
9. **The pages wanted in item 3 cannot be said today** because `beam1` is a part of a quantity's tag, not a quantity. The design is a derived axis, not a shorter spelling.
10. **The daemon should not be built now** (07): its cost is unmeasured, most of it can go without a second process, and its failure mode is old code deciding what reruns.

Already there, though asked for: the marginals' trim is configurable (`[ranking].trim`); three of the six label slots exist as `title`, `title_left`, `title_right`; the error band exists as `curves.errors = "band"`; `heimdall run` has `--no-stats`.

## Answered by the developer (2026-11-13)

The eight key decisions, asked in this session. Each file has the answer at its end.

| Id | Answer | Against the recommendation? |
|---|---|---|
| Q1.1 | With no stats options a drawing measures nothing and only redraws. Existing statistics files stay as they are | yes: stricter than "only the layout" |
| Q1.4 | A Run's own point folders stay its own under `library = true` | no |
| Q2.5 | `heimdall plot` on a terminal is a worker and a client, as `run` | no |
| Q3.1 | Derived axes in `[plot.axes]`, with `where` and a list of `pages` | no |
| Q4.1 | The table is `[plot.titles]` (`labels` is a figure's key already), overridable per set and figure; `title`, `title_left`, `title_right` refused and migrated | the name changed |
| Q5.1 | The summary's PDF is typeset by LaTeX; `paper.py` goes | no |
| Q7.1 | The daemon is not built; measure first | no |
| Q10.1 | The index form, under `[heimdall]`: `[heimdall.run] queued-to = N`, the existing option allowed in a file | yes: not the `true \| false` policy |

**Two things the answers added.**
- **A statistics store** (the developer's idea, with Q1.1): metrics computed once per Run and shared by sets, perhaps in a database. Its shape is decided after item 6's profile. Decided now: a redraw never clears statistics files, and measuring is skipped when nothing that feeds the numbers changed. In [06](06_Stats_Efficiency.md).
- **`queued_to` joins what `[heimdall]` may set,** on the developer's word, changing the list of 2026-10-25 for this one option. In [10](10_Queue_To.md).

Moot after the answers: Q10.2, Q10.3, Q10.4. New from them: Q10.5 (a `queued-to` naming a run that is not live: refused, or started at once). Still open, each with its recommendation: the other thirty-two and Q10.5. The table below is the gate as first asked; where it differs from this one, this one holds.

## Answered, the rest (2026-11-13)

Every remaining decision, asked the same day. "As recommended" means the file's own recommendation stands.

| Id | Answer |
|---|---|
| Q1.2, Q1.3 | **Changed.** The preset is in Heimdall and is laid under every config by default. `[file] presets = false` turns it off, and a list names others. The config's own tables win, key by key. This reverses the prompt's "configs opt into it explicitly"; no existing config changes, so Q1.3 is moot |
| Q1.5 | as recommended: `cfgs.<x>.name` keeps its name |
| Q1.6 | as recommended: merge by copying into one Assignment's library |
| Q1.7 | as recommended: the target's entry stays, exit 1 |
| Q2.1 | **Changed.** `[plot] make_report = true`: a plot key, so it is in the errand file and copied into the Run's plot document, with no new flag |
| Q2.2 | **Changed.** A chain: a run decides whether to plot, and the plot stage decides whether to make the report. No `[errand] report` |
| Q2.3 | **Changed.** Two classifications. The state stays the backend's, unchanged. A new stage is what is shown and typed. One word is shown, never both |
| Q2.4 | as recommended: not now, an issue |
| Q2.6 | as recommended, and `p:<n>` beside `pid:<n>` |
| Q2.7 | as recommended: the page for stats; the figure, then the pass, for report |
| Q3.2–Q3.5 | as recommended: a pattern over the tag; refused in `[ranking].by`; the writer keeps short figures inline; no other paging idea in the round |
| Q4.2 | **Changed.** Along the main frame, and a fourth right slot, `right_ratio`, beside the ratio pad |
| Q4.3 | The error band stays `curves.errors = "band"`, apart from the fill. Both may be on one curve, and each has its own alpha |
| Q4.4, Q4.5 | as recommended: one default, 0.25; `"zero"` on a log axis refused |
| Q5.2 | as recommended: `trim_min = 5` |
| Q5.3 | **Changed.** Polarities are named Target Zero, Target One, Higher the Better, Lower the Better. `pull_autocorr` becomes Target Zero; `chi2_sigma` stays Lower the Better |
| Q5.4 | as recommended: the method sections |
| Q5.5 | **Changed.** Under `[stats]`: `[stats.summary] density` |
| Q5.6 | as recommended: `× vs peers` |
| Q5.7 | **Changed.** The wording is proposed and specified now, on the live docs, without waiting for I-136's read or I-152's crystallise |
| Q6.1, Q6.2 | **Changed.** Runs copied on this machine may be used as evidence. This is the design phase: nothing is implemented |
| Q7.2 | as recommended: a decision note |
| Q8.1 | **Changed.** Item 8 is not built now. The context stays as it is generated, and I-160 holds the work |
| Q8.2, Q8.3 | for I-160: retired commands left out; the dry form first |
| Q10.5 | as recommended: refused |

**One answer read with a guess.** Q2.3's answer as typed says "stage" for both roles. It is read as: the state is the backend's value, the stage is what the user sees and types. To confirm before a design plan.

**What this machine can do after all.** It has numpy, pdflatex, pdftotext and pdftoppm, and Runs with their statistics, pages and reports copied in the developer's `Public` folder. So a summary's and a report's text and pages can be read here (5a's wording, 5g's bugs), and ranking can be timed from a `statistics.csv`. Paint, and the metrics from measured bins, still need the stack. Those Runs are a real study's: they are never named in these files.

**Issues to write at the close,** beside I-160: `heimdall plot --queued-to` (Q2.4); marginals by a derived axis (Q3.3); a trivial call's cost and the cheaper steps (Q7.1); the policy form of queueing (item 10).

## The gate

Forty-three decisions, each in its file with a recommendation, worded so that **yes accepts it**. To answer cheaply: say "yes to all", or name the ids to change.

These eight are the ones where the recommendation is a real choice, or goes against the prompt's wording. They deserve a look before a blanket yes:

| Id | The choice | Recommended |
|---|---|---|
| Q1.1 | Does an "empty" default stop the numbers being measured, or only the summary and report? | only the layout |
| Q1.4 | With `library = true` the default, what of Runs that have their own point folders? | they stay their own; nothing is rewritten |
| Q2.5 | Does `heimdall plot` on a terminal become a worker and a client, as `run`? | yes |
| Q3.1 | Derived axes in `[plot.axes]`, or named cells written by hand? | derived axes |
| Q4.1 | One `[plot.slots]` table replacing `title`, `title_left`, `title_right`, or three new keys beside the old? | one table, the old refused and migrated |
| Q5.1 | The summary's PDF typeset by LaTeX, replacing the matplotlib pages? | yes |
| Q7.1 | The daemon is not built; measurement and the cheaper steps become an issue? | yes |
| Q10.1 | `queue_to` is `true \| false`, a policy; naming a run stays the command line's? | yes |

The rest: Q1.2, Q1.3, Q1.5–Q1.7 · Q2.1–Q2.4, Q2.6, Q2.7 · Q3.2–Q3.5 · Q4.2–Q4.5 · Q5.2–Q5.7 · Q6.1, Q6.2 · Q7.2 · Q8.1–Q8.4 · Q10.2–Q10.4.

**Shown before it is built, as asked** (item 2): the run-reference rule. Digits alone are always the live `[N]`, with no fallback; `pid:<n>` is a process; `id:<tail>` or anything with a letter is an id. It is in [02](02_Plot_Command.md), section 2e.

## Probes before any design plan

Facts a run answers, so they are not gate questions:

| Probe | Decides | Where |
|---|---|---|
| The same card in two Assignments: do the library keys match? | whether merging two Assignments' libraries ever pools anything | 01, 1d |
| Does `[file].import` take a file with no `[errand]`? | the opt-in form for the preset | 01, 1a |
| Does mpl draw a page with no Paint at all? | the report's fallback | 05, 5h |
| Does a lock keep two drawings of one Run apart? | 2d's scope | 02, 2d |
| An alpha below 1 in an EPS page | a note or a refusal | 04, 4b |
| What a trivial `heimdall` call costs, by import | the daemon, and the cheaper steps | 07 |
| The profile of one real stats run | all of item 6 | 06 |

## Rounds, as they could be cut

Ordered by what unblocks what, smallest first within a group. Each is one design plan or, when small, one commit with its test.

| Round | Holds | Waits on |
|---|---|---|
| A | 2e run references · 1c errand name · 3b the document's writer | nothing |
| B | 10 `queued-to` in `[heimdall.run]` (item 8 left the rounds: I-160) | A (2e) |
| C | 2b `--no-stats` · 2a blocks and counters · 2d plotting state | A |
| D | 4a slots · 4b fills | Q4.1, Q4.4 |
| E | 3a derived axes, `where`, a list of `pages` | Q3.1 |
| F | 1a presets · 2c `plot --report` · 5i density | Q1.1, Q5.1 |
| G | 5e polarity · 5c marginals · 5a wording | I-136's read; before I-152 |
| H | 1b library default · 1d library merging | Q1.4; 1d's probe |
| lab PC | 6 the profile · 5g the report's bugs | a session there |
| none | 7 the daemon | Q7.1 |

## Contradictions with what is written

Reported, not resolved:

- Item 10 against the standing decision of 2026-10-25 (`[heimdall]` keeps preference switches; a target is typed on the command line).
- Item 1's `<cfgs>.errand` names a key that exists as `cfgs.<x>.name`.
- Item 5's "vs median" against what the column computes.
- Item 5's "How points are made" names no section of the report.
- Item 5's "make the marginal trimming configurable" against `[ranking].trim`, which is.
- Item 7's premise, that the environment is loaded on every call: the shell loads it once; a call pays for the interpreter and its imports.
- Item 9 is item 4's second bullet.
