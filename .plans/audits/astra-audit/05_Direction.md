# A bolder direction: organize around work, not command groups

These are stage-1 recommendations. The user asked for a critical, radical audit prioritizing experience and efficiency; they have not approved any architecture or implementation below.

## Choose the product model before polishing more screens

| Approach | What the user gets | Cost / limitation | Assessment |
|---|---|---|---|
| Keep nine pages; improve each generated form | Familiar catalogue with better labels and fewer defects | Still asks users to bridge Run/Runs/Watch/Records/Results and reason about CLI flags | Useful containment work, insufficient destination |
| A workflow-oriented Textual workspace with an expert command surface | Work list → Run detail → results; focused launch composer; explicit active operations | Requires a shared target/operation model and migration of established navigation | **Recommended**; largest reduction in user effort while retaining current foundations |
| A separate web GUI | Richer artifact previews, spatial comparison and broad visual affordances | A second delivery surface, remote access/authentication concerns, and duplicate product behavior before the current semantics are reliable | Consider later as a companion to stable APIs, not the immediate replacement |

The recommended change is substantial in interaction design, but it need not rewrite the scheduler, identity model or scientific tools. Keep the CLI as a supported automation interface. Reuse its validated requests and effects. Change what the user has to think about.

## R01 — Merge Runs, Watch and record/result inspection around a selected Run

**P1 opportunity · design recommendation grounded in current navigation · overlap: A04, A10, A11.**

Today the same Run has separate routes through Runs, Watch, Records and Results. A better default is one work list and a persistent inspector. Selection names a workspace and Run together. The inspector changes section without losing target or scope.

```text
Workspace: Fixture work ▾          2 active operations       Search / Commands

Work                           Demo / jets / 02_pdf
  Active (2)                   RUNNING · attempt 2 · updated just now
  Needs attention (1)
  Recent                       Overview  Tasks  Logs  Results  Record

  selected Run                 18/24 points · 2 failed · 4 running
  another Run                  [Inspect failures] [Pause] [Stop after tasks]

[New run]                      selected section and its actions
```

At 80 columns, the inspector replaces the list with a clear Back action and retained cursor. At wide sizes, list and inspector coexist. Put machine/library maintenance under Tools; keep direct palette access for experts. “Needs attention” must be an explained filter over real states, not a new inferred execution state.

**Closes when:** starting from a failed Run, users can inspect the failure, read its logs, inspect results and prepare a retry without re-entering its identifier or accidentally changing workspace. Compare time and action count against the current route.

## R02 — Replace flag-first launch with a structured launch composer

**P1 opportunity · design recommendation · overlap: A01, A05, A06, A19.**

The current Run page spends its most prominent area on a shell command and flag chips. Make the request understandable first:

```text
New run in Fixture work
Errand        Demo / jets
Configurations  [pdf] [energies]               Change…
Execution     Local                             Change…
Work          2 Runs · 48 points · preview needed
Changes       events 10k → 100k                 Reset

[Preview changes]                [Advanced: exact command / all options]
```

After planning, show what is reused, what will run, affected locations and launch scope; show resource/cost information only where the planner actually knows it. Do not invent estimates. The final action names what it starts: “Launch 2 Runs”. Preserve the exact command as a copyable advanced view.

Add saved launch presets and “repeat with changes”, with an explicit diff from the selected Run. Saving a preset is separate from editing the errand file. Default selection should be deliberate or clearly “last used”; silently choosing the first alphabetic errand is poor protection against a quick launch (`RunPage.loaded`, `screens/run.py:159`).

**Closes when:** a user can explain the workspace, configurations, work to run and changed settings before launch without parsing a CLI line. Single and multi-Run requests have equally truthful summaries. Expert users retain fast command entry and can bypass unnecessary form traversal.

## R03 — Give all operations an activity centre, not just simulation Runs

**P1 opportunity · design recommendation · overlap: A02, A03, A18.**

Plotting, reporting, retrieving and administrative work also consume time. They should not disappear into a command tab. Add one always-reachable activity list for pending/running/completed operations, each with its target workspace, command, progress when available, output, cancellation policy and result links.

Distinguish a local child from a detached managed Run. Closing a panel should never decide process lifetime. Let users continue elsewhere while an operation proceeds. Notifications should lead back to the relevant operation and survive page changes. Do not turn every operation into a heavyweight scheduler job merely to get UI persistence.

