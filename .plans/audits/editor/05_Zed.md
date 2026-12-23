# Zed: supported extension options and limits

Stage 1 capability audit, checked 2026-12-23. No Zed package currently exists under `editor/`. **ZD-01–ZD-10 are P3 opportunities, overlap I-81, and remain unbuilt.** Prioritize authoring and operating workdirs; do not promise VS Code workbench parity. Official live documentation and the published API were checked, but no installed Zed build was identified or exercised.

## ZD-01 — Color theme · supported

Zed accepts theme-family JSON covering light/dark appearance, UI/editor colors, syntax styles and ANSI terminal colors. Reuse semantic palette roles from `palette.yaml` through a separate generator target; VS Code color keys are not Zed keys. [Theme extension guide](https://zed.dev/docs/extensions/themes).

Candidate value: consistent scientific-card roles and readable long-session light/dark choices alongside C++/Python. Domain knowledge belongs in grammar/LSP layers. Preserve the user's ability to choose another theme. The existing contrast findings carry over as acceptance questions, not colors to copy unquestioningly.

**Check:** validate against Zed's documented theme schema, render the shared corpus, measure contrast/selection/focus/ANSI pairs and compare semantic tokens on/off. Similar role intent is useful; pixel-identical editor chrome is not a portable promise.

## ZD-02 — Folder and file icons · supported

`icon_themes/*.json` plus SVG assets support `file_stems`, `file_suffixes`, `file_icons`, default/expanded directory icons, chevrons and `named_directory_icons`. This can cover the [domain inventory](02_Domain_Inventory.md), including named workdir and machine folders. [Icon Theme guide](https://zed.dev/docs/extensions/icon-themes).

Do not mechanically translate VS Code filename/parent-qualified rules into Zed stems. Compound suffix precedence, dotfiles, case and full-name-versus-stem behavior need fixtures on the chosen version. The schema provides association fields, not an arbitrary role-detection callback. An arbitrary study-root name and dynamic partial/complete state cannot be inferred from a static icon theme.

**Check:** marker files, `Makefile`, `.complete`, `jets.yoda.gz`, `jets.yoda.h5`, `.in`, `.C` and named collapsed/expanded directories; inspect assets and attribution. Keep ordinary-language fallback coverage when selecting the Heimdall icon theme.

## ZD-03 — Grammars, structure and snippets · supported

Zed uses Tree-sitter grammars and queries. Language metadata recognizes literal `path_suffixes` and a first-line regex; suffixes are not globs. Queries cover highlights, brackets, outline, indentation, injections, text objects, overrides, redactions and runnables. [Language extension guide](https://zed.dev/docs/extensions/languages).

| Candidate | Useful workdir behavior | Closure check |
|---|---|---|
| `.cmnd` | Settings/particle/value scopes, comments, outline by command family, safe completion hooks | ED-08 card corpus; grammar parses incomplete edits and current native forms |
| YODA text | Object outline/folding, numeric fields, paired blocks and object-path navigation | Version/type fixtures from the reader; truncated and large files remain responsive |
| TOML | Existing syntax with Heimdall semantic service | Work marker/errand/import/preset/tool/report associations; do not define a replacement language for every `.toml` |
| Herwig/MadGraph/Whizard/Rivet | Grammar where ordinary language support does not fit | Correct dialect and file routing for real shipped-tool fixtures; optional ambiguous `.in` association |
| Embedded languages | Targeted card raw strings or fenced examples | A tested injection route; do not assume an unrelated extension can modify all bundled C++ queries |
| Snippets | Configuration, quantities, tool declarations, cards and analysis boilerplate | [Snippet manifest support](https://zed.dev/docs/extensions/snippets); placeholders rather than invented physics settings; scope by actual language name |

The VS Code TextMate JSON is not a Zed parser. A Tree-sitter grammar and its queries need their own source, revision and tests. Reuse the domain corpus and vocabulary. Language packaging policy requires a declared grammar per supplied language; assess registry grouping before combining unrelated HEP dialects.

**Check:** pin a grammar revision, run its parse/query corpus and install a dev extension on the target Zed release. Do not adopt the research report's universal ABI or compiler-workaround claims without reproducing the exact target failure.

## ZD-04 — Native diagnostics and LSP · supported with client negotiation

Rust/Wasm extension hooks can launch a language server, supply initialization/workspace settings and format completion/symbol labels. The published [Extension trait](https://docs.rs/zed_extension_api/0.7.0/zed_extension_api/trait.Extension.html) exposes these protocol integrations. A shared Heimdall LSP can deliver the [DG catalogue](03_Shared_Diagnostics.md) through Zed's native editing/Problems/navigation behavior; it should not reconstruct a sidebar through diagnostics.

Coexist with the selected TOML server. Zed's current [TOML page](https://zed.dev/docs/languages/toml) points to TOML grammar support and a Tombi language-server extension; do not assume every Zed user runs Taplo. Schema configuration/dialect support is a separately tested backend choice. A secondary server can remain opt-in, respecting the user's existing language server selection.

Zed supports LSP semantic tokens and extension-provided token mappings, but they are opt-in in the inspected language documentation. The research says the opt-in server wildcard is `*`; the current guide uses **`...`**. Use the current manifest/settings reference rather than copying that example.

**Check:** inspect actual negotiated LSP capabilities for diagnostics, code actions, definition/references, symbols, rename, hints, links and tokens. Run the shared unsaved-buffer/import corpus in Zed and VS Code, including secondary-server coexistence. Do not assume CodeLens, custom LSP commands or every optional 3.17 feature has matching UI support. No native preflight on edits (ED-10).

## ZD-05 — Tasks, runnables and actions · supported within defined routes

Zed supports global/worktree task files and language-provided tasks. Tasks carry command/args/cwd/env and can bind query runnable tags; user keybindings can invoke `task::Spawn`. Creation hooks exist for Git worktrees, rather than a general-purpose extension event bus. [Tasks guide](https://zed.dev/docs/tasks).

Useful candidates: explicit Check/Plan/card-origin inspection, run/watch/logs, draw/report, and a selected module build. A runnable on a configuration could invoke a **plan** task first; it must not make a tiny play button an unexpected expensive Run. Run identity, selected configuration, saved-versus-buffer text and target root must be visible. Shell quoting must handle captures and arbitrary paths without command injection.

A task can launch Heimdall's existing CLI/TUI or open existing output through ordinary system tools. This offers the operational workflow without a custom panel. Hooks must not auto-copy scientific state, build programs or launch studies merely because an agent creates a Git worktree. A Git worktree and a Heimdall study workdir are different concepts.

**Check:** harmless scratch tasks confirm variable substitution, cwd, env, rerun/cancel behavior and selected configuration. No auto-run/build from opening a file, selecting a code action or importing tasks. Confirm task termination does not imply stopping a detached overseer.

## ZD-06 — Environment and debugging · supported with host boundaries

Zed's launch path influences process/project environments. CLI-launched projects inherit that shell's environment; launcher-started projects obtain shell/project environment separately. [Environment guide](https://zed.dev/docs/environment). Use `Worktree.root_path`, `shell_env`, `which` and `read_text_file` through the [Worktree API](https://docs.rs/zed_extension_api/0.7.0/zed_extension_api/struct.Worktree.html). `std::env` in a Wasm guest is not the host login shell.

Candidate setup: open from a trusted loaded `gjallarhorn` shell, or explicitly configure a task/server bootstrap per worktree. Keep selected stack/root paths out of global settings where several workdirs could interfere. Terminal environment does not automatically synchronize every LSP/DAP/MCP process. Do not serialize whole environments into agent context; the loader also sources machine-specific shell code.

Reuse existing C++/Python adapters: Zed already has native [DAP client support](https://zed.dev/docs/debugger). A custom debug **locator** can translate a Heimdall module task into an existing executable/scenario without implementing another debugger. Locators may work independently of a DAP adapter; a two-phase build/locate route exists when outputs are not known initially. [Debugger extension guide](https://zed.dev/docs/extensions/debugger-extensions).

**Check:** breakpoints in a scratch module/Python script with the correct source/library paths and environment; a missing binary produces guidance rather than an automatic build. A locator must reject unrelated tasks cheaply. Any build is explicit and isolated; never silently rebuild the shared physics programs or plugins.


Continue with [workbench limits, AI, packaging and remote operation](05a_Zed_Workflows_AI.md).
