# 05 · Commands at work, and what the app knows

Where the app loses hold of what it started, or shows what is no longer so. Each was run in the real app with fixture data; the probe is named. A slow stand-in took the place of `heimdall` where a command had to last. Paths are under `framework/core/ui/` unless said.

# Commands

## UI-39 · Build's harmless first press deletes the build

**P1 · confirmed by running, in a scratch work dir (`buildx`).**

A command that deletes "says so first, and waits for `Do it`" ([the app](../../../docs/stable/guide/app.md)). For `build --clean` the first press ran `heimdall utils build --clean --plan`. The output began `rm -rf build`, and the folder was gone, plugins and all. `cmd_build` (`core/cli/commands.py:190`) runs `make clean` and `make configure` before it looks at `--plan`. Everything in it must then be compiled again.

**Improve:** under `--plan`, `clean` and `configure` run with `-n` as well.

**Closes when:** `build --plan` with each flag leaves the work dir byte for byte as it was. That closes UI-12 too.

## UI-40 · A shortened `--yes` skips the question

**P2 · confirmed by running (`parsex`).**

`first_step` removes `--yes` from what is typed, so that the first press only tells. The CLI also takes `--ye` and `--y`, which the app does not know: `u-lib prune --ye` and `u-lib adopt … --y` then act on the first press.

**Improve:** `allow_abbrev=False` on every parser, as `rank` and `runs` have.

**Closes when:** a shortened flag is refused by every command.

## UI-41 · A running command shows no Stop

**P1 · confirmed by running (`life`).**

A second into a command, neither `Stop it` nor "at work …" was on screen. `Output.start` draws the panel before the process exists (`widgets/output.py`, `start`), and nothing draws it again until the command ends. Any redraw brings Stop out, such as going to About and back. A slow plot therefore looks like one that has hung, with no way to end it.

**Improve:** draw again once the process has started, with the seconds counting.

**Closes when:** Stop is on screen within half a second of the start, in the page and in the launch window.

## UI-42 · Quitting forgets commands that are out of view

**P1 · confirmed by running, also as a real process (`life`, `quit`).**

A page has one output panel for all its commands. Start `rank`, choose `stats`, and `rank` works on unseen. `action_quit` asks only about the outputs in view, so `q` left at once and unasked, and the command was still working a second later with nobody reading it. With the output in view, the app asks and ends it as it should.

**Improve:** one list of what the app started, held by the app: quitting, Stop and the rail's mark all read it. `q` says "2 commands at work: rank, stats".

**Closes when:** `q` names every command at work, wherever it was started.

## UI-43 · A command can run in a work dir the screen does not name

**P1 · confirmed by running (`life`).**

A Run chosen from another work dir gives its form that dir (`kept.work`, `screens/command.py`). The form keeps it. After typing a Run of *this* work dir into the same form, `rank` ran in the other one. The header went on naming this one, and the other's name was nowhere on screen. Both dirs may well hold a Run of the same name.

**Improve:** name the work dir on the line whenever it is not the header's, and drop it when the Run changes.

**Closes when:** no command starts in a dir that is not on screen.

# The Run page

## UI-44 · It shows errand files as they were

**P1 · confirmed by running (`ctx`).**

`configs/` is read when the app opens. After that:

- **an edited file** still shows its old values: with `events` changed from 1,000,000 to 777 and the page left and entered again, the card said 1,000,000. The launch reads the file, so what runs is not what is shown;
- **a new file** is never listed, and no key reads again.

Editing the file beside the app is the normal way to work.

**Improve:** look at the files' times on entering the page and each few seconds, and read what changed. Say "changed 10 s ago" beside the errand.

**Closes when:** both show within five seconds, with no key.

## UI-45 · `--overwrite` follows you to the next errand

**P1 · confirmed by running (`ctx`).**

With `--overwrite --rerun` lit for `Demo/jets`, choosing `Decay/decay` gave `heimdall run Decay/decay --overwrite --rerun`. `choose` drops only `-D` and `--points` (`screens/run.py`). Consent given for one Run is given for the next, and `r` launches it.

**Improve:** answers to a question (`--overwrite`, `--new-serial`, `--anyway`, `--rerun`) last for one launch. Preferences, such as how it logs, may stay.

**Closes when:** choosing another errand, and launching, each put those four out.

## UI-46 · An errand that runs everything is shown as running one

**P1 · confirmed by running (`ctx`).**

