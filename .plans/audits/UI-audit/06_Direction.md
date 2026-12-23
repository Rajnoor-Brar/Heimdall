# 05 · What to build instead

Recommendations for stage 2, not decisions. Several ask the developer to look again at something approved in design 34 or decided earlier; each says so. Drawn from this audit's own findings.

## The idea

**The app is organised like the command line, and it should be organised like the work.** Nine pages mirror the parser. The user has two things: *Runs*, and *the next Run*. Everything else is something done to a Run, or upkeep.

So: **two places, one line, one set of keys.**

- **Runs** is home: a dense list, and beside it the Run under the cursor. Watch, Logs, Results and Record are views of that Run, not pages that ask again which Run.
- **New run** is one short form ending in a button that says what it launches.
- **`:`** is any command, completed as in the shell. It replaces six pages of generated forms.

## Runs, wide (118 columns drawn; 150 is the cap)

The names in these drawings are the fixture's; the numbers are made up.

```text
 heimdall · Fixture work ▾                                                           1 live · 1 failed, not looked at
────────────────────────────────────────────────────────────────┬─────────────────────────────────────────────────────
 RUNS · 10 of 33            / find    any state ▾               │ Demo/seed_sweep/01_default
                                                                │ FAILED · attempt 1 · today 16:30 · ran 1 m
 RUNNING  Demo/jets/02_pdf              1/4  today 15:30  12 m  │
›FAILED   Demo/seed_sweep/01_default    1/3  today 16:30   1 m  │ Points   Log   Results   Record
 STOPPED  Demo/jets/03_a_ra…r_a_sweep   2/4  today 16:30   1 m  │
 DONE     Demo/jets/01_single           3/3  today 16:30   1 m  │ ›p0002  FAILED   rivet exit 1
 DONE     Demo/jets/29_x19              3/3  today 16:30   1 m  │  p0003  FAILED   rivet exit 1
 DONE     Demo/jets/28_x18              3/3  today 16:30   1 m  │  p0001  DONE
  …                                                             │
                                                                │ [ See the log ]  Take it up   Record   more…
────────────────────────────────────────────────────────────────┴─────────────────────────────────────────────────────
 enter the points   r take it up   n new run   / find   : command   ? keys
```

- The state comes first in a fixed column (UI-13), a row is a Run (UI-16), and moving the cursor moves nothing but the cursor.
- The panel's first view follows the state: points with the failures on top for a failed Run, the foremen for a live one, results for a done one (UI-23).
- `enter` goes into the panel and `esc` comes back. `f` gives it the whole width: today's Watch, kept as it is.

## Runs at 80 × 24

```text
 heimdall · Fixture work ▾                                    1 live · 1 failed
────────────────────────────────────────────────────────────────────────────────
  RUNS · 10 of 33            / find    any state ▾

  RUNNING  Demo/jets/02_pdf                       1/4  today 15:30  12 m
 ›FAILED   Demo/seed_sweep/01_default             1/3  today 16:30   1 m
  STOPPED  Demo/jets/03_a_rath…me_for_a_sweep     2/4  today 16:30   1 m
  DONE     Demo/jets/01_single                    3/3  today 16:30   1 m
  … 13 more rows
────────────────────────────────────────────────────────────────────────────────
  2 points failed: rivet exit 1
 enter open   r take it up   n new run   / find   : command   ? keys
```

The list and its one line of cause; `enter` opens the Run over the list, `esc` returns to the same row. No rail and no wordmark: 17 rows are Runs, where one and a half fit now.

## New run

```text
 heimdall · Fixture work ▾                                              New run
────────────────────────────────────────────────────────────────────────────────
  Errand          Demo/jets                                     enter to change
  Configuration   pdf                                                   1 of 13
  Changed         events  10k → 100k                             enter for more
  Runs on         this machine

  Plan            1 Run · 4 points · all to run

  $ heimdall run Demo/jets pdf -D errand.events=100000

  [ Launch 1 Run ]   Full plan   Copy the line
────────────────────────────────────────────────────────────────────────────────
 enter next   r launch   f full plan   e the line   y copy   esc back
```

- **It opens on the errand of the newest Run**, labelled so. That needs no file of its own, so U5 (the app writes nothing) can stand. With no Run, it opens on the tree and nothing is chosen (UI-01).
- The plan is counted as the choices change, once they rest. `r` works only when that count is of the line shown.
- The line stays: read, copied, or edited with `e`. It stops being the largest thing on the page.
- **Take it up** on a stopped, lost or failed Run opens this form filled from that Run (UI-05).

## `:` in place of six form pages

Results, Records, Library, Sites, Work dir and Machine are 36 commands' generated forms. They are the largest part of the app to learn, and mostly they rebuild a command line out of chips. Someone who knows the command types it faster; someone who does not needs its *description*, which is hidden below 40 rows.

