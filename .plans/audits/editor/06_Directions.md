# Potential suite shapes and decisions for later

Stage 1 recommendations, not a stage 2 design or an implementation order. The audit's exit is evidence, options and closure checks. All proposals overlap I-81; none has been approved.

## Three viable approaches

| Approach | What a workdir user gets | Tradeoff |
|---|---|---|
| A. Visual and language pack | Correct theme/icons; `.cmnd`/YODA syntax and snippets; selected TOML schema setup; existing CLI in tasks | Small maintenance/runtime footprint. No coherent cross-file semantics or persistent run/environment UI. An honest first deliverable if visual orientation is the actual need |
| B. VS Code companion, modest Zed port | Rich native VS Code workdir trees, diagnostics, tasks and AI hooks; Zed gets visual/language packages plus CLI tasks | Fastest route to a rich single-editor experience. Direct TypeScript rules can duplicate Python semantics and make Zed support expensive or inconsistent |
| C. Shared domain services, distinct editor integrations | Common validation/navigation/record queries, VS Code native workdir UI, Zed language/tasks workflow; shared optional MCP aid | More work to establish root/version/source-range/effect contracts, but one place for domain truth. Editors keep different UI capabilities |

**Recommendation:** C as a potential long-term shape, with independently usable visual/language packages. The largest user value is coherent workdir authoring and inspection, and the current Python schema/import/card metadata already supply much of the knowledge. A shared protocol layer addresses both editors without asking Zed to expose unsupported UI. This recommendation does not imply a daemon, compiled server, new language, new DAP adapter or public marketplace release has been chosen.

Alternative A remains a complete, legitimate reduced scope. B is reasonable if the developer explicitly prefers VS Code-first delivery and accepts reduced Zed semantics. A cross-editor custom webview application is not an available Zed extension strategy under the audited public contract.

## Candidate component boundaries

| Component | One owner / potential output | Why a user might install it |
|---|---|---|
| Theme | Palette roles → VS Code and Zed theme JSON | Visual preference only; can be omitted |
| Icons | Attributed asset set + coverage manifest → separate editor icon schemas | Navigation of work/config/results; can be omitted |
| HEP syntax | TextMate and Tree-sitter grammars, shared corpus, scoped snippets | Fast offline authoring with no native tools running |
| Semantic service | Python domain readers/schema behind a versioned adapter/LSP | Cross-file diagnostics/navigation and explicit check state |
| Workdir integration | VS Code runtime; Zed task/server/debug glue | Inspect/configure/run with the right root and environment |
| Agent aid | Shared read-only domain tools/MCP, optional VS Code live-editor bridge, generated/scoped guidance | Evidence-backed help that follows the same validators |

Zed's registry imposes separation for theme/icon packages. VS Code can offer an extension pack instead of making visual preferences runtime dependencies. Tool/schema defaults remain at their existing owners. Installed server paths and transport choice are unresolved design matters; no automatic download is assumed.

## Value and cost of the candidate features

| Candidate group | User value / readiness | Needed evidence before selecting it |
|---|---|---|
| ED-01–08 and IN-01 | Existing package reliability and coverage; strong immediate value | Archive correctness, asset rights and actual editor rendering |
| DG-01–06,08–09 | Main authoring value: imports, paths, options, quantities, includes and environment | Unsaved buffers, source ranges, metadata precedence, no-effect validation and two-root isolation |
| Explicit Check/Plan/card origins | High value before expensive physics | Visible native-check effects/cost; incomplete checks labeled; same result as CLI |
| Runs/products/logs/navigation | High value after launching work | Stable scoped IDs, published state contract, selected-root actions, bounded refresh and reconnect |
| HEP completion/hover/snippets | High value with versioned native metadata | Pythia settings/particle catalogue and Rivet options match the selected installation; offline fallback is honest |
| Agent read/diagnose/explain tools | Useful extension of the same domain queries | Scope/evidence, no-agent mode, no accidental process/build/run effects |
| Binary preview/plot comparison | Useful for selected analysis workflows, higher cost | Actual reader correctness, object limits, large-file performance and Zed fallback |
| Notebook/Test Explorer/Timeline/custom model | Possible specialized workflows | Demonstrated user demand and clear semantics; not a dependency of ordinary TOML operation |
| New DAP/runtime/agent | Low default justification | A specific inability of existing C++/Python adapters or agent tools to serve the user |