With `[errand] sweep_runs = true`, `heimdall run Demo/every_one` runs 13 configurations. The page said `single · 1 point: point`, and marked one of the 13 ([picture](evidence/run-every-configuration-150x46.png)). `errand_facts.read` works out which will run, and then takes the first.

**Improve:** "13 configurations · 57 points", each that will run marked, and the count on the button.

**Closes when:** the page's count equals the plan's, for one configuration, a family and a sweep.

# Watch and the logs

## UI-47 · The staff's log drops lines that arrive late

**P1 · confirmed by running, with real log files (`watchx`).**

Each look reads on from the newest line shown (`since`, `screens/watch.py`, `tick`). Each of the staff writes its own file, and a warning may wait a second before it is written. So a foreman's warning, stamped before the overseer's last one but written after it, never appears. Choosing the level again brought it out. A warning can be missed for the whole Run.

**Improve:** remember a place in each file, not one time for all.

**Closes when:** a file added with older stamps shows its lines at the next look.

## UI-48 · A log line cannot be read whole, or reached without a mouse

**P1 · confirmed by running (`watchx`, `reach`).**

Staff lines are cut at the panel's edge, and nothing opens one: the end of a 400-character line could not be seen. With 109 rows below the fold at 80×24, neither the arrows nor `PageDown` moved, with or without `tab`. Error messages are the long ones.

**Improve:** UI-20's one viewer: lines are items, `enter` unfolds one, `Y` copies it.

**Closes when:** by keyboard alone, any line can be reached and read whole.

## UI-49 · Watch goes on showing what is no longer there

**P2 · confirmed by running, with the reader's answer replaced (`watchx`).**

- When the Run's state can no longer be read, `tick` keeps the last view, with no word: it still said RUNNING. That is right for the moment between two attempts, not for ever.
- When another attempt begins, the first one's log lines stay under the new attempt's number.

**Improve:** after two missed looks say "not read since 15:30". Clear the log when the attempt changes, or head each attempt's lines.

**Closes when:** a removed state says so within a few seconds, and no line stands under another attempt.

## UI-50 · A task's log is a still picture, and does not say what it leaves out

**P2 · confirmed by running (`watchx`, `reach`).**

- Lines written after it opened never came.
- Of 5,000 lines the title said `5000 lines`, and the newest 2,000 were drawn.
- It is titled `p0001/s01`, one task, and holds the whole point's lines (`point_of`, `core/watcher/logs.py`).
- Nothing has the focus, so `PageDown` is dead until `tab`.

**Improve:** it follows, says "newest 2,000 of 5,000", names the point, and opens focused at its end.

**Closes when:** all four are so.

## UI-51 · A long Run disappears from Watch's list

**P2 · confirmed by running (`watchx`).**

`offer` takes the 30 newest entries, *then* puts the live ones first (`screens/watch.py`). A live Run counts from its beginning, so with 41 later Runs it was not offered. The longest Runs are the first to go.

**Improve:** every live Run, then the newest.

**Closes when:** a live Run is offered however many came after it.

## UI-52 · Each look reads every staff log again

**P2 · measured (`watchx`).**

With eight files of 5,000 warnings, every look took 0.11 s with nothing new, on the thread that draws and takes keys. The cost grows with the log.

**Improve:** UI-47's place in each file solves both. Read in a thread, as the scan of Runs is.

**Closes when:** a look with nothing new costs the same for 40,000 lines as for none.

# Low windows

## UI-53 · Help that cannot be scrolled

**P2 · confirmed by running (`keys`, `reach`).**

- **About of `plot`** at 80×24 has 56 rows below the fold, and no key reaches them: the list it is drawn in moves only between its two examples.
- **`?`** on Watch hides 7 rows at 80×24 and 18 at 60×20, and needs an unnamed `tab` first.
- **`m`** (how each number was made) does nothing under 30 rows: `draw_head` returns before it gets there.

**Improve:** whatever opens has the focus and scrolls.

**Closes when:** `End` shows the last row of each at 80×24.

## UI-54 · With no site yet, the Sites page is only its advice

**P2 · confirmed by running (`keys`, `reach`).**

At 80×24 the "No site yet" card takes the page, and the four commands' forms are left two rows at the bottom, seen one row at a time ([picture](evidence/sites-80x24.png)). The advice is two TOML tables to copy by hand from a terminal.

**Improve:** three lines of advice, and **Add a site**, which opens `machine.toml` in the editor with the table written out as a comment.

**Closes when:** at 80×24 the form is usable while there is no site.
