# Astra audit: make Heimdall faster to understand and operate

**Stage 1 — source audit.** 2026-12-22, checkout `41fb4971917cd8f392bf633a0ce22aab94818812`. No implementation is approved or performed. Application code, tests, stable docs, live machine settings and studies were not changed.

## Verdict

The Textual app is a capable command console, but it still makes the user do too much of the integration. The user must reconcile the work directory in the header, a command's retained directory, a selected Run, the Watch page's Run, the editable command line, and a preview derived from only part of that line. Those are not merely aesthetic problems: several can change what runs, where it runs, or what the user believes is happening.

**Do not spend the next UI round adding more forms.** First make actions and their context trustworthy. Then reorganize the interface around work and outcomes. Keep the CLI-backed expert surface, but stop making its command inventory the primary product structure.

The highest-impact findings are:

- **A01:** a build's supposedly preliminary step can actually clean or configure.
- **A02–A04:** running commands can become untracked by the exit guard, lack a Stop control, or execute in a retained directory that the header does not show.
- **A05:** a request for 13 configurations is summarized as one selected configuration and one point.
- **A07:** a long confirmation at 80×24 renders its answers beyond the right edge.
- **A12:** a late-arriving log record can be permanently skipped during watching.

The recommended larger change is a **workspace with a work list, a Run detail view, and a launch composer**, with results attached to their Runs and machine administration under Tools. [The redesign critique](05_Direction.md) compares alternatives, sketches the proposed flows, and says what to remove. These are recommendations, not settled design decisions.

## Read the audit

| File | Subject | Findings |
|---|---|---|
| [01_Execution.md](01_Execution.md) | Preview correctness, process ownership, cancellation and execution context | A01–A06 |
| [02_Interaction.md](02_Interaction.md) | Confirmations, keyboard access, layouts and action vocabulary | A07–A11 |
| [03_Observation.md](03_Observation.md) | Log completeness, attempts, stale state and live log behavior | A12–A16 |
| [04_Efficiency.md](04_Efficiency.md) | Refresh, parsing, memory and verification architecture | A17–A20 |
| [05_Direction.md](05_Direction.md) | Radical alternatives and recommendations, including additions and removals | R01–R06 |
| [06_Evidence.md](06_Evidence.md) | Scope, commands, outputs, probe limitations and existing-issue reconciliation | Evidence |

Twenty defect/rough-edge findings: **7 P1, 13 P2**. Six separately labeled design recommendations. P1 means fix before expanding the UI; P2 means material correctness or usability debt. Severity describes consequence, not implementation effort. No emergency/P0 issue is asserted.

Every finding has an evidence verdict, existing-issue overlap and a closing check. “Confirmed by running” can mean a bounded component probe; it does not imply a live production reproduction. The evidence file distinguishes real file/process operations from simulated process state and direct callback injection.

## What to preserve

The CLI remains visible and copyable; parser-derived help avoids some duplication; Run monitoring reads published state rather than managing staff sockets; the UI identifies itself as a detachable observer; existing row virtualization and stable widget identity reduce redraw work. Preserve those properties while changing the information architecture.

## Scope and limits

Read all nine UI page definitions, their shared widgets and command model, and the relevant CLI, configuration, log-reader and test seams. Exercised nine pages at 80×24 and selected pages at 150×46 using fixture data. This is a codebase audit centered on the Textual UI and its supporting paths, **not an exhaustive review of the scientific algorithms, generators, C++ applications, remote deployment or every plotting backend**.

No production command, build, download or remote operation was invoked. No pytest suite was run: its repository-wide autouse setup can build fixture programs, outside this read-only audit's authorization. The custom asynchronous probes captured useful observations but did not all terminate cleanly; their timeouts and harness error are disclosed in [evidence](06_Evidence.md). There is no claim that a suite passed.

The tree already contained unrelated deleted `.plans/` files and an untracked `.plans/research/` directory. They were left alone. This audit remains here for the developer's stage-2 decisions; it does not close issues or crystallise documentation.
