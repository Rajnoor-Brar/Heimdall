---
id: live-console
summary: the console's popups, keys, dots and work dirs, how the Run page marks a sweep, what build --plan writes, and options by their whole names
affects: app, everyday, watching, housekeeping, sites
---

# The console does what it shows

**Now holds:**
- **A popup asks** (`chrome.AskScreen`, `App.confirm`) before a launch, before a stop, kill or cancel, before a job is stopped, before the console closes over a command that would end with it, and before the step that deletes (`commands.deed`: `archive`, `prune`, `clean`, `build --clean`, `--overwrite`). It says what will happen. `enter` presses the button in focus: a launch's is Launch, every other starts on the answer that changes nothing. `y` is always yes; `n` and `esc` are no.
- **`esc` closes what is on top,** one a press: a popup or a window, the filter of a list, the field one is in, an output over its page; at the end the console. `q` does the same, except in a field, where it is a letter. `ctrl+c` copies what is selected; with nothing selected it closes the console. `d` closes nothing.
- **A click on the key bar** does what the entry says (`App.press_key`), wherever the focus is.
- **A command at work** is in one list, `App.working`, from the moment it is asked for: Stop is there at once, its seconds count, and closing the console names every one that would end. A job is none of them: it goes on.
- **A dot** stands at the left of the command line and of each field that takes a Run or an errand (`core.ui.names`): the ground's colour while blank, green when the name is there, red when it is not. The line's is red if any of its names is.
- **A Run's work dir.** A Run named on a command page is looked for in the work dir in front, then in the registered others. Found in another, the form says `runs in <dir>` and the command runs there. A name that two others have is red until it is chosen on the Runs page. The second Run of a `diff` must be in the first's work dir. The Run page launches in the work dir in front alone.
- **The Run page marks what the line runs:** with no configuration named, those of `sweep_runs`, a family, or the errand's one; with one named, that alone (`Errand.runs`). `enter` on the one on the line takes it off again. A Run named, `<A>/<E>/<R>`, is taken up. Errand files written, made or taken away are read again within two seconds.
- **Flags stay** on the line when another errand is chosen, `--overwrite` too.
- **Watch** says `not read since …` once a Run's state has been gone for 5 s. A Run that has ended is not stopped, paused, resumed or cancelled. Every live Run is offered, then the newest, to 30. The staff's log keeps a place in each file (`watcher.logs.StaffLog`), so a line written late is shown; its lines are wrapped whole, and its arrows move it. A task's log follows its files, and says when it shows only the newest 2,000 lines.
- **The newest is at the bottom,** as a terminal scrolls: `heimdall runs`' dashboard and the Runs page have Past, then Current, each its newest Run last; the Jobs page's list and Watch's log end with their newest line. A page opens at its end and stays there as more comes, until one scrolls up (Textual's `anchor`); scrolled back to the end, it follows again. Lists to pick from, plain `heimdall runs` and `--json` keep the newest first.
- **`y` copies the command line, `Y` what the command said.**
- **An option is given by its whole name** (`core.cli.strict.Parser`), in every command: `--ye` is refused.
- **`build --plan` writes nothing,** with `--clean` or `--configure` too: make's own files go to a folder of `/tmp`. `build` waits for make as its child, so a job of it has an end.

**No longer holds:** Current over Past, and the newest Run, job or log line on top; `q`, `d` and Ctrl-C each leaving at once; a question in the key bar's place, with `enter` for yes; `r` launching unasked.

**Decisions:**
- **V758** What asks, and where its popup starts, are the developer's (2026-12-23): particular acts have a popup, and one key press never ends or deletes.
- **V759** `esc` is the key that closes, the console last (the developer, 2026-12-23).
- **V760** Flags carry from errand to errand, `--overwrite` too: the user puts them out (the developer, 2026-12-23). The launch's popup names the ones that change what happens to a Run that is there.
- **V761** A Run's name is unique only within its work dir, so a typed one is looked up each time and never inherits the dir of the one before.
- **V767** What is in order of time has its latest at the bottom, in every dashboard (the developer, 2026-12-24): a terminal scrolls that way. What a script reads keeps its order.

**Stable pages need:** `app` (Keys everywhere, the Run page, `Do it`), `watching` (the logs), `housekeeping` (what asks).
