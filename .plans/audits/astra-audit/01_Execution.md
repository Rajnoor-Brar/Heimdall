# Execution, previews and command ownership

## A01 — A build preview can perform the clean/configure step

**P1 · confirmed by reading and intercepted execution · overlap: [I-187](../../Issues.md), additional current command/combinations.**

The UI's `TWO_STEPS` adds `--plan` to `build` before offering “Do it” (`framework/core/ui/commands.py:42`, `:249`). But `cmd_build` invokes `make clean` and `make configure` before it adds `-n` to the final make invocation (`framework/core/cli/commands.py:179`). With `--clean` or `--configure`, pressing RUN therefore authorizes more than the promised preview.

A probe intercepted subprocess/exec calls; nothing was built or deleted. `plan=True, clean=True, configure=True` produced `make … clean`, `make … configure`, then `make … -n all`. Only the last operation was a dry run. This contradicts the parser help and the live app doc's preliminary-step claim.

**Improve:** define preview as a side-effect-free contract across the entire operation. Either reject these combinations during preview or render every preliminary step without executing it. The UI should receive a description of effects and targets from that contract, not infer safety by adding a flag.

**Closes when:** `build --plan` with clean/configure, separately and together, leaves a scratch tree byte-for-byte unchanged and never calls a mutating preliminary command. The app's first click must satisfy the same check; the second must execute exactly the reviewed operation.

## A02 — Process ownership follows the visible Output widget, not all active commands

**P1 · confirmed by reading and headless state probes · overlap: none identified.**

A command page preserves a `Said` per command, but displays only one in its shared `Output` (`screens/command.py:27`, `:94`). Quit collects only the `going` state of mounted Outputs (`app.py:210`). Switching from a running Plot command to Rank leaves the old child active in `kept['plot']` while quit finds zero active commands. The probe observed exactly `hidden_running=true, visible_running=0`.

Escape also dismisses a running `PlanScreen` through the generic `Over` binding (`chrome.py:121`, `:192`). Its child remains active, but its Output leaves the screen stack. `Child` starts a separate session and has no cancellation/finalization guard around its read loop (`child.py:60`), so dismissing a widget is not a defined detach or stop operation.

Two additional exit paths undermine the guard: changing work directory calls `exit()` directly (`app.py:380`); quitting while **any** `AskScreen` is open immediately calls `leave_with`, even if that question concerns something else (`app.py:215`). A probe of the latter recorded a leave call under an unrelated confirmation.

**Improve:** make an app-level operation registry the owner of every child. Widgets subscribe to an operation. Closing a panel hides it; stopping, detaching and quitting are separate explicit policies. Reuse one exit/workspace-switch guard, and identify confirmation purpose rather than checking a generic screen class.

**Closes when:** a real harmless long-running child remains discoverable and controllable after command-tab changes, page changes, modal dismissal and work-directory changes. Quit inventories all operations once; an unrelated confirmation never consents to termination. Assert final child-process state, not only modal presence.

## A03 — A running command does not reliably expose its Stop control

**P1 · confirmed by reading and headless probes · overlap: none identified.**

`Output.start` constructs a Child and draws before its asynchronous `run` creates a process (`widgets/output.py:149`). `Child.going` is false until the process exists (`child.py:53`). The next unconditional Output draw occurs after the command returns. Incoming lines update the Log, not the footer/buttons. Thus the initial draw omits both “at work” and “Stop it”; a user may need an incidental redraw to get them.

Both a controlled async child and a harmless real sleeping process yielded `going=true`, `answer_display=false`, `answer_keys=[]`. The real-child harness later timed out; no claim is made about its normal completion. The missing transition is independently explicit in source.

**Improve:** give operations explicit starting/running/stopping/completed states and notify the view on each transition. Show Cancel immediately after dispatch. Make a sent stop request visible, and distinguish stopping the command from stopping a launched Run. Define escalation if SIGINT is not honored; do not silently add a hard kill.

