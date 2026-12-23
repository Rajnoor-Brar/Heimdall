# 01 · What a key or a click really does

Findings where the app does something other than what the user meant. All were driven in the real app over fixture data ([07](07_Evidence.md)); anything that would launch or signal was intercepted. Paths are under `framework/core/ui/`.

## UI-01 · `r` on a freshly opened app launches a Run nobody chose

**P1 · confirmed by running.**

With no live Run the app opens on Run. `RunPage.loaded` puts the first errand that loads on the line (`screens/run.py:155`), and `r` is bound to launch (`:109`). Pressing `r` as the first key called `launch` with `heimdall run Decay/decay`: no plan, no question. In the fixture that is 20,000 events; in a study it is whatever sorts first.

It is worse because `r` means *resume* on Watch (`screens/watch.py:216`). Someone who pauses a Run, changes page and presses `r` starts another. Stopping asks first; starting hours of work does not.

**Improve:** put nothing on the line until something is chosen, or restore the last errand and label it "last used". `r` opens the plan, and `enter` there launches: "Launch 1 Run · 4 points · 4M events". `R` can launch at once for those who want it.

**Closes when:** from a fresh start no single key reaches `launch`, and the launch button says what it starts.

## UI-02 · Clicking RUN in the key bar types a letter into the command

**P1 · confirmed by running.**

A click on the key bar calls `simulate_key` (`chrome.py:102`), so a focused field receives the letter.

| Page, with the line focused | Click | The line becomes |
|---|---|---|
| Records | `x RUN` | `heimdall show Demo/jets/02_pdfx` |
| Run | `r RUN`, then `p plan` | `heimdall run Decay/decayrp` |

Editing the line and then clicking RUN is the natural mouse path. It silently damages the command, and `enter` then runs the damaged one. `+ −` can also only ever press `+` (`PRESSES`, `:77`).

**Improve:** each key-bar entry holds its action and runs it on the page in front, whatever has the focus.

**Closes when:** every entry, clicked from a field and from a list, does what it names and leaves the field unchanged.

## UI-03 · Three common keys throw the user out

**P1 · confirmed by running · overlap: none.**

| Key | Where | What the hand expects | What happens |
|---|---|---|---|
| `d` | any page, no field focused | delete, diff, down | the app closes with no question |
| `q` | a task's log | back, as in `less` and in this app's own Keys window | the app closes |
| `ctrl+c` | with text selected | copy, as Textual does | the app closes, nothing copied |

`app.py:82` binds `q,d` and a priority `ctrl+c`. `TaskLogScreen` is a plain `Screen` (`screens/logs.py:22`), so the app's `q` reaches it, while `KeysScreen` binds `q` to close (`chrome.py:162`). In the plan window `q` does nothing at all: three windows, three meanings. The key bar never mentions `d`.

**Improve:** drop `d`. `q` and `esc` close whatever is on top, and only at the bottom does `q` leave. `ctrl+c` copies a selection, else ends the command at work, else says "q leaves".

**Closes when:** a test presses each of the three on every page and window and finds one meaning for each.

## UI-04 · A question answers itself on a second Enter, and at 80×24 hides "no"

**P1 · confirmed by running.**

- **Any name is long enough.** `Stop Demo/jets/02_pdf?`, an ordinary 16-character Run, already cuts the answers to `enter` at 80×24. Neither the word `stop` nor `esc no` is on screen ([picture](evidence/stop-question-80x24.png)).
- **Enter is yes** (`chrome.py:136`), and Enter is also what presses the Stop chip. Two quick presses, or one held key, sent the stop.

**Improve:** a small card: the question, the effect, then the buttons on their own row. The focus starts on **Keep it running**. The other button carries its verb: **Stop**, **Kill now**. `y` still answers yes in one key.

**Closes when:** Enter pressed twice on Stop sends nothing, and both answers are whole at 60×20 with a 60-character name.

## UI-05 · "Run again" shows a red error on a line that is right

**P1 · confirmed by running · overlap: none.**

Run again puts `heimdall run Demo/jets/01_single` on the Run page. The CLI takes a Run's name there, and [watching](../../../docs/stable/guide/watching.md) recommends it. The page reads it as an errand file and says `no errand file 'Demo/jets/01_single'` in red, with an empty configurations card ([picture](evidence/run-again-false-error.png)). `errand_facts.read` knows only errands (`errand_facts.py:79`).

So the main recovery path for a failed Run looks broken, and its user will probably leave it.

**Improve:** recognise a Run's name. Show "takes up Demo/jets/01_single: 1 of 4 points complete, 3 to run", with **Take it up** and **Run its errand afresh** as two named choices, since they differ.

**Closes when:** Run again on a failed, stopped and lost Run shows what will run and no error.

## UI-06 · Destructive steps wear the safe colour