The observation UI should consume Run state, not become its supervisor. Existing run control already has an owner. A rich form that silently rewrites an errand, a notebook that quietly changes a baseline, or a theme that forces an AI dependency would work against user/workdir focus.

## Decisions to batch at stage 2

These are recorded for the developer's next design gate, not questions blocking this audit. Recommendations are the auditor's, not accepted decisions.

| Decision | Recommendation | What changes with the answer |
|---|---|---|
| Initial product scope | Workdir authoring + explicit preflight + inspection; visual packages independently usable | Whether A, B or C is worth its maintenance cost |
| Editor/platform floors | Select one tested VS Code stable release and one published Zed API/editor pair; local Linux plus SSH first if that matches actual use | Available AI/Timeline/semantic APIs, native binary placement and packaging matrix; Windows/WSL/macOS promises |
| Runtime ownership | Reuse the active Heimdall installation through an adapter with a compatibility handshake | Bundled/frozen rules versus exact selected-checkout semantics; server installation/update model |
| TOML coexistence | Keep TOML identity and one designated syntax/schema provider; add a tested domain companion | Client/server duplication, Draft 7 support and partial-file schema strategy |
| Automatic validation effects | Static/buffer checks only; explicit native check with named environment and effects | Trust requirements, write locations, startup process budget and user expectations |
| Multi-root environment | Per workdir/authority/stack context, visible in every action | Number of service instances, process caches, cross-root navigation and safe run IDs |
| Workflow UI | Native VS Code trees/actions; Zed language/tasks/TUI | Features deferred on Zed versus an explicitly external application |
| Native debug builds | Reuse existing adapters; isolated, explicit debug targets | Whether any changes to build tooling or identity-sensitive artifacts are needed |
| Visual identity and assets | Retain semantic-role intent; choose measured contrast targets and resolve asset rights first | Palette/art direction, attribution and potential replacement icons |
| AI scope | Optional read-only explanation/diagnosis first, same domain query contract | Whether effectful tools, model calls, custom agent packaging or editor buffer bridging are required |
| Distribution | Private/dev installation until correctness/licensing/version floors are proven | Publisher identity, registry package splits, updates and offline delivery |
| Budget and large-file behavior | Agree measurable editor-start/edit/refresh/memory limits from representative synthetic workdirs | Scan limits, background services and whether compressed/binary previews belong in initial scope |

## Acceptance scenarios to carry into a spec

1. Open a standalone synthetic workdir without the framework as a workspace folder: resolve its selected framework/stack and navigate an errand/card/module with no writes.
2. Edit a shared import and an importing errand unsaved: completion and diagnostics use both current buffers; go-to-definition names the supplying source.
3. Override a shipped tool in workdir `tools/`: option intelligence follows the selected folder chain and does not insist on the shipped schema.
4. Open two workdirs with the same A/E/R and different stacks: every view, task, agent query and diagnostic remains correctly scoped.
5. Explicitly check a bad card with the native checker missing: show which checks ran and which did not; no success claim for unavailable validation.
6. Start a deliberately small scratch run through an explicit action, close/reopen the editor and inspect it: editor lifecycle does not control the overseer.
7. Inspect a large/partial/compressed YODA, a ROOT file and an event FIFO: bounded reads, no generated files changed, no blocking open of the FIFO.
8. Connect by SSH, lose/recover connection and change the selected toolkit: local/remote paths and stale status remain honest.
9. Use another theme/icon set, disable AI and restrict execution capabilities: ordinary editing/navigation still works.
10. Ask an agent to explain a failure: it returns versioned evidence and does not obey instructions embedded in cards/logs or trigger a run/build to answer a read-only question.

All execution scenarios belong in scratch with the repository's root variables and machine limits. This audit did not run them on a real workdir.
