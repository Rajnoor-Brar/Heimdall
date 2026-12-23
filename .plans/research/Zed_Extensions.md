# **Zed Editor Extensions Engineering Report: Architecture, AI Extensibility, Security, Performance, and VS Code Contrasts (2026)**

As of December 2026, Zed's extension platform is intentionally **headless, protocol-first, and WebAssembly-sandboxed**, contrasting sharply with Visual Studio Code's expansive, workbench-mutating JavaScript plugin model1. Zed's documentation lists six core extension feature categories—**languages (Tree-sitter grammars, queries, and LSP bridges)**, **debuggers (DAP adapters and debug locators)**, **themes**, **icon themes**, **snippets**, and **MCP servers**—of which **five remain open for new registry submissions** following a major 2026 architectural shift that deprecated Agent Server (ACP) extensions, Slash Command extensions, and new MCP Server extension submissions in favor of open cross-editor registries and plain-file agent primitives2. Procedural extension logic is written in Rust against zed\_extension\_api (latest published release **0.7.0** on crates.io, compatible with Zed 0.205.x and later; **0.8.0** remains unreleased on main), compiled to the **wasm32-wasip2** Component Model target, and executed inside Zed's native **Wasmtime** host via versioned WebAssembly Interface Types (WIT)2.

For teams supporting repositories with **custom build tools, proprietary file formats, and non-standard directory structures**, this headless boundary dictates the exact engineering strategy. Zed extensions cannot render custom sidebar panels, webviews, status bar widgets, tree views, or custom binary editors3. Instead, deep project tooling is decomposed across native editor layers: Tree-sitter grammars and nine .scm query types (including runnables.scm and redactions.scm) handle syntax, structure, secret masking, and inline run buttons11; thin Rust/Wasm shims bootstrap out-of-process Language Server Protocol (LSP) and Debug Adapter Protocol (DAP) servers plus two-phase debug locators11; Icon Themes map custom directory names and exact file stems13; workspace .zed/tasks.json templates bind runnable tags, ZED\_\* context variables, and Git worktree hooks14; and AI workflows layer on native **MCP servers**, **Agent Skills (SKILL.md)**, and **AGENTS.md** instructions rather than bespoke Wasm code15.

Two operational caveats govern production adoption through late 2026\. First, while Wasmtime confines extension code to a per-extension WASI working directory, Zed ships with **wildcard host capabilities** (process:exec, download\_file, npm:install) enabled by default unless narrowed in user settings, and Zed's OS-level Agent Sandboxing (Seatbelt, Bubblewrap, Windows 11 AppContainer) explicitly **does not sandbox extensions, LSPs, DAPs, or tasks**18. Second, high-severity vulnerabilities disclosed in 2025–2026—including arbitrary code execution via .zed/settings.json LSP overrides (CVE-2025-68432), an initial Restricted Mode bypass for tasks and debug configs (GHSA-j58f-3f5r-956h), and a Zip Slip sandbox escape in download\_file extraction (CVE-2026-27800)—underscore that extension authors and enterprises must enforce defense-in-depth across Worktree Trust, capability allowlists, and artifact pinning20.

## **Extension Capabilities and Extension Points (2026)**

Zed extensions are Git repositories anchored by a root extension.toml manifest (schema\_version \= 1) that declares metadata (id, name, version, authors, description, repository) alongside capability-specific tables2. Most extensions—themes, icon themes, snippets, and pure Tree-sitter languages—require **zero Rust code**; custom Rust compiled to Wasm is strictly reserved for bootstrapping and customizing language servers, debug adapters or locators, and legacy context servers2.