**Closes when:** immediately after dispatch, a slow child with no output has a keyboard- and mouse-reachable Cancel control; it remains reachable throughout output streaming, and its state changes after cancellation. Verify this without theme changes or switching tabs to force a draw.

## A04 — The displayed workspace and actual command directory can disagree

**P1 · confirmed by reading and headless state probe · overlap: related to [I-75](../../Issues.md), but this is a current UI defect.**

Opening a Run from another work directory stores that directory in `Kept.work`. Editing the command's target or opening the same command later does not clear or visibly label it (`screens/command.py:94`, `:234`). Execution uses `kept.work or paths.find_work()`, while the top bar always shows `paths.find_work()` (`app.py:162`). File and errand candidate readers also use the current global work directory (`screens/command.py:154`, `:181`).

The probe changed Rank's line to another Run after setting a different retained work directory: the line and header looked local, while `Kept.work` still named the other directory. The source establishes where execution will occur; no real command was dispatched there. With repeated assignment/errand/Run names, this can inspect or mutate the wrong study.

**Improve:** represent a target as workspace + Run identity, not a bare display string. Put execution context next to the primary action and command preview. Picker, validation, About examples and execution must share that context. A cross-workspace action should either visibly switch scope or use an explicitly labeled temporary scope.

**Closes when:** two synthetic work directories with the same A/E/R cannot be confused through row actions, palette entry, text editing, file picking or retained forms. Assert the displayed scope and child cwd together for every route.

## A05 — A multi-Run request is summarized as one configuration

**P1 · confirmed by executing the real configuration readers · overlap: none identified; distinct from [I-188](../../Issues.md).**

`errand_facts.read` calculates the set of configurations a plain run selects, then assigns `out.chosen` to the first one and calls `_chosen` for only that member (`errand_facts.py:93`). `RunPage.points_said` and its options card describe that member as the line's result (`screens/run.py:220`). Family requests can instead leave the preview without a chosen member at all.

With the fixture `Demo/jets` and `-D errand.sweep_runs=true`, `Errand.runs(None)` selected **13 configurations**. The UI reader returned `chosen='single'` and **one point**. Some list rows identify plain-run members, but the main summary does not state the actual launch scope. A separately requested plan can reveal more; that does not make the Run form's summary accurate.

**Improve:** show one request summary for all selected configurations: number of Runs, points, reused/new work and relevant execution settings. Selecting a member should be explicitly “inspect member”, not silently change the meaning of the summary. Support families as first-class selections.

**Closes when:** ordinary defaults, sweep lists, all-config sweeps, event-count families and explicit members have summaries matching `Errand.runs` and the execution plan. The 13-configuration fixture must never appear as a one-Run launch.

## A06 — Preview responses are not tied to the complete request

**P2 · confirmed by reading and callback injection; natural race timing not measured · overlap: none identified.**

`RunPage.have_read` checks only the first two positional words (`screens/run.py:204`). A response computed with older `-D` values or `--points` passes that guard. The probe displayed an events=100 preview beside an events=200 command. It injected the delayed callback deliberately; it does not establish the frequency or duration of this state in ordinary use. The reader lock limits concurrency but does not make that identity check complete.

The preview's inputs also omit other execution-changing options: `read()` sends the errand/configuration, overrides and first points value only (`:189`). A card labeled with stages from the file need not reflect `--stages` on the command line. Empty or syntactically incomplete lines return without clearing the previous facts.

**Improve:** separate “file configuration” from “effective launch request”, label each honestly, and key asynchronous results by the whole request revision. Mark pending/stale results immediately. Debounce reads and discard obsolete responses rather than drawing them as current.

**Closes when:** rapid override/subset edits with intentionally reordered completions never label stale data current; clearing a target clears its preview. Effective stages and the final command agree, or the card explicitly states it is showing only file settings.
