# Zed: workbench limits, agents and runtime

Continuation of the [Zed capability audit](05_Zed.md). ZD-07–ZD-10 are P3 opportunities, overlap I-81, and remain unbuilt. Checked 2026-12-23; no editor runtime was exercised.

## ZD-07 — Workbench UI, status, watchers and events · no general public parity

The inspected public Extension trait and feature documentation have **no arbitrary custom Activity Bar, TreeView, status-bar item, webview/custom binary editor, filesystem-provider or general command/event registration API**. This is a statement about the audited public contract, not Zed core internals or a promise about future APIs. Rust/Wasm does not grant a plugin access to native GPUI views.

| VS Code idea | Available Zed route to investigate | Limit/check |
|---|---|---|
| Assignment/Run tree | Project Panel icons, language outline/workspace symbols, CLI/TUI task | No custom persistent domain tree; evaluate whether navigation is sufficient |
| Live Run badge/status bar | Watch task/TUI, language-server status or explicit query | No custom status widget; avoid fake error diagnostics for normal run progress |
| Check/Plan actions | Language runnables, tasks, native LSP code actions | Test actual supported command execution; no arbitrary global command contribution assumed |
| Workspace watcher | LSP/backend owns its bounded dependency watches | No general Wasm watch callback; backend lifecycle and reconnection must be designed |
| ROOT/YODA preview | Existing CLI/browser/output viewer; text summaries via language/agent tools | No extension custom-editor API; do not smuggle rich UI through completion labels |
| Repository lifecycle automation | Documented task hooks and existing agent protocols | No universal VS Code-style `onDid*` event bridge |

**Check:** a usable workdir journey using only published APIs. If the essential user experience needs unsupported custom UI, record a Zed limitation or upstream dependency. Do not turn that limitation into a hidden native helper that bypasses extension policy.

## ZD-08 — AI aid · native protocols and files

Zed's native MCP client documents tools/prompts and tool-list refresh, with local/remote server configuration. Use a shared Heimdall server for scoped explanation, imports, records and products; it does not automatically see unsaved editor buffers. [MCP guide](https://zed.dev/docs/ai/mcp). The same domain result can serve either editor; caller/root identity and effects still need explicit contracts.

`AGENTS.md` supplies project guidance; Zed Agent uses the first matching supported project instruction file, so older `.rules` or Copilot files can shadow it. External agents have their own loaders. [Instructions guide](https://zed.dev/docs/ai/instructions). Skills are reusable `SKILL.md` packages with project/user scope. [Skills guide](https://zed.dev/docs/ai/skills). Preserve the generated `heimdall context` owner rather than fork a factual manual into several agent files.

External agents integrate over ACP and generally own their model/auth/tools/configuration; ACP registry/custom configuration is relevant if a specialized agent is actually wanted. Heimdall tooling does not itself require a new agent. [External Agents guide](https://zed.dev/docs/ai/external-agents). There is no equivalent in the inspected Wasm API to VS Code's direct `lm.selectChatModels` or in-process LM tool registration.

**Check:** Zed Agent, one intended external agent and no-agent mode; instruction shadowing, denied tools, unavailable server and explicit work root. Begin with read-only outputs and evidence links. A native run/build/download/clean tool is a separate effectful capability; an MCP prompt is not authorization to mutate a study. Do not assume MCP Resources, Sampling, Elicitation or MCP Apps rendering from another editor carries over.

## ZD-09 — Packaging and distribution · split required for registry themes/icons

Theme extensions must contain only themes; icon-theme extensions only icons. Language extensions target their language/dialects. New MCP, ACP-agent and slash-command extension submissions are not accepted under the inspected publishing prerequisites; native MCP configuration and ACP registry are the durable routes. [Publishing prerequisites](https://zed.dev/docs/extensions/publishing/prerequisites). Existing MCP-extension instructions remain documented while migration is in progress; runtime capability and acceptance of new submissions are distinct.

Use declarative packages without Rust where possible. Rust/Wasm is needed for custom server/debug glue, with a published API version compatible with the chosen Zed floor. `latest` resolved to 0.7.0 during this audit; do not infer installed-editor compatibility from that alone. Theme/icon assets can share source roles with VS Code but need separate manifests/generator targets. Licensing ED-05 still applies.

**Check:** validate manifests/assets/licenses, grammar queries and Wasm target; install dev packages at the exact intended commit and follow registry requirements if publication is later requested. No package was installed, dependency fetched or registry submitted here.

## ZD-10 — Remote operation and runtime permissions · supported constraints

Under Zed remote development, UI/parsing and server-side tools have different placement; LSP/tasks/terminals run near remote files. [Remote guide](https://zed.dev/docs/remote-development). Do not silently use the local machine's Himinbjorg for a remote workdir. MCP/agent placement needs an explicit separate check.

Extension capability controls cover process execution, downloads and npm installation. Wasm confinement does not make a spawned native checker safe or read-only. [Capability guide](https://zed.dev/docs/extensions/capabilities). Honor existing installations and user restrictions; do not auto-fetch a physics stack or server binary on opening an ordinary file.

**Check:** local and SSH worktrees, two stack selections, lost connection, unavailable process capability and offline startup. Useful lexical navigation should survive while native validation is explicitly marked unavailable.
