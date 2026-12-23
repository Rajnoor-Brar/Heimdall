# 03 · Getting work done

Where the way from a wish to its result is long, hidden or missing. Paths are under `framework/core/ui/` unless said.

## UI-23 · A failed Run looks like a done one, and its cause has no button

**P1 · confirmed by running and reading.**

`runs_facts.acts_of` (`runs_facts.py:152`) returns the same three groups for every ended Run. A failed one offers Record, Logs, Status, **Plot, Stats, Rank, Report**, Run again, Mark and Compare: ten buttons, none of which is "why did it fail". The entry's second line does give the cause in a few words, but not which points or where their logs are.

The app can answer that. Watch, opened on an ended Run, has a points view that lists the failures first, each with its cause, and `l` opens the task's log. But no button leads there: `Watch` is offered only while a Run is going. It takes `w`, `o`, `enter`, and the page's key bar names only the first.

A `lost?` Run is worse served: three looks and Mark. It has neither Watch nor Run again, though taking it up is what one wants.

**Improve:** acts by state, the likely one first:

| State | First | Then |
|---|---|---|
| failed | **See the 2 failures** | Take it up · Record · more… |
| stopped, lost? | **Take it up** | See its points · Record · more… |
| done | **Plot** | Report · Rank · Compare · more… |
| running | **Watch** | Pause · Stop |

**Closes when:** from a failed Run in the list, two presses of `enter` show the first failing task's log.

## UI-24 · Nothing tells the user that a Run ended

**P1 · confirmed by reading and grep.**

Runs take hours. When one ends, fails or is lost, the app changes a word on a page that may not be in front. There is no toast, no bell and no terminal notification: every `notify` in `ui/` answers something the user just did.

**Improve:** compare each scan with the one before. On a change to an ended state show a toast that names the Run, its verdict and its cause, and opens it with one key; ring the bell and send the terminal's own notification (OSC 9 or 777, which many terminals pass through ssh). A `[ui] notify` key with the values `all`, `failed` and `off`, `all` by default. A mark stays on Runs in the rail until it is looked at.

**Closes when:** with any page in front, a Run ending in the fixture gives one notice, and only one.

## UI-25 · An old Run cannot be found

**P1 · confirmed by running.**

- `/` finds in every picker and in the errand tree, but on Runs it does nothing.
- The longest list is the latest 50, or a month. An older Run cannot be reached on the page at all, though the pickers of Results and Records hold it.
- `Past · 10` counts what is shown; 33 were on disk. It reads as "ten Runs have ended".
- States can be filtered by done, failed or stopped, not by `lost?`, the one that most needs finding.
- `month` is 30 days here (`screens/runs.py:20`) and 28 in `heimdall runs --month` (`core/cli/runs.py:52`).

**Improve:** `/` filters by name, mark, work dir and state. The title says `Past · 10 of 33`, and the list goes on as one scrolls: the rows are virtual elsewhere already. The limits then go. One constant for a month.

**Closes when:** any Run on disk is reached with `/` and part of its name, and app and CLI list the same Runs for the same words.

## UI-26 · Watch holds its first Run fast

**P2 · confirmed by running.**

Watch shows a picker only while no Run is chosen (`display` is False afterwards, and `record` never returns to none). To follow another, one goes to Runs, finds it and presses `w`, or types part of its name into `ctrl+p`, which lists live Runs only. Nothing on Watch says so. With two Runs live, going from one to the other takes several keys each time.

**Improve:** the Run's name in the header is itself a picker: `enter` or `/` opens it, live Runs first. `.` goes to the next live one.

**Closes when:** with two live Runs, one key goes from one to the other.

## UI-27 · The command palette knows commands, not things

**P2 · confirmed by running.**

`ctrl+p` lists the commands, the nine pages and the *live* Runs. It has no ended Run, errand, configuration or setting. A guide page is one a user would look for too.

What it lists it also ranks loosely. Every word of the help is matched letter by letter, so `diff` brings `u-rec diff`, and then `utils context`, `utils setup`, `retrieve` and `u-lib archive` ([picture](evidence/palette-diff.png)).

**Improve:** search Runs, errands, settings and commands, each with its kind at the left; match help by whole words, and only when no name matched. Recent choices first, on an empty search.

**Closes when:** `diff` lists one command first and no command whose name and help both lack the word; an ended Run opens from the palette.

## UI-28 · The same letter does different things

**P2 · confirmed by reading.**

