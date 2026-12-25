# Editing and sending a command

The most important question at Plan or Run is which version of which configuration the terminal will read. Keep the answer beside the action. These findings concern [I-81](../../Issues.md#L342).

## C1 · Plan can run a program and write files

**P1 · confirmed by reading · overlaps [ED-10](../editor/03_Shared_Diagnostics.md).** [Decision E6](../../design_plans/35_editor/00_Plan.md#L64) reserves immediate execution for reads. The [terminal hand-off](../../design_plans/35_editor/02_VSCode.md#L85) runs Plan immediately.

[The CLI](../../../framework/core/cli/run.py#L191) promises no writes. [Planning](../../../framework/core/tools/planning.py#L80) selects cards to check. On a cache miss with a checker present, [the checker path](../../../framework/core/tools/tools_check.py#L118) writes a card, starts a process and can persist its answer. Even when cache retention is off it uses a temporary file. This does not launch a physics Run.

**Recommendation.** Treat Plan as an action under E6. Label it `Plan…`, show the work dir and command, and leave the line waiting for Enter. Explain that planning can run card checks. Keep the fast point count available without planning. If one-click Plan is essential, the developer needs to decide whether E6 allows these effects.

**Closing check.** With a cold cache and a checker available in scratch, invoke Plan from the tree, the line above the configuration and the command palette. Before Enter there is no checker or cache write. Cancel leaves no pending command in the next terminal. After Enter the terminal shows the chosen configuration's plan.

## C2 · A saved errand can depend on unsaved files

**P1 · confirmed gap in the specification · impact plausible.** The [service](../../design_plans/35_editor/01_Service.md#L43) reads open buffers, including imports, presets and cards. The [prompt](../../design_plans/35_editor/02_VSCode.md#L88) covers the errand itself. A saved `jets.toml` can still use an edited [`ep.cmnd`](../../../tests/fixtures/work/configs/Demo/jets.toml#L100). The CLI [loads the saved errand](../../../framework/core/cli/run.py#L134) and [reads imports recursively from disk](../../../framework/core/errand/config_imports.py#L337). The command response [lists no affected files](../../design_plans/35_editor/01_Service.md#L131).

**Recommendation.** Identify unsaved inputs used by the selected configuration. Name them in the prompt. Offer `Save listed files`, `Use saved files` and `Cancel`. Leave unrelated edits alone. After saving, recheck that the configuration still exists. If using saved files, show the saved point count or omit it when unknown.

**Closing check.** Edit only an imported quantity, then only a card. Each action names the relevant input. Saving updates the preview, choosing disk uses the saved value, and cancellation or a failed save sends nothing. An unrelated dirty tab stays untouched.

## C3 · A check needs a scope and a time

**P2 · confirmed by reading · overlaps [I-351](../../Issues.md#L93).** The [status item](../../design_plans/35_editor/02_VSCode.md#L93) can say `Heimdall: checked`. [The service](../../design_plans/35_editor/01_Service.md#L72) skips checks that require planning and retains old findings during incomplete TOML. Today [check](../../../framework/core/cli/check.py#L117) omits the plot checks that [Plan](../../../framework/core/cli/run.py#L197) supplies. Phase 0 already covers that discrepancy. Even after the fix, an editor reading will have narrower coverage than a full check.

**Recommendation.** Use `Editor checks passed` only for the current document version. State which checks ran in the detail. During incomplete input, show `Incomplete TOML · previous results` if old findings remain. Suppress fixes based on earlier ranges. Distinguish a missing Pythia catalogue from a clean card.

**Closing check.** Introduce a wrong key, break the TOML before it, then repair both. Confirm the state changes, no old fix can edit the new text, and the old finding disappears. Repeat with no catalogue and with an error only planning can detect.

## C4 · Two work dirs can share one errand name

**P2 · confirmed gap in the specification.** [The tree](../../design_plans/35_editor/02_VSCode.md#L77) uses an errand's name to preserve focus. [Multiple roots](../../design_plans/35_editor/02_VSCode.md#L17) can both contain `Demo/jets`. [The service](../../design_plans/35_editor/01_Service.md#L126) already returns the work dir and file URI. [The existing list](../../../framework/core/ui/errand_facts.py#L60) groups by name within one work dir.

**Recommendation.** Use the work dir and file URI for row identity, plus the configuration key for its children. Keep names short. Include the parent work dir in the accessible label and terminal hand-off when names repeat.

**Closing check.** Open two scratch copies with different point counts. Expand the second, select its configuration, edit the first and refresh. Selection, expansion, file navigation and the proposed command must still belong to the second copy.
