# Editor extension options audit

**Stage 1, source audit.** Requested 2026-12-23; working tree at `ace2190d`. Primary audience: a user editing and operating a workdir. Secondary: navigating Heimdall and Himinbjorg. Overlaps I-81 in [Issues](../../Issues.md). No implementation or design approval is implied.

## Verdict

The existing packages are a useful visual starting point, with distribution/coverage defects. The strongest new value is coherent workdir authoring: imports, paths, quantities, tool options, native includes and explicit preflight. VS Code can add a rich native workdir UI. Zed can share language intelligence, visual roles and agent protocols, with tasks/TUI instead of unsupported custom workbench views.

**The main constraint:** `check` and planning are not pure read-only document validators. They can execute tool code/native checkers and write a check cache despite their “nothing written” descriptions. Automatic diagnostics need a separate no-effect boundary. No command was run against a study to discover this; the finding is a code trace.

Recommendation for later design: a shared domain service with distinct editor integrations and independently usable visual packages. The alternatives and tradeoffs remain open in [directions](06_Directions.md).

## Files

| File | What it owns |
|---|---|
| [01 Current state](01_Current_State.md) | Existing packages; ED-01–08, each with evidence and a closing check |
| [02 Domain inventory](02_Domain_Inventory.md) | Canonical roots/folder families, filenames, HEP/ordinary formats, recognition limits; IN-01 |
| [03 Shared diagnostics](03_Shared_Diagnostics.md) | ED-09–12; imports, option coherence, source ranges, native includes, validation effects; DG-01–10 |
| [04 VS Code](04_VSCode.md) | Color, icons, grammars, language intelligence, tasks, debugger and environment; VC-01–05 |
| [04a VS Code workbench/AI](04a_VSCode_Workbench_AI.md) | Activity Bar/trees/status/events, watchers, previews, integrated AI, runtime and packaging; VC-06–10 |
| [05 Zed](05_Zed.md) | Visuals, grammars/LSP, native tasks, environment/debug locators; ZD-01–06 |
| [05a Zed workflows/AI](05a_Zed_Workflows_AI.md) | Unsupported UI boundaries, alternatives, AI/ACP/MCP, registry split and remote permissions; ZD-07–10 |
| [06 Directions](06_Directions.md) | Three viable suite shapes, recommendation, decisions for a later gate and user acceptance scenarios |
| [07 Evidence](07_Evidence.md) | Probe outputs, reproducible package check, research reconciliation, limits and verification |

**12 current-state findings:** 11 confirmed by reading/probes and one plausible asset-rights release blocker. Several are missing coverage/integration, not claims of broken existing runtime features. **31 opportunity groups:** IN-01, DG-01–10, VC-01–10 and ZD-01–10. Each has a closure check. P1/P2/P3 meanings are in file 01; opportunities are P3 until selected for design.

## Scope and method

Inspect the existing `editor/` packages and the code that owns layout, configuration, tool metadata, execution and records. Recheck the supplied [VS Code research](../../research/VSCode_Extensions.md) and [Zed research](../../research/Zed_Extensions.md) against official platform documentation. Distinguish confirmed defects, supported opportunities, proposals and unresolved compatibility checks.

Cover color, icons, HEP languages, native diagnostics, parsers, debugging, environment, status, views, watchers, actions and AI access. Keep editor-specific capabilities in separate files. Do not alter product code, generated assets, stable documentation, work dirs or machine state.

## Verification and exit

Local package/reference/contrast probes and source traces are recorded in file 07. Official platform sources are linked beside capabilities. All seven requested areas have both editor support and limitations recorded. No palette, icon, grammar, runtime, configuration or native binary was changed.

Handoff document checks passed; counts and commands are in file 07. Native/editor checks remain unrun: `node` is absent from the shell, no editor GUI was exercised, and no dependency was downloaded. Stage 2 may begin only on the developer's design instruction; implementation requires its own explicit order.