| Key | Means |
|---|---|
| `r` | launch (Run) · resume (Watch) |
| `x` | RUN on the six command pages, nothing on Run, where RUN is `r` |
| `p` | plan (Run) · pause (Watch) |
| `f` | output full (commands) · foremen (Watch) |
| `+` | more shown (Watch) · fewer lines (a task's log) · nothing elsewhere |
| `y` | copy (commands) · yes (a question) |
| `enter` | take · open · yes · close, by where one is |
| `d` | leave |

**No key goes to a page.** `[` and `]` step through nine, up to four presses if one goes the short way round, and on many European layouts each needs AltGr. The rail's entries cannot be reached with `tab`.

**Improve:** one table, used by every page, built and checked from one place:

| Keys | Always |
|---|---|
| `1`–`9` | that page (`g` then a letter, if there are fewer) |
| `enter` | open or take what the cursor is on; never "yes, delete" |
| `esc`, `q` | one step back; `q` leaves at the top |
| `/` · `:` · `?` | find here · any command · keys |
| `r` · `n` | run it, by way of the plan · a new Run |
| `p` · `s` | pause or resume · stop, asked first |
| `f` · `x` | full height · choose several |
| `l` · `y` · `Y` | log · copy the line · copy what is under the cursor |

**Closes when:** a test reads all bindings and fails on a letter with two meanings.

## UI-29 · The app cannot open what it is about

**P2 · confirmed by grep.**

- **An errand file cannot be edited from the app.** Run shows its settings and the `-D` that changes one for this launch, but a lasting change means leaving, finding `configs/<A>/<E>.toml`, and coming back. No code reads `$EDITOR`.
- **A plot or report cannot be opened.** After Plot the user is given paths. `webbrowser` is used once in the package, for the docs (`core/cli/commands.py:230`).

The hard half exists: `App.step_aside` (`app.py:358`) already lends the terminal to a command and comes back.

**Improve:** `E` opens the errand in `$EDITOR`, at the setting's line when there is one, and reads it again on return. `o` opens the result: the desktop's viewer when there is a display, else the path is copied and the toast says so.

**Closes when:** a setting is changed for good, and a page viewed, without leaving the app.

## UI-30 · A command's result is a long way by keyboard

**P2 · measured.**

- `tab` stops at 8 places on Run, 9 on `show`, 10 on `plot`.
- `Do it` appears three `tab`s from where the focus is after `archive`.
- From any page with a form, choosing a Run to act on and running the command is: list, `enter`, `x`. From Runs it is `enter`, arrow along the chips, `enter`. Two ways, to learn, for one act.

**Improve:** what a command asks next takes the focus when it appears. Chips in one row are one stop (they are), and rows of rarely used flags fold under **more**, closed.

**Closes when:** no page has more than five stops before anything is unfolded, and `Do it`'s successor has the focus when shown, on its safe answer.

## UI-31 · A fault that lasts is told again each time

**P2 · by reading.**

`_look` (`app.py:237`) raises a red toast on each scan that fails. Scans come every few seconds, every second on Runs with one live. An unreadable `workdirs.toml` or a dropped mount would bury the page in the same sentence. The list below stays as it was, with nothing to say it is old.

**Improve:** tell it once, then keep it as one line at the top of Runs: "not read since 15:30: …", and `enter` on it tries again.

**Closes when:** a scan failing ten times gives one toast and one lasting line, and both go when it succeeds.

## UI-32 · Speed: good, except the page it matters on

**P2 · measured on a machine busy with a test suite; medians, then the slowest.**

| Act | ms |
|---|---|
| A key that does nothing | 51 · 64 |
| `↓` in the errand list | 73 · 76 |
| Typing in the line, Run / rank | 93 · 124 / 92 · 95 |
| Another page | 64 · 191 |
| **`↓` on Runs, 10 shown / 50 shown** | **118 · 269 / 140 · 285** |
| First paint / settled | 580 / 740 |

A key that does nothing takes 51, so about that much of each is the probe's own. The scan itself is light: 2–5 ms for 4 Runs, 24–35 ms for 104, 60–76 ms for 404, in a thread. So what slows Runs is mounting and removing widgets as the cursor moves (UI-16), not the disk. A held arrow falls behind.

**Improve:** UI-16's one-row list drawn by `Rows`, as the errand list is; the detail panel drawn once the cursor has rested about 80 ms.

**Closes when:** `↓` on Runs costs no more than in the errand list, with 400 Runs.

## UI-33 · Left-over drawing code

**P2, small · confirmed by grep.** `formatting.bar`, `spinner`, `SPINNER` and `method` (`formatting.py:38`, `:177`–`:197`) have no caller in `framework/`. **Closes when:** they are gone and the suite passes.