```text
: rank Demo/jets/▌
    02_pdf        RUNNING   1/4                  │ rank RUN  a Run's leaderboard,
  › 01_single     DONE      3/3                  │ marginals and baseline, from its
    29_x19        DONE      3/3                  │ statistics.csv; draws nothing
                                                 │ --by-observable OBS   one board
  tab complete   enter run   F2 as a form
```

- It uses what exists: the parser, the completion readers, the pickers, About.
- With a Run chosen, its name is filled in: `:rank` `enter` is enough.
- `F2` opens **one** form page, today's `CommandPage`, for the command typed. Nothing is lost, and five entries leave the rail.
- The output opens full height, and is kept in a list of what was run (UI-42).

**The risk:** forms help the person who does not know the commands, and I could not see how often the developer or anyone else uses them. That is question 2.

## One grammar for questions

| Kind | Asks | Focus starts on |
|---|---|---|
| Reads, or can be undone | nothing | |
| Starts long work | the plan and its count | **Launch** |
| Ends work: stop, kill, cancel | what is lost, what goes on | **Keep it running** |
| Deletes | what, how much, whether it comes back | **Keep it** |

The act's button always carries its verb and count, in the danger colour for the last two. Answers stand on their own row, so no name can push them out (UI-04, UI-06).

## Add

- Notices when a Run ends or fails (UI-24), and a mark until it is looked at.
- `/` on Runs, over every Run on disk (UI-25).
- `$EDITOR` for errands; open for pages and reports (UI-29).
- `Y` for what is under the cursor; `ctrl+c` for a selection (UI-07, UI-03).
- Several Runs chosen with `x`, for Compare, Plot and Mark: `plot` takes several already.

## Take away

| What | Why |
|---|---|
| The wordmark and its seven-row band | It outweighs the work. Keep it in About and on an empty first start |
| The rail | Two places need no map. It takes 15 of 80 columns |
| Five of the six form pages | One serves all, from `:` |
| The three printed copies of a command | One, that can be copied |
| Chips `latest 5 … month` | `/`, and a list that goes on |
| `Do it`, `take it`, `the line`, `next part` | They name no result |
| `d` as quit; a letter with two meanings | UI-03, UI-28 |
| The task log's own screen | One log viewer (UI-20) |
| `formatting`'s four unused names | UI-33 |

## Other shapes considered

| Shape | For | Against |
|---|---|---|
| Keep nine pages, fix the findings | Cheap, and nothing to relearn. "Layout is right" stands | Each task still crosses three or four pages |
| **List and Run side by side, `:` for the rest** | Fewest steps; built from today's parts: `Rows`, Watch's views, completion | Reopens U1; a design plan of its own |
| Drill down only, no second panel | Simplest; the same at every width | Comparing two Runs by eye means going in and out |
| A web app | Pages and plots in place | A second front end, and ports over ssh. Later, if ever |

Doing the first row's fixes is right under every shape, so nothing waits on the choice.

## Order

1. **Trust, a commit each, no design needed:** first UI-39, 45, 01, 02, 03; then UI-05, 07, 08, 10–14, 25's month, 33, 40, 41, 51.
2. **What it shows is so:** UI-42, 43, 44, 46, 47, 49, 50, 52.
3. **Questions and failures:** UI-04, 06, 09, 23, 24, 31.
4. **The CLI's first screen, its list and its hints:** UI-34, 36, 37.
5. **A design plan for the two places:** UI-15 to 22, 25 to 30, 32, 48, 53, 54. Drawn, then used by the developer on real Runs, before the old pages go.
6. **`:` and the one form,** with UI-35 and 38, when question 2 is answered.

## How to know it worked

| Measure | Today | Aim |
|---|---|---|
| Single keys that launch from a fresh start | 1 | 0 |
| Facts on screen that differ from what will run (UI-43, 44, 46) | 3 | 0 |
| Runs in view, 150×46 / 80×24 | about 4 / 1½ | 25 / 17 |
| From a failed Run to its log | `w` `o` `enter`, unshown | `enter` `enter` |
| Rows for a command's output, 150×46 | 16 | 28 |
| Kinds of text under 4.5 contrast | 5 light, 2 dark | 0 |
| Pages to learn | 9 | 2 and `:` |

## Questions for stage 2

1. **The shape.** (a) **Recommended:** list and Run side by side. (b) Nine pages, fixed. *Reopens U1 (a), and "Layout is right" of 2026-12-22.*
2. **The form pages.** (a) **Recommended:** one form page behind `:`. (b) Keep six. *Which of the 36 have you used from the app?*
3. **`r` on New run.** (a) **Recommended:** launches only what the plan has counted; the button says it. (b) A question before each launch.
4. **Notices.** (a) **Recommended:** `[ui] notify = "all"` by default, with bell. (b) Failures only. (c) No sound.
5. **Theme colours** of UI-14. (a) **Recommended:** the five changes. (b) A darker amber only.
6. **CLI names.** (a) **Recommended:** bare names accepted again, groups as headings, `stop`, `pause`, `watch` as commands. (b) As they are, with a better help. *Reopens V487, V620, V622.*