| Capability Category | Manifest / Directory Entry Point | Requires Rust/Wasm? | 2026 Registry Status | Primary Use Case for Custom Projects |
| :---- | :---- | :---- | :---- | :---- |
| **Languages & Grammars** | languages/\<lang\>/config.toml, \*.scm, \[grammars.\<id\>\] | No (unless LSP included) | Active | Custom file formats, DSLs, syntax highlighting, outlining, text objects, redactions, inline run buttons11 |
| **Language Servers (LSP)** | \[language\_servers.\<id\>\], semantic\_token\_rules.json | Yes | Active | Diagnostics, semantic tokens, completions, go-to-definition, code actions, custom workspace indexing7 |
| **Debuggers & Locators (DAP)** | \[debug\_adapters.\<id\>\], \[debug\_locators.\<id\>\], debug\_adapter\_schemas/\*.json | Yes | Active | Custom runtimes, binary/script debugging, auto-converting project build tasks into debug targets12 |
| **Themes** | themes/\*.json (Schema v0.2.0) | No | Active | Custom UI, syntax, editor, and ANSI terminal palettes25 |
| **Icon Themes** | icon\_themes/\*.json (Schema v0.3.0), icons/\*.svg | No | Active | Visual differentiation of custom file stems, extensions, and domain-specific directory names13 |
| **Snippets** | snippets \= \["./snippets/\<lang\>.json"\] | No | Active | Language-scoped or global JSON boilerplate templates26 |
| **MCP Context Servers** | \[context\_servers.\<id\>\] | Yes | **Deprecating** (new PRs blocked; \#59351) | Migrating to official MCP Registry and native context\_servers settings5 |
| **Agent Servers (ACP)** | Deprecated (v1.5.0) | N/A | **Deprecated** (removed from submissions) | Replaced by cross-editor ACP Registry and agent\_servers settings4 |
| **Slash Commands / Docs** | Deprecated (run\_slash\_command, index\_docs) | Yes (legacy) | **Deprecated** (removed from submissions) | Replaced by Agent Skills (SKILL.md) and MCP Prompts/Tools5 |

### **Deep Language Support, Tree-sitter Queries, and Custom File Formats**

Unlike editors that separate regex syntax grammars from structural tooling, Zed uses **Tree-sitter** as a unified parsing foundation across nine .scm query files inside languages/\<lang\>/, paired with config.toml metadata11. Each language defined by an extension **must declare its own \[grammars.\<name\>\] entry** in extension.toml pinned to a Git repository (supporting file:// URLs during local development) and a commit SHA rev (preferred over the backward-compatible commit alias)11. Zed's registry policy explicitly forbids reusing built-in grammars or another extension's grammar so upstream AST node changes cannot silently break downstream queries31.

In languages/\<lang\>/config.toml, file recognition relies on path\_suffixes (literal suffix matches; **glob patterns are not supported**) and first\_line\_pattern (a regular expression ideal for shebangs or magic header lines in extensionless custom formats)11. The manifest also governs line\_comments, tab\_size (default 4), hard\_tabs (default false), word\_characters, ordered debuggers preference for the New Process Modal, line-pattern and syntax-aware indentation (increase\_indent\_pattern, decrease\_indent\_pattern, and decrease\_indent\_patterns aligning clauses like else against valid\_after captures), auto-closing brackets with scope exclusions (not\_in \= \["string", "comment"\]), and \[overrides.\<scope\>\] blocks (such as overriding completion\_query\_characters inside strings)11.

| Query File | Core Captures & Directives | Editor Capability Powered |
| :---- | :---- | :---- |
| highlights.scm | 43 standard theme captures (@keyword, @type, @function, @property, @string.special, etc.); right-to-left fallback chains (e.g., (type\_identifier) @type @variable) | Primary incremental syntax highlighting with graceful theme fallback11 |
| brackets.scm | @open, @close, (\#set\! rainbow.exclude) | Pair matching, jump-to-bracket, and opt-out rainbow bracket colorization11 |
| outline.scm | @name, @item, @context, @context.extra, @annotation | Symbol outline panel, breadcrumbs, and Assistant doc/attribute awareness11 |
| indents.scm | @indent, @start, @end, @outdent, @start.\<name\> | Syntax-driven auto-indentation and block-clause alignment with config.toml11 |
| injections.scm | @injection.language, @injection.content, (\#set\! injection.language "...") | Embedded sub-languages (e.g., SQL, YAML, or custom DSL blocks inside host files)11 |
| overrides.scm | Scope captures (e.g., (comment) @comment.inclusive); exclusive by default unless suffixed .inclusive | Context-sensitive editor behavior (disabling quote auto-close in comments, custom completions)11 |
| textobjects.scm | Function and section around/inside captures (e.g., @function.around, with if/ic falling back to around captures when no inside capture exists) | Vim and Helix structural motions (\[\], \]m, text-object selection; Zed v0.165+)11 |
| redactions.scm | Redaction syntax node captures | Automatic masking of secrets/sensitive syntax nodes during multiplayer collaboration and screen sharing11 |
| runnables.scm | @run (gutter button anchor), custom captures exported as ZED\_CUSTOM\_\<name\> (@\_name excluded), (\#set\! tag \<tag\>) | Inline editor play buttons bound to Zed Tasks and debug scenarios11 |

Two query boundaries matter when adapting grammars from other editors. First, while tags.scm is common in Neovim and Tree-sitter CLI ecosystems for cross-file symbol indexing, it is not documented among Zed's supported extension query files and community reports confirm it is not implemented in Zed's language loader11. Second, Zed themes resolve only standard highlight scopes; experimental depth-encoded scopes (such as @string.depth.1 used in some TextMate ports) are ignored by Zed's renderer34.

For semantic intelligence, extensions register one or more LSP servers under \[language\_servers.\<id\>\] with name, languages \= \[...\] (matching config.toml's name field), optional opt\_in\_languages \= \[...\] (a subset of languages skipped by the "\*" wildcard unless users opt in explicitly), and optional \[language\_servers.\<id\>.language\_ids\] mapping Zed language names to LSP identifiers (such as "TSX" \= "typescriptreact")11. Extensions can also ship a semantic\_token\_rules.json next to config.toml to supply default styling rules (token\_type, token\_modifiers, style, colors, underline, strikethrough, font\_weight, font\_style) whenever users switch semantic\_tokens from "off" (default) to "combined" or "full"11.

### **Debuggers, Two-Phase Debug Locators, Themes, Icon Themes, and Snippets**

Debugger extensions register \[debug\_adapters.\<id\>\] in extension.toml and **must** include a JSON configuration schema (either explicitly via schema\_path or at the default path debug\_adapter\_schemas/\$DEBUG\_ADAPTER\_NAME\_ID.json)12. Implementing get\_dap\_binary and dap\_request\_kind exposes the adapter to .zed/debug.json (and imported .vscode/launch.json) sessions, while dap\_config\_to\_scenario converts generic configurations from Zed's New Process Modal into adapter-specific launch arguments12.

Especially valuable for custom build pipelines is \[debug\_locators.\<id\>\], which can be contributed even by extensions that do **not** provide a debug adapter7. A locator executes a two-phase resolution protocol: first, dap\_locator\_create\_scenario inspects each candidate Zed task (such as a custom build or run script) and optionally rewrites it into a DebugScenario carrying a pre-launch build task; second, after that build task succeeds, Zed invokes run\_dap\_locator to inspect build outputs and return a debugger-agnostic DebugRequest that any compatible adapter converts via dap\_config\_to\_scenario7. For interpreted languages or deterministic binary paths, omitting the build field on DebugScenario skips phase two entirely7.

Declarative visual and template extensions remain tightly scoped by design. **Theme extensions** place Theme Family JSON files under themes/ validated against https\://zed.dev/schema/themes/v0.2.0.json (designable visually via Zed's Theme Builder, introduced in February 2026\) and must contain themes exclusively when published5. **Icon Theme extensions** pair icon\_themes/\*.json (https\://zed.dev/schema/icon\_themes/v0.3.0.json) with SVG assets under icons/, mapping directory\_icons, chevron\_icons, file\_icons, file\_suffixes, exact file\_stems (such as Makefile), and **named\_directory\_icons** (expanded/collapsed icons keyed to specific directory names)13. **Snippet extensions** declare relative paths in extension.toml (snippets \= \["./snippets/rust.json"\]), resolving scopes by lowercased language name with path separators stripped (PL/X maps to plx.json; JSX maps to javascript.json) or snippets.json for global snippets; only JSON format is supported, and when a snippet specifies an array of prefixes, Zed uses only the first prefix26.

### **Designing for Custom Tools, File Formats, and Directory Structures Without UI Extensions**

Because Zed's extension API is strictly headless—offering no custom sidebar panels, tree views, status bar items, webviews, virtual filesystems, or arbitrary Command Palette commands3—supporting a complex custom project requires composing extension points with native workspace configuration:

1. **Custom File Formats and Embedded DSLs:** Ship a dedicated language extension with a Tree-sitter grammar, path\_suffixes/first\_line\_pattern, injections.scm (for DSLs embedded inside YAML, JSON, Markdown, or source files), outline.scm (for symbol navigation), redactions.scm (for secret-bearing config fields), and an LSP server delivering diagnostics, completions, code actions, and formatting11.  
2. **Custom Directory Structures and Monorepo Layouts:** Use named\_directory\_icons and file\_stems in an Icon Theme for immediate visual orientation in the Project Panel13. Push workspace-layout resolution into your LSP server via worktree.root\_path() and worktree.read\_text\_file() inside language\_server\_initialization\_options and language\_server\_workspace\_configuration7. Because Zed extensions cannot contribute custom virtual filesystems or tree explorers, expose domain-specific structural queries through LSP Workspace Symbols, Code Actions, Document Links, or an MCP server3.  
3. **Custom CLIs, Test Runners, and Build Systems:** Pair runnables.scm (tagging executable blocks and exporting parsed metadata as ZED\_CUSTOM\_\* environment variables) with repository .zed/tasks.json templates bound via "tags": \["\<your-tag\>"\]11. Tasks inherit login-shell initialization and expose rich editor context (ZED\_WORKTREE\_ROOT, ZED\_MAIN\_GIT\_WORKTREE, ZED\_FILE, ZED\_RELATIVE\_DIR, ZED\_SYMBOL, ZED\_SELECTED\_TEXT, and Git Graph variables ZED\_GIT\_SHA/ZED\_GIT\_REF)14. Automate linked Git worktree bootstrapping (copying .env files or generating local configs) using "hooks": \["create\_worktree"\], bind interactive CLI/TUI tools (such as custom dashboards or lazygit) to shortcuts in keymap.json via task::Spawn with "reveal\_target": "center", and wire custom formatters through settings.json's multi-step formatter pipeline14.  
4. **Custom Debug Workflows:** Implement a \[debug\_locators.\<id\>\] extension that intercepts custom build or run tasks and resolves artifact paths into DebugRequest payloads for existing adapters like CodeLLDB, debugpy, or custom DAP servers7.

## **Extension Architecture and the Rust/WebAssembly Runtime**

Zed executes procedural extensions inside its native Rust process via crates/extension\_host, powered by **Wasmtime** (wasmtime \+ wasmtime-wasi) implementing the WebAssembly Component Model10. Rather than exposing internal editor structures or a dynamic scripting runtime, Zed enforces a strict, versioned contract using **WebAssembly Interface Types (WIT)** (wit-bindgen ^0.41 on the guest side in zed\_extension\_api 0.7.0, and wasmtime::component::bindgen\! with async: true, trappable\_imports: true on the host side)7.

![][image1]  
As this architecture illustrates, the guest crate exports a single Component implementing wit::Guest via zed::register\_extension\!(MyExtension), backed by a single global EXTENSION: Option\<Box\<dyn Extension\>\> instance7. At compile time, zed\_extension\_api embeds a 6-byte version signature into the Wasm custom section zed:api-version (\#\[unsafe(link\_section \= "zed:api-version")\])7. When Zed loads an extension on its BackgroundExecutor, wasm\_host/wit.rs reads that ABI version and dispatches to the matching historical WIT linker so extensions compiled against older zed\_extension\_api releases continue running without recompilation across Zed upgrades, while newer API versions can be staged exclusively on Dev and Nightly release channels before graduating to Stable10.

### **API Version Compatibility Matrix (0.0.1 through Unreleased 0.8.0)**

Extensions compiled against a newer zed\_extension\_api cannot run on older Zed binaries8. As of December 2026, **0.7.0** is the latest published version on crates.io (generating bindings from ./wit/since\_v0.6.0), whereas Zed's main branch already declares an unreleased **0.8.0** crate version7.

| Zed Version Floor | Supported zed\_extension\_api Range | Notable Architectural Milestones |
| :---- | :---- | :---- |
| 0.128.x (through 0.149.x) | 0.0.1 (scaling to 0.0.6 at 0.131.x, 0.1.0 at 0.149.x) | Initial Wasmtime WIT host, core LSP command and file download APIs8 |
| 0.162.x (through 0.186.x) | 0.0.1 – 0.2.0 (scaling to 0.5.0 at 0.186.x) | http\_client, process::Command, settings, MCP context servers, initial DAP support8 |
| 0.192.x | 0.0.1 – 0.6.0 | wit/since\_v0.6.0 interface baseline, DAP locators (dap\_locator\_create\_scenario, run\_dap\_locator)7 |
| 0.205.x\+ (Current Stable) | 0.0.1 – **0.7.0** | **Windows path fix:** resolves std::env::current\_dir / \_\_wasilibc\_cwd in WASI so Windows path workarounds can be removed7 |
| Unreleased (main) | **0.8.0** *(not yet on crates.io)* | Adds LSP JSON schema callbacks, constructible LanguageServerId::new / ContextServerId::new, GithubReleaseAsset.digest, lsp::Symbol.container\_name, LanguageSettings.preferred\_line\_length/hard\_tabs; breaking typed IPv4/IPv6 DAP hosts and removal of Architecture::X869 |

Version 0.8.0 has no committed release date because publishing is blocked on a larger structural change in Zed, even as individual API additions continue landing on main9. Production extensions must pin **zed\_extension\_api \= "0.7.0"** from crates.io rather than tracking 0.8.0 from git9.

### **Complete Extension Trait and Host Primitives (zed\_extension\_api 0.7.0)**

Every procedural extension implements pub trait Extension: Send \+ Sync, which defines 19 methods—only new() is mandatory, while the remaining 18 provide safe default stubs returning Err(...), Ok(None), Ok(Vec::new()), or None7:

| Domain | Trait Methods on zed\_extension\_api::Extension | Supporting Host Types & Functions |
| :---- | :---- | :---- |
| **Lifecycle** | new() \-\> Self | register\_extension\!, current\_platform() \-\> (Os, Architecture)7 |
| **LSP Execution & Config** | language\_server\_command, language\_server\_initialization\_options, language\_server\_workspace\_configuration, language\_server\_additional\_initialization\_options, language\_server\_additional\_workspace\_configuration | Worktree (id, root\_path, read\_text\_file, which, shell\_env), settings::LspSettings, settings::LanguageSettings, set\_language\_server\_installation\_status7 |
| **LSP UI Formatting** | label\_for\_completion, label\_for\_symbol | lsp::{Completion, CompletionKind, InsertTextFormat, Symbol, SymbolKind}, CodeLabel, CodeLabelSpan::{code\_range, literal}7 |
| **Debugger & Locators** | get\_dap\_binary, dap\_request\_kind, dap\_config\_to\_scenario, dap\_locator\_create\_scenario, run\_dap\_locator | DebugAdapterBinary, DebugTaskDefinition, DebugConfig, DebugScenario, DebugRequest, TaskTemplate, StartDebuggingRequestArgumentsRequest, resolve\_tcp\_template7 |
| **Artifact Acquisition & I/O** | *(Called inside LSP/DAP/MCP methods)* | download\_file(url, path, DownloadedFileType), make\_file\_executable, latest\_github\_release, github\_release\_by\_tag\_name, node\_binary\_path, npm\_install\_package, npm\_package\_installed\_version, npm\_package\_latest\_version, http\_client::{HttpRequest, HttpRequestBuilder, HttpResponse, HttpResponseStream}, process::Command7 |
| **Deprecated / Legacy AI** | context\_server\_command, context\_server\_configuration, complete\_slash\_command\_argument, run\_slash\_command, suggest\_docs\_packages, index\_docs | ContextServerId, ContextServerConfiguration, Project, settings::ContextServerSettings, KeyValueStore, SlashCommand\*5 |

The two language\_server\_additional\_\* hooks warrant special attention for polyglot and custom-tool projects: they allow an extension (such as a framework or DSL plugin) to inject additional initialization options or workspace configuration into *another* target language server—for instance, registering custom plugins or schema paths into a TypeScript or JSON language server7.

### **Critical WASI Compilation and Cross-Platform Nuances**

Compiling Rust to **wasm32-wasip2** introduces cross-platform and toolchain behaviors that differ fundamentally from native Rust crates and routinely cause silent bugs when overlooked:

| WASI / Toolchain Pitfall | Root Cause | Required Pattern |
| :---- | :---- | :---- |
| **Compile-time \#\[cfg(target\_os \= ...)\]** | A single .wasm binary targets WASI and runs across macOS, Linux, and Windows; host-OS cfg branches compile out2. | Branch dynamically at runtime on zed::current\_platform() returning (Os, Architecture)2. |
| **Host environment via std::env::var** | Guest WASI environment is stripped and does not expose login shell variables or user PATH2. | Query worktree.shell\_env() and worktree.which("binary")39. |
| **Filesystem scope & Windows path hacks** | std::fs is confined to extensions/work/\<id\>; Zed translates Windows/Unix paths automatically, and 0.7.0 fixed std::env::current\_dir on Windows5. | Read project files via worktree.read\_text\_file(relative\_path) and remove legacy Windows leading-slash workarounds on 0.7.039. |
| **Async runtimes (tokio, async-std)** | Although Wasmtime invokes host imports asynchronously on BackgroundExecutor, all guest Extension methods are synchronous7. | Use synchronous http\_client, download\_file, and process::Command host imports directly7. |
| **Tree-sitter ABI 14 silent rejection** | Zed 0.225+ upgraded to Tree-sitter 0.25.x, requiring ABI 15 (0f000000); ABI 14 (0e000000) loads config.toml status text yet renders zero highlighting53. | Recompile grammars with Tree-sitter 0.25+ (npx tree-sitter build \--wasm .)53. |
| **wasi-sdk-25 \_\_wasi\_init\_tp failure** | Auto-downloaded wasi-sdk-25 has been reported emitting \_\_wasi\_init\_tp imports that Zed's Wasm runtime fails to instantiate54. | Point WASI\_SDK\_PATH to **wasi-sdk-24** (root directory containing bin/clang) when compiling grammars locally2. |

## **AI and Agent Extensibility in Zed (2026)**

Between late 2025 and late 2026, Zed systematically dismantled editor-specific Wasm AI extensions in favor of **open cross-editor protocols and plain-file conventions**4. Teams building AI integrations for Zed should align directly with this decoupled stack rather than investing in deprecated extension traits.

![][image2]

### **Agent Client Protocol (ACP) and the ACP Registry**

Launched on January 28, 2026 in collaboration with JetBrains, the **Agent Client Protocol (ACP)** separates agent execution from editor interfaces ("implement once, work everywhere")6. Rather than maintaining editor-specific extensions, agent teams publish once to the **ACP Registry** (distributing Claude Code, Codex CLI, GitHub Copilot CLI, OpenCode, Gemini CLI, Cursor, Pi Coding Agent, and Poolside), shipping updates immediately across Zed and JetBrains IDEs without waiting on editor extension review queues6.

As of **Zed v1.5.0**, ACP extensions were formally **deprecated**; new extension submissions are rejected, previously installed extension agents auto-migrate to their registry equivalents, and registry installations take precedence if both are present4. Internal or custom ACP agents require no extension at all—they register directly under agent\_servers in settings.json:

```json
{
  "agent_servers": {
    "internal-platform-agent": {
      "type": "custom",
      "command": "node",
      "args": ["~/tools/platform-agent/index.js", "--acp"],
      "env": {}
    }
  }
}
```

External Agents run as separate processes and own their own authentication, subscriptions, model configuration, and native instruction loaders, while Zed hosts thread UI in the Agent Panel and Threads Sidebar and can forward Zed-configured MCP servers over ACP55.

### **Model Context Protocol (MCP) Context Servers**

Zed natively supports **MCP Tools** and **MCP Prompts**, including dynamic **notifications/tools/list\_changed** hot-reloading so servers can add, remove, or modify tools at runtime without restarting17. MCP Resources, Sampling, Discovery, and Elicitation are not yet built into Zed's native MCP client (Zed invites community contributions to add them)17.

Crucially, **MCP server extensions (\[context\_servers.\<id\>\]) are actively being deprecated** in favor of the official MCP Registry (https\://registry.modelcontextprotocol.io/, tracked in zed-industries/zed\#59351, \#59353, and \#59355, opened June 15, 2026\)28. To ease migration, **new MCP extension submissions to zed-industries/extensions are no longer accepted**5. Existing binary or NPM-based MCP extensions remain runnable (and can still be side-loaded internally as dev extensions via context\_server\_command and context\_server\_configuration), but the durable path for 2026 and beyond is publishing to the official MCP Registry and configuring context\_servers directly in settings.json17:

```json
{
  "context_servers": {
    "custom-local-tool": {
      "command": "/usr/local/bin/my-project-mcp",
      "args": ["--stdio"],
      "env": { "LOG_LEVEL": "info" }
    },
    "remote-bearer-mcp": {
      "url": "https://mcp.internal.example.com/mcp",
      "headers": { "Authorization": "Bearer <token>" }
    },
    "remote-oauth-mcp": {
      "url": "https://mcp.example.com/mcp"
    }
  }
}
http://googleusercontent.com/visual_element_2toml
[profile.release]
opt-level = "z"
lto = true
codegen-units = 1
strip = true
```

### **Hot-Path Runtime and Protocol Efficiency**

Minimizing Wasm boundary work begins by omitting Cargo.toml and src/lib.rs entirely for purely declarative grammar, theme, icon, or snippet extensions, which eliminates Wasmtime instantiation altogether2. For procedural extensions, the two highest-frequency WIT hot paths are debug locators and LSP label formatters. Zed invokes dap\_locator\_create\_scenario across every registered locator for every candidate task in a buffer, so official docs explicitly direct authors to check lightweight command or tag fields and **return None immediately** before allocating, parsing, or querying Worktree12. Similarly, label\_for\_completion and label\_for\_symbol cross the Wasmtime boundary per candidate; keep them strictly limited to lightweight CodeLabel slicing with zero I/O or subprocess calls7.

For server startup and editing responsiveness, cache resolved LSP and DAP binary paths on struct MyExtension, check the extension's local work directory before hitting the network, throttle upstream GitHub or NPM release checks (since get\_dap\_binary executes on every new debug session), and report progress via set\_language\_server\_installation\_status12. If an extension registers an auxiliary linter or secondary LSP alongside a primary language server, declare opt\_in\_languages so Zed's "\*" wildcard does not eagerly launch redundant background processes11. Finally, Tree-sitter runs incrementally on background threads without blocking typing—which is why Zed leaves LSP semantic\_tokens "off" by default11. When building a custom project LSP, implement **Incremental Text Document Synchronization** (TextDocumentSyncKind.Incremental) so edits ship compact deltas instead of full documents, and adopt **LSP 3.17 Pull Diagnostics** (textDocument/diagnostic with previousResultId) to replace redundant push-storm recomputations with cached Unchanged responses (targeted at \~0.2 ms cache hits in modern server designs such as Angular's LSP proposal)61.

### **Memory Efficiency Considerations**

No primary Wasmtime per-extension memory benchmark or documented guest heap limit for Zed's extension\_host was found in official documentation; community reviews describe Zed's overall RAM consumption qualitatively as noticeably lower and flatter than Electron-based editors29. Within Zed's documented architecture, memory discipline focuses on three boundaries.

First, because register\_extension\! persists a single global EXTENSION singleton for the lifetime of the loaded component7, retaining large worktree.read\_text\_file strings, full API JSON payloads, or unbounded caches inside struct MyExtension keeps that memory pinned indefinitely; store only compact scalar state such as cached binary paths and check timestamps. Second, always download tool archives through host-side zed::download\_file(url, path, DownloadedFileType) rather than buffering multi-megabyte archives inside the Wasm guest via http\_client, and prune superseded binary version directories inside extensions/work/\<id\> when upgrading so disk usage does not grow monotonically20. Third, while Wasmtime prevents extensions from leaking editor DOM nodes or crashing a shared V8 heap—common failure modes in VS Code extensions that leak undisposed createTextEditorDecorationType handles, trigger FileSystemWatcher \*\*/\* event storms, or overuse retainContextWhenHidden webviews64—**out-of-process LSP, DAP, and MCP child servers execute natively on the host OS without Wasm limits**19. Passing strict default directory excludes (target/, node\_modules/, .git/) through language\_server\_workspace\_configuration and gating secondary servers with opt\_in\_languages remain the primary levers for controlling total workstation RAM7.

## **Testing, Debugging, and Publishing Workflows**

### **Local Environment Setup and Fast Dev-Extension Iteration**

1. **Install the Rust WASI Target:** Install Rust via **rustup** and add WASI Preview 2 (rustup target add wasm32-wasip2)2. Homebrew-installed Rust toolchains fail Zed's extension builder; Nix users must explicitly include wasm32-wasip2 in their rust-overlay or fenix toolchain targets24.  
2. **Configure WASI\_SDK\_PATH for Grammars:** Zed downloads wasi-sdk automatically to compile Tree-sitter C parsers, or uses an existing directory set via WASI\_SDK\_PATH (containing bin/clang)2. On Windows—or if encountering invalid import '\_\_wasi\_init\_tp' with wasi-sdk-25—point WASI\_SDK\_PATH to **wasi-sdk-24** (or pre-build ABI 15 grammars/\<lang\>.wasm locally via npx tree-sitter build \--wasm .)34.  
3. **Iterate Quickly with Dev Extensions:** Invoke zed: install dev extension in Zed (or click **Install Dev Extension** on the Extensions page) and select the folder containing extension.toml; if a published version is already installed, Zed uninstalls it and displays **"Overridden by dev extension"**2. Because full UI dev-extension rebuilds take \~45 s on grammar-heavy extensions, validate Rust compilation in the terminal first with cargo build \--target wasm32-wasip2 (\~0.25 s incremental dev; \~1.70 s incremental release) before reinstalling in Zed67.  
4. **Avoid the Split-Brain Grammar Pitfall:** Local dev installs read .scm queries and config.toml directly from your working tree, while compiling parser Wasm from a Git clone at \[grammars.\<name\>\].rev cached under grammars/\<name\>/68. When changing grammar.js, either point repository temporarily to a file:// URL and delete the cached grammars/\<name\>/ folder before reinstalling, or push the grammar commit and update rev prior to modifying .scm queries11.

### **Testing and Debugging Matrix**

Unlike VS Code—which offers automated Extension Development Host runners (@vscode/test-cli, @vscode/test-electron)69—Zed's public extension docs do not provide an official headless GUI extension test harness. Production Zed extensions therefore layer four verification workflows:

| Layer | Command / Tool | What It Verifies |
| :---- | :---- | :---- |
| **Pure Rust Unit Tests** | cargo test (native host target) | Platform mapping, version/URL resolution, path sanitization, and settings parsing extracted into pure functions decoupled from Worktree (until 0.8.0 exposes constructible IDs)9 |
| **Wasm Target & CLI Packaging** | cargo build \--release \--target wasm32-wasip2 and crates/extension\_cli (zed-extension) | Validates WASI compilation, extension.toml schema, and zed:api-version WIT ABI exports matching Zed's registry CI59 |
| **Grammar & Pin-Drift Validation** | tree-sitter generate && tree-sitter test, npx tree-sitter build \--wasm ., upstream SHA checks | Verifies AST parsing, ABI 15 (0f000000) compliance, src/parser.c freshness, and that extension.toml rev exists upstream34 |
| **Live Runtime Inspection** | zed \--foreground, zed: open log, dev: open language server logs (stderr \+ RPC Messages), dev: open language server stats, dev: open debug adapter logs, dev: open acp logs | Streams println\!/dbg\! output from Wasm extensions, replays individual LSP RPC requests with timing stats, traces DAP traffic (with debugger.log\_dap\_communications: true), inspects ACP messages, and checks MCP status dots in Settings \-\> AI \-\> MCP Servers2 |

### **Publishing, Licensing, and Maintenance (zed-industries/extensions)**

Publishing to Zed's extension registry is pull-request driven against **zed-industries/extensions**, enforced by automated CI (ci.yml running Rust 1.90, wasm32-wasip2, and a pinned zed-extension CLI) alongside human review72:

1. **Satisfy Licensing (Mandatory since October 1, 2025):** Place a license file prefixed LICENSE or LICENCE (case-insensitive) **directly inside the extension directory**—if your extension resides in a subdirectory configured via path, a repository-root license fails CI and must be placed or symlinked inside that subdirectory76. Exactly **9 licenses** are accepted: **Apache 2.0, BSD 2-Clause, BSD 3-Clause, CC BY 4.0, GNU GPLv3, GNU LGPLv3, MIT, Unlicense, and zlib**76. This requirement covers only the extension code itself, not external LSP or DAP binaries downloaded at runtime76.  
2. **Meet Naming and Scope Prerequisites:** Use a unique, kebab-case id excluding the words zed and extension, suffixed appropriately when single-purpose (\-language-server/\-lsp, \-debugger, \-theme, \-icon-theme/\-icons, \-snippets); write all user-facing text in English; avoid duplicating existing registry extensions; exclude bundled LSP/DAP binaries and Git LFS filters; omit Rust code from grammar-only extensions; and do not submit new MCP, ACP, or slash-command extensions5.  
3. **Submit via Personal Fork:** Fork zed-industries/extensions to a **personal GitHub account** (not an organization, enabling Zed maintainers to push quick fixes to your PR), add your public repository as an **HTTPS Git submodule** (no SSH git@ URLs, checked out on a branch rather than a detached commit) at extensions/\<extension-id\>, add its \[\<extension-id\>\] entry (with optional path and matching version) to extensions.toml, and run **pnpm sort-extensions** so extensions.toml and .gitmodules pass CI sorting checks72.  
4. **Follow Queue Rules and Automate Releases:** Limit each PR to **exactly one extension**, hold **at most three open PRs** simultaneously, test manually at the exact submitted submodule commit, and respond to maintainer feedback within **3 weeks** to prevent automatic closure5. Once merged, CI compiles the Wasm and grammars from source and publishes the packaged archive to Zed's registry/S334. Subsequent updates bump the submodule (git submodule update \--remote extensions/\<id\>) and extensions.toml, optionally automated on tag pushes using huacnlee/zed-extension-action@v2 (pinning the commit SHA)77. If an extension becomes unmaintained, Zed's FAQ allows transfer, removal, or community/Zed-staff takeover only with written owner permission or **6 weeks** of documented unresponsiveness31.

## **Key Contrasts with Visual Studio Code Extensions (Through Late 2026\)**

Comparing Zed against Visual Studio Code (current through **VS Code v1.150**, released December 9, 202680) reveals a sharp architectural divide: VS Code optimizes for **maximum workbench plasticity** inside a shared Node.js/Electron platform, whereas Zed optimizes for **native performance, strict headless boundaries, and protocol delegation**1.

![][image3]

### **Shared Node.js Extension Host vs. Per-Extension Wasmtime Isolation**

VS Code isolates extensions from its Electron renderer DOM, yet all local extensions share a single Node.js Extension Host process—meaning one extension blocking the event loop (such as loading hundreds of unbundled node\_modules files instead of bundling via esbuild, spawning child\_process.execSync, triggering a slow workspaceContains:\*\*/... ripgrep scan, or watching \*\*/\* via FileSystemWatcher) degrades every other extension65. VS Code also terminates the Extension Host strictly **5 seconds** after window close while shutting down the renderer immediately, causing async renderer API calls inside deactivate() (such as globalState.update) to fail with Canceled85. Zed's per-extension Wasmtime/WASI instances eliminate cross-extension heap interference and JavaScript code-loading stalls while delegating heavy static analysis to standalone LSP and DAP child processes10.

### **Workbench UI Plasticity vs. Headless Purity**

VS Code exposes **42 documented contributes.\* points**88—including TreeView, CustomEditorProvider, Webview (noting Microsoft archived @vscode/webview-ui-toolkit in January 2025, shifting community teams toward @vscode-elements/elements89), NotebookSerializer/NotebookController, Testing API (createTestController with FileCoverage), FileSystemProvider for Virtual Workspaces, Timeline API (finalized in v1.145, November 2026), localization (package.nls.json \+ vscode.l10n.t), and over 20 direct vscode.languages.\* providers (22 core providers documented in the programmatic language guide alone) that operate without LSP91. Zed exposes none of those UI surfaces today: community RFC \#53403 and experimental zed-industries/embedded\_gpui explore future sandboxed GPUI components over WIT/IPC—and Zed spun GPUI into its own Apache 2.0 repository in December 2026—but no extension UI API has shipped3. Teams porting a VS Code extension with custom visual panels must therefore re-express those workflows in Zed through LSP Code Actions, terminal TUIs launched via task::Spawn, or external web/CLI interfaces3.

### **Programmatic AI Extensibility vs. Registry Decoupling**

Both editors retired first-generation chat hooks in 2025–2026—VS Code deprecated Chat Participants and Tool Sets (and removed \#installExtension, \#runCommand, and \#newWorkspace from Local agent sessions in v1.145), while Zed deprecated ACP, slash-command, and new MCP extensions5. Yet VS Code extensions retain rich programmatic AI APIs: registering editor-aware languageModelTools (vscode.lm.registerTool), custom languageModelChatProviders, dynamic mcpServerDefinitionProviders, interactive **MCP Apps** rendering buttons and forms inside chat, direct LLM requests (vscode.lm.selectChatModels), and workspace.isAgentManaged checks (finalized in v1.150, December 2026\)80. Instruction discovery also diverges: VS Code/Copilot **combines** nested AGENTS.md files along directory paths alongside glob-scoped .github/instructions/\*.instructions.md (applyTo), whereas Zed Agent loads only a single **first-match-wins** project instruction file15.

### **Trust, Sandboxing, and Packaging Governance**

VS Code desktop extensions run unsandboxed in Node.js (unless authored as browser-sandboxed Web Extensions targeting vscode.dev via browser entry points and vscode.workspace.fs105), relying on declarative capabilities.untrustedWorkspaces (true \| false \| "limited", restrictedConfigurations, and vscode.workspace.isTrusted) plus Webview CSP/nonce/localResourceRoots hygiene106. Zed enforces WASI sandboxing on extension code and adds OS-level Agent Sandboxing, yet ships with wildcard default granted\_extension\_capabilities and currently lacks a public API for Wasm extensions to separate user-scoped from worktree-scoped merged settings18.

Finally, distribution models sit at opposite poles. VS Code authors bundle pre-built .vsix archives across nine platform targets (win32-x64 through alpine-arm64 and web), publish odd/even minor pre-release tracks via **OIDC / Trusted Publishers** (@vscode/vsce \>= 4.0.0, ahead of Azure DevOps global PAT retirement on January 27, 2027), and run automated Electron or headless Linux (xvfb-run \-a) integration tests69. Zed requires one of nine accepted open-source licenses and compiles every extension's Rust and Tree-sitter Wasm from source inside zed-industries/extensions CI—strengthening supply-chain auditability for the extension shim itself (while downloaded LSP/DAP binaries remain external) at the cost of human-reviewed PR latency, English-only UI constraints, and no official pre-release channel or private marketplace mechanism beyond local dev-extension installs2.

### **Practical Dual-Editor Strategy for Custom Tooling Teams**

For an engineering organization supporting proprietary file formats, internal CLIs, and bespoke directory layouts across developers using both Zed and VS Code, the highest-leverage architecture in 2026 concentrates logic into **five shared, editor-agnostic assets** wrapped by minimal editor shims:

1. **One Tree-sitter Grammar Repository (ABI 15\)** powering Zed syntax, outline, redactions, and runnables (paired with a lightweight TextMate grammar if VS Code needs non-LSP syntax highlighting)11.  
2. **One Standalone LSP Binary** implementing incremental document sync, LSP 3.17 pull diagnostics, semantic tokens, and custom workspace layout discovery—launched by a small Rust/Wasm Zed shim and a thin vscode-languageclient wrapper11.  
3. **One Standalone DAP Binary** (where debugging applies), wired to Zed via get\_dap\_binary and debug locators and to VS Code via DebugAdapterExecutable or DebugAdapterServer12.  
4. **One Standalone MCP Server** (stdio or Streamable HTTP with OAuth), published to the official MCP Registry or configured per workspace so Zed Agent/ACP and VS Code Copilot share identical domain tools17.  
5. **Shared AGENTS.md and SKILL.md Files** avoiding shadowed legacy .cursorrules files in Zed, keeping skills in flat directories, and mirroring or symlinking between .agents/skills/ and .github/skills/ across dual-editor teams15.
