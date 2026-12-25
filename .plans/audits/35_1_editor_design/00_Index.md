# Design 35.1 · Editor findings and recommendations

**My recommendation is to keep the small native sidebar and resolve three questions before approving the hand-off to the terminal.** Which files will it read? What can start on a click? Has a queued Run actually been submitted? These decisions matter even if the screen looks exactly as intended.

Stage 1 source audit of [Design 35](../../design_plans/35_editor/00_Plan.md), 2026-12-25, checkout `a2c8c5eb`. The [visual comparison](design-qa.md) is blocked. There is no source image or matching editor render here. The findings below concern the written design, current packages and runner. None claims an observed defect in a future screen.

## Start here

| Priority | Finding | My recommendation |
|---|---|---|
| P1 | [C1 · Plan can start a checker](01_Editing_and_commands.md#L5) | Let the user inspect the command before Enter, as for Run. |
| P1 | [C2 · Unsaved inputs extend beyond the errand](01_Editing_and_commands.md#L15) | Name the affected files and let the user choose which version to use. |
| P1 | [R1 · A queued Run can still be local](02_Runs.md#L5) | Reserve “Submitted” for evidence of submission. |

## Reading guide

| Report | What it covers |
|---|---|
| [01 Editing and commands](01_Editing_and_commands.md) | C1–C4 · terminal effects, unsaved inputs, stale checks, duplicate names |
| [02 Runs](02_Runs.md) | R1–R3 · state labels, hidden sidebar, retries and log targets |
| [03 Theme and icons](03_Theme_and_icons.md) | T1–T3 · measured contrast, two colour suggestions, file recognition |
| [04 Languages and delivery](04_Languages_and_delivery.md) | L1–L4 · parser examples, packaged grammar, standalone YODA, Zed tasks |
| [Visual QA](design-qa.md) | Missing evidence, proposed captures and how to compare them |

Each of the 14 findings has a closing check. P1 indicates a risk of an unintended action or a misleading operational decision. P2 affects normal use or reliable delivery. A confirmed gap in the plan establishes where the specification conflicts or leaves a choice open. A plausible outcome still needs a running editor to reproduce it.

## Design judgement

- **Keep the file central.** Put the error on the offending key and make the row take the user there. One count above a configuration is useful. A second copy of its settings in the tree would compete with the file.
- **Give scarce width to the state.** When a row gets tight, preserve the distinguishing end of the name and the state word. Let descriptions and timestamps yield first. Keep the complete path and reason available to keyboard and screen-reader users.
- **Keep routine success quiet.** Use the status item for the scope of checks, the editor for actionable mistakes and a single notice for the end of a watched Run. A stale count should lose its claim to be live.
- **Keep Zed limited to the agreed scope.** Verify the shared palette and the two tasks before taking on another language client. Respect an existing task file.

These are recommendations for the developer. The [issue](../../Issues.md#L345) still calls the second gate open. [The plan](../../design_plans/35_editor/00_Plan.md#L62) and [the dated answers](../../design_plans/35_editor/06_Viability.md#L72) record it as answered. Approval of the plan itself remains open. At the next issue update, distinguish those two decisions. Neither the plan nor its approval was changed here.

## Evidence boundary

I traced the terminal, import and Run paths, read the three VSIX archives, measured the generated theme colours, and exercised the Python card parser and merger in memory. I did not start an editor, run a study, run the test suites or change a package. The closing checks describe future verification.
