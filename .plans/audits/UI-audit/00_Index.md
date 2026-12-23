# UI audit: the app and the command line around it

**Stage 1, source audit.** 2026-12-22, commit `96532ef7`. Nothing is approved or built; no code, doc, study or machine setting was changed. It stands on its own: every finding was read or run here.

## Verdict

**The foundations are good and the app is not yet safe to use fast.** Forms come from the parser, the line is always in view, states are words as well as colours, and closing the app stops nothing. But a stray key can launch hours of work or close the app; a first press that promises only to tell deletes a build; and what the screen says can differ from what will run: an old errand file, one configuration of thirteen, another work dir.

The larger fault is the shape. **The app is organised like the command line, not like the work.** The user has Runs, and a next Run. The app has nine pages, 36 forms and a list that shows four Runs at a time.

**Two recommendations.** First, a short round of small fixes, which are right whatever comes after. Then one design plan: *Runs* and the Run side by side, one short *New run*, and `:` for every other command. [06](06_Direction.md) draws it, compares it with keeping nine pages, and says what to take away.

## Files

| File | Subject | Findings |
|---|---|---|
| [01_Trust_and_Keys](01_Trust_and_Keys.md) | What a key or a click really does | UI-01–12 |
| [02_Look_and_Layout](02_Look_and_Layout.md) | Contrast, proportion, narrow windows, words | UI-13–22 |
| [03_Flows](03_Flows.md) | Failures, notices, finding, keys, speed | UI-23–33 |
| [04_CLI](04_CLI.md) | Help, `heimdall runs`, refusals, names | UI-34–38 |
| [05_Work_and_State](05_Work_and_State.md) | Commands at work, stale facts, Watch and its logs | UI-39–54 |
| [06_Direction](06_Direction.md) | The proposed shape, additions, removals, order, six questions | |
| [07_Evidence](07_Evidence.md) | What was run, what was seen, what was not checked | |

**54 findings: 23 P1, 31 P2.** P1 is wrong, or in the way every day; P2 is a rough edge. It says what a finding costs the user, not how hard it is to mend. Each has a check that closes it.

## The critique in short

**First look.** The eye goes to the wordmark, whose band takes seven rows. `1 live`, the thing to know, is small and in the other corner. Purpose is clear on Run, less so elsewhere.

**Use.** The worst first:

| Finding | Severity | Do |
|---|---|---|
| The first press of `build --clean` deletes the build (UI-39) | critical | plan the clean as well |
| `--overwrite` carries over to the next errand (UI-45) | critical | such answers last one launch |
| Run shows an edited errand's old values, and one configuration where 13 run (UI-44, 46) | critical | read again; count what will run |
| A command can run in a work dir the screen does not name (UI-43) | critical | name it on the line |
| A running command shows no Stop, and quitting forgets the unseen ones (UI-41, 42) | critical | one list of what the app started |
| Watch's log drops late lines, and long ones cannot be read (UI-47, 48) | critical | a place in each file; lines that unfold |
| `r` on a fresh start launches the first errand by name (UI-01) | critical | `r` opens the plan; nothing chosen at the start |
| Clicking RUN types `x` into the command (UI-02) | critical | the key bar runs its action, not its key |
| `d`, `q` in a log and `ctrl+c` on a selection close the app (UI-03) | critical | drop `d`; `q` goes back; `ctrl+c` copies |
| A second `enter` answers "stop?", and at 80×24 "no" is cut off (UI-04) | critical | focus on the safe answer, on its own row |
| Run again shows a false error (UI-05) | critical | recognise a Run's name; offer to take it up |
| Archive's clearing step is a blue `Do it` (UI-06) | critical | the verb and its size, in red, safe one first |
| A failed Run offers Plot and Rank, not its failure (UI-23) | critical | acts by state, the failure first |
| Nothing says that a Run ended (UI-24) | critical | a notice, a bell, a mark |
| An old Run cannot be found (UI-25) | critical | `/` on Runs, over all of them |

**Hierarchy.** Data is cut to fit while frames are empty: a command's output has 16 of 46 rows, descriptions stop at 26 characters beside a dozen empty rows, and each Run takes five. One long name pushes every Run's state out of view (UI-13, 16, 17, 19).

**Consistency.** `r` launches or resumes, `+` shows more or less, `y` copies or says yes. Chips spell flags in a way the command line refuses. The task log looks like another program (UI-20, 21, 28).

**Accessibility.** In the default theme every `STOPPED`, `PAUSED` and `PENDING` is amber at 2.65 to 1, where 4.5 is the floor, and hints are at 2.68. Dark is better, with two failures (UI-14). The plan cannot be scrolled until two unnamed `tab`s (UI-09). At 60×20 no errand can be chosen (UI-22).

**What works, and should stay.** The visible, copyable line. Forms that cannot fall behind the parser. Real progress, with how each number was made. An observer that may be closed at any time. Start in 0.6 s, and 404 Runs scanned in under 80 ms. The calm palette and the one aligned margin. Kill offered only after stop. The CLI's own errors, with where and a hint.

## Do first

Small, each a commit with its test, needing no design: **UI-39, 45, 01, 02, 03**, then **05, 07, 08, 10–14, 40, 41, 51**. The full order is in [06](06_Direction.md#order).

## What it asks the developer to look at again

Four settled things are questioned openly, and stand until the developer says otherwise: the nine-entry rail (design 34, U1 a), "Layout is right", the grouped command names (V487, V620), and the removal of `stop` and `watch` (V622). The six questions, each with a recommendation, are at the end of [06](06_Direction.md#questions-for-stage-2).

## Limits

Fixture data, a headless terminal, no live Run, no ssh, no user watched. The app and CLI were audited; the painter, web documents, statistics, runner and C++ were not. [07](07_Evidence.md) has the whole list.