**P1 · confirmed by running and reading.**

- `Do it` is drawn as the page's main act, blue (`widgets/output.py:93`), the same after a harmless `adopt` and after `archive`, which then **clears an assignment's records and results** ([picture](evidence/archive-do-it.png)). The archive's own list is partly scrolled out of its five-line view when the button appears.
- After `prune` said "nothing to prune: every library point is linked", `Do it` was still offered.
- When a launch is refused, the first button, blue, is **Overwrite**; **New serial**, which loses nothing, is second and grey (`commands.py:265`).

**Improve:** name the act and its size, "Archive Demo, then clear its records and results", in the danger colour with the safe choice first. Offer nothing when there is nothing to do. This needs the plan to return its effects as data and not as prose.

**Closes when:** no command that deletes ends in a blue button, and the safe answer always comes first.

## UI-07 · `y` says "copied" when it copied nothing

**P2 · confirmed by running · contradicts [the app's page](../../../docs/stable/guide/app.md), line 14.**

The guide says the line to run "is always on the page, and `y` copies it". In fact:

- before a command has run, `y` puts one newline on the clipboard, over what was there, and says "copied" (`widgets/output.py:183`);
- after it, `y` copies the output, its first line `$ heimdall …`, which does not paste as a command;
- on Run, where the line matters most, `y` does nothing.

Nothing in a log, a point list or a foreman's card can be copied: `Rows` draws its own lines, and a selection over it returned the widget's name. An error message is what one most wants to copy.

**Improve:** `y` copies the line, everywhere. `Y` copies the output, or the log line, path or Run under the cursor. The toast says what was copied.

**Closes when:** both keys do so on every page, and `y` with nothing to copy says so and leaves the clipboard alone.

## UI-08 · `esc` out of the line leaves the keyboard nowhere

**P2 · confirmed by running · overlap: none.**

`e` then `esc` leaves nothing focused (`widgets/form.py:275`). The arrows are then dead, and `tab` goes back into the line just left. `?` promises "out of a field, back".

**Improve:** `esc` returns to the list the field was entered from.

**Closes when:** after `e`, `esc`, `↓` moves in the list, on every page with a form.

## UI-09 · The plan window cannot be read by keyboard

**P2 · confirmed by running.**

`p` opens the plan with nothing focused. `PageDown` and the arrows do nothing until `tab` is pressed twice, and no text says so. The dimmed key bar behind still offers `p plan` and `r RUN`, neither of which works there; the keys that do (`esc`, `y`) are not named.

At 80×24 the window shows **seven rows of a 326-row text** ([picture](evidence/plan-window-80x24.png), a long command standing in for a plan). The rest is margins, a title that says only "Output", and the command printed twice. The user cannot launch from the plan either: `r` is ignored, so it is `esc`, then `r`.

**Improve:** a full-screen page with the text focused, its own key bar, and **Launch** in it.

**Closes when:** `p`, `PageDown`, `enter` reads the plan and launches, and at 80×24 at least 18 rows are text.

## UI-10 · `i` for About opens an empty Output in a low window

**P2 · confirmed by running · overlap: none.**

Under 40 rows the About is hidden, but the panel's state is still `about`. `i` therefore turns it to Output and shows "what the command says appears here" ([picture](evidence/about-key-80x24.png)). It takes `i`, `esc`, `i` to read it. The key itself is dropped from the 80-column key bar.

**Improve:** `i` shows About whenever About is not in view.

**Closes when:** at 80×24 the first `i` on each command page shows its About.

## UI-11 · An ended Run can still be stopped, paused and resumed

**P2 · confirmed by running.**

Watch keeps `s stop`, `p pause`, `r resume` and `c cancel task` in its key bar for a Run that has ended, and `s` asks "What runs now finishes, nothing new starts". `action_ask` checks only that there is a record (`screens/watch.py:443`). It also lacks the fallback name `draw_head` has (`:308`): with the fixture's unnamed Run it asked **"Stop ?"**.

**Improve:** the key bar follows the Run's state through `runs_facts.acts_of`, which the Runs page already uses. For an ended Run it offers Results, Record and Run again.

**Closes when:** for each state, Watch and Runs offer the same acts.

## UI-12 · `build --plan` writes into the work dir with no other flag

**P2 · confirmed by running in a scratch work dir · beside UI-39.**

UI-39 is what `--clean` does. The bare first press of Build, which the app promises only says what it would do, created `build/flags.mk` and `build/flags.log`: the makefile probes its libraries while it is read, `-n` or not. [Work](../../../docs/rules/work.md) forbids scripts any command whose `--plan` writes.

**Improve:** under a plan, probe into a temporary folder, or say "not probed yet".

**Closes when:** UI-39's check, that the tree is unchanged byte for byte, also runs with no other flag.
