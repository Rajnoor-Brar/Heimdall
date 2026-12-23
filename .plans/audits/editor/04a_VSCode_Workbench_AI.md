# VS Code: workbench, agents and runtime

Continuation of the [VS Code capability audit](04_VSCode.md). VC-06–VC-10 are P3 opportunities, overlap I-81, and remain unbuilt. Checked 2026-12-23; platform support is distinct from a tested Heimdall integration.

## VC-06 — Activity Bar, trees, status and events · supported

A native view container can hold TreeViews with contextual actions and welcome content. [Tree View guide](https://code.visualstudio.com/api/extension-guides/tree-view). A candidate workdir view could expose Assignments → Errands → Configurations, Runs → Points/Tasks → Products/Logs, and a compact environment/tool-origin view. This is a possible information model, not an approved screen layout. Keep code/stack internals secondary to the user's active work.

One concise status item could identify active workdir/stack and whether a check is stale or Runs need attention; a language status item can carry per-document validation state. File decorations can distinguish generated/partial/stale artifacts with labels/tooltips as well as color. These use the [window/language APIs](https://code.visualstudio.com/api/references/vscode-api#window). Use normal editor icons/theme colors. Progress and one completion/failure notice can help a detached workflow without recurring notifications.

Watch marker/config/card/tool metadata and selected Run summaries. Buffer-change events drive unsaved diagnostics; file events alone miss them. Folder/configuration/save/rename/delete/trust changes invalidate the correct root's cache. `createFileSystemWatcher` supports bounded relative patterns and must be disposed. [Watcher API](https://code.visualstudio.com/api/references/vscode-api#workspace.createFileSystemWatcher). Do not recursively watch event data, results, the whole stack, forge downloads or every log. Coalesce bursts, handle atomic replace, recover missed events by an explicit refresh, pause hidden views and reject stale async results. Remote Slurm state needs a service/CLI adapter, not an assumed local watcher.

**Check:** synthetic many-point tree, rapid edits, branch switch, root move, task completion, log rotation and disconnected SSH; bounded event/process counts; no wrong-root action (ED-12). Avoid assuming a poll interval before measuring the runner's own publication cadence.

## VC-07 — Previews and less essential workbench surfaces · supported options

| Surface | Potential workdir use | Boundary/check |
|---|---|---|
| Read-only custom editor | YODA/ROOT object browser, curve summary, provenance | [Custom Editor API](https://code.visualstudio.com/api/extension-guides/custom-editors); lazy/bounded reads, no event generation or macro execution; original file stays available as text/binary |
| Webview | Existing generated HTML/report/plot comparison | Theme, sanitize and constrain resources; send incremental updates; no untrusted script from a workdir |
| Notebook | A deliberately designed study-analysis notebook | [Notebook API](https://code.visualstudio.com/api/extension-guides/notebook); new document/execution contract and maintenance cost, not a prerequisite for existing TOML work |
| Test Explorer | Explicit configuration validation cases | [Testing API](https://code.visualstudio.com/api/extension-guides/testing); never call a cheap config check a successful physics test or auto-run study generation |
| Virtual documents / filesystem | Read-only resolved card, merged config, remote record | URI identity and disposal; never create an editable illusion over generated state |
| Timeline | File/Run provenance events and comparisons | [Timeline guide](https://code.visualstudio.com/api/extension-guides/timeline) documents a 1.145 floor; verify the target release/types before enabling |

**Check:** choose only a demonstrated user need, prove bounded memory and disposal on repeated open/close, verify read-only behavior and compare rendered numbers with the existing reader. Native navigation and existing output viewers may already suffice.

## VC-08 — Integrated AI access · supported, harness-dependent

| Route | Heimdall use worth exploring | Boundary/check |
|---|---|---|
| Extension LM tools | Read active unsaved config, diagnostics, selected root, current debug context | `languageModelTools` + `lm.registerTool`; inspect only requested/root-scoped context and test actual agent tool discovery. [Tool guide](https://code.visualstudio.com/api/extension-guides/ai/tools) |
| Shared MCP server | Explain keys, resolve imports, inspect records, list products or compare Runs | Server runs outside editor APIs; no direct access to unsaved buffers without a bridge. Native config/agent plugin can work without a running extension host. [MCP guide](https://code.visualstudio.com/api/extension-guides/ai/mcp) |
| Packaged guidance | Workdir invariants, generated `heimdall context`, analysis/plan/diagnosis skills | `chatInstructions`, `chatAgents`, `chatSkills`, `chatPromptFiles` are documented contributions. Keep one factual owner, use scoped guidance, and test each harness's loader. [Contribution reference](https://code.visualstudio.com/api/references/contribution-points) |
| Direct model API | User-requested explanation of a diagnostic or proposed edit | `lm.selectChatModels` / model request; consent, missing model, quota/cancellation and previewed edits. Keep deterministic validation usable without AI. [LM API](https://code.visualstudio.com/api/extension-guides/ai/language-model) |
| Model provider / MCP App | Institution-hosted model or interactive chat review | Optional separate product scope. Plain-text results must remain useful; an app button is not authorization to run physics |

Current official guidance recommends plugins/tools over deprecated Chat Participants; compatibility depends on Copilot/Local/other harnesses. An extension cannot assume it controls every installed agent's instructions, tool permissions or sessions. [AI extensibility overview](https://code.visualstudio.com/api/extension-guides/ai/ai-extensibility-overview).

**Check:** begin with explicitly scoped read-only tools; return evidence URIs, framework/tool versions, checked buffer version and “not checked” states. Test no agent/model installed, tool disabled, denied action and a malicious instruction inside a card/log. Any later run/build/download/clean tool needs the same concrete target/effect review as the native command. Domain results should come from shared validation, not an AI's invented option list.

## VC-09 — Runtime placement and trust · supported constraints

Use a workspace-side companion near files/tools under SSH/containers; declarative assets can remain lightweight. Do not assume `uri.fsPath`, local paths or cross-host extension exports work everywhere. [Remote extension guide](https://code.visualstudio.com/api/advanced-topics/remote-extensions). A browser-only extension cannot launch Heimdall/Python/native processes; visual support can work while native operations are unavailable. [Web Extensions guide](https://code.visualstudio.com/api/extension-guides/web-extensions).

Declare limited/untrusted/virtual-workspace behavior and guard command handlers, not only menu visibility. Untrusted folders may get text/static metadata help; running workspace plugins or the environment loader requires trust. [Workspace Trust guide](https://code.visualstudio.com/api/extension-guides/workspace-trust). Use installed/configured binaries before proposing downloads. Marketplace packages cannot depend on proposed APIs. [Proposed API rules](https://code.visualstudio.com/api/advanced-topics/using-proposed-api).

**Check:** trusted/untrusted local, SSH, virtual and browser-only fixture matrix; inspect actual extension-host location and process cwd. Permission denied, missing root and no native backend must have honest usable states.

## VC-10 — Packaging choices · supported, unresolved

Options: keep independently installable theme/icons/languages plus a workdir companion and optional AI component; offer an extension pack for convenience; or one runtime package with optional visual selection. Independent visual packages preserve user choice and avoid loading operational code for someone who only wants a theme. No public publisher/install route was selected.

**Check:** package complete assets/licenses, explicit minimum API versions and useful offline installation; inspect VSIX contents, activation and native integration on the chosen release. ED-01–07 are prerequisites to a credible distribution claim. Existing old `engines.vscode` floors do not prove availability of newer AI/Timeline APIs.