**Closes when:** a user starts a slow report, switches to a running simulation, returns to report output, and closes the app with a correct explanation of what continues and what stops. No operation is discoverable only by remembering its original command tab.

## R04 — Make Results an artifact and comparison workspace

**P2 opportunity · design recommendation · overlap: A04 and the current `results` command page.**

Today Results primarily asks which command to run. Lead with what exists: plots, statistics, reports, their freshness and the Run/attempt that produced them. Offer Open, Reveal path, Copy path, Compare and Regenerate on the artifact. Do not imply an artifact is current merely because a file exists; use existing provenance or say unknown.

Add a selection basket for comparing several Runs, an explicit baseline, and a concise summary of what differs. Keep ranking/diff/raw record tools as supporting views. For plotting, provide a supplementary external viewer/open action; a full in-terminal graphics system is optional, not required to reduce the current friction.

**Closes when:** users can find a completed Run's output, distinguish missing/stale/current artifacts, and compare two Runs without transcribing A/E/R strings or remembering which of several utility commands owns the next step.

## R05 — Treat keyboard use, batch work and recovery as primary workflows

**P2 opportunity · design recommendation · overlap: A07–A11, A15, A17.**

Use a common command palette that also searches Runs, artifacts, settings and recent actions, with type and workspace labels. Keep `/` as search within the current list. Add multi-selection and a selection summary where batch operations are useful; preview the exact batch before destructive actions. Remember filters, scroll position and selected object across views.

Make unknown/degraded/loading states actionable: Retry, Refresh, Show details, Open config. Pair errors with the exact file/key and a route back to the affected field. Avoid one toast per periodic failure; retain the failure in the relevant panel and notify only on change.

Persist useful navigation and draft state in an appropriate user-state store if approved later. Theme/density currently being session-only is an explicit choice (`ui/settings.py`), not an accidental bug; preserving it is defensible. Do not conflate saved user preferences with writes to shared machine configuration.

**Closes when:** keyboard-only users can recover from an invalid configuration, find an old Run, prepare a batch operation, and return to their previous context. Measure action counts and error recovery, not merely whether all keys are bound.

## R06 — Subtract duplicated concepts and incidental complexity

**P2 opportunity · design recommendation · overlap: A02, A06, A18–A20.**

Remove or demote:

- The nine-page rail as the main map of the product; keep the full catalogue in Tools/palette.
- Permanent large branding in working views; use a one-line identity header, with About for decoration.
- Universal RUN and “Do it” labels; make primary actions semantic.
- Repeated flag chips in common flows; keep advanced access rather than deleting CLI capabilities.
- The second semantic command grammar and parallel mutable command/field/preview representations. Retain incomplete editor text separately from the last valid request.
- Parsing prose to decide follow-up actions (`commands.answers`) and launch identity (`LAUNCHED`). Introduce a structured machine-readable result channel alongside human output, with explicit result identities and available actions. Do not scrape a differently worded error to decide whether to offer overwrite.
- Output histories owned by widgets, unbounded duplicate string lists, and unconditional detail reads.

The shared concepts should be few and concrete: **target, request, preview, operation, result**. They need owners and tests; they do not require a generic plugin framework or an event-bus rewrite. Avoid replacing today's small local functions with an abstraction larger than the workflows it serves.

**Closes when:** one target feeds picker/preview/execution; one operation owns its lifecycle/output; one validated request feeds CLI and UI. New common workflows need less bespoke glue, and diagnostic output remains human-readable and copyable.

## Recommended decision order

This is prioritization for the next design stage, not an implementation round.

1. **Restore trust:** preview side effects, target scope, multi-Run truth, operation ownership, visible cancellation, readable confirmations and complete logs.
2. **Make working paths efficient:** merge selection/detail views; adopt explicit launch summaries and artifact actions; fix keyboard access and compact layouts.
3. **Make long sessions efficient:** incremental readers, bounded output, refresh/retry, reusable presets and history.
4. **Only then expand surfaces:** richer visualization, remote convenience and optional web companion.

Do not measure success by the number of exposed commands. Proposed acceptance targets to negotiate: no repeated target entry in the inspect-failure/retry flow; no hidden running operation; no misleading preview; all primary actions reachable at 80×24; clearly bounded memory; and measured responsive input while logs grow. These are desired outcomes, not claimed benchmark results.
