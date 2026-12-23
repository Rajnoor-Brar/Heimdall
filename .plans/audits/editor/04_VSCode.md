# VS Code: supported extension options

Stage 1 capability audit, checked against official documentation on 2026-12-23 and [current packages](01_Current_State.md). Primary audience: author and operator of a workdir. **VC-01–VC-10 are P3 opportunities, overlap I-81, and remain unbuilt.** “Supported” means the public platform surface exists; each closure check still needs a Heimdall prototype. No minimum editor release or suite structure is approved.

## VC-01 — Color and semantic roles · supported

VS Code separates workbench colors, TextMate token styles and semantic-token styles. Build on the existing palette/generator, adding mappings for the domain languages rather than embedding physics knowledge in a theme. [Color Theme guide](https://code.visualstudio.com/api/extension-guides/color-theme).

Candidate coverage: editor/sidebar/activity/status/panel surfaces; focus, selection, diff/merge, peek, Problems, terminal ANSI and debug states; `.cmnd` namespace/setting/particle/value/comment distinctions; YODA object/type/path/metadata/numeric roles; readable TOML table/key/value references. Existing C++/Python semantic tokens remain the compiler/server's job. ROOT classes should use standard type/class tokens wherever possible, rather than a brittle list of names to color.

**Check:** render the same workdir corpus under light, dark and user high-contrast settings, with semantic highlighting on/off and another theme. Measure ED-07's contrast pairs and alpha overlays. Theme selection must be optional and independent of language features.

## VC-02 — File icons, product icons and decorations · supported

`contributes.iconThemes` covers defaults, exact file/folder names, expanded/root folders, suffixes and language IDs; light/high-contrast overrides are available. Matching is case-insensitive, supports compound extensions and certain single-parent qualifiers, but not arbitrary globs or content detection. A `.C` entry cannot safely promise case-sensitive distinction from `.c`. One selected file icon theme replaces the user's active icon set. [File Icon Theme guide](https://code.visualstudio.com/api/extension-guides/file-icon-theme).

Use the [inventory](02_Domain_Inventory.md) for domain overrides, retain a normal-language baseline, and make open/collapsed choices deliberate. A root named `Study` cannot acquire a workdir role merely because it contains `heimdall.toml`; live decorations/views can add that knowledge. `productIconThemes` and `icons` serve workbench glyphs, a separate optional scope from file icons.

**Check:** resolve all definitions/assets in the packaged theme; inspect ambiguous suffixes, compound/compressed names, differently named work roots and both folder states. Confirm selecting another file icon theme leaves all operational features functional.

## VC-03 — HEP languages and parsers · supported, new grammars required

TextMate grammars supply lexical scopes; semantic tokens add resolved meaning. Neither is a native physics parser. Grammar injections can highlight a card embedded in a specifically recognized C++ raw string, but must avoid recoloring every C++ string. [Syntax Highlight guide](https://code.visualstudio.com/api/language-extensions/syntax-highlight-guide).

| Candidate | User-visible value | Scope/closure check |
|---|---|---|
| `.cmnd` | Correct comments, settings, particle commands, lists and values; domain snippets | ED-08 corpus plus installed-version metadata; snippets must not invent physics defaults |
| YODA text | Block matching, object outline, paths, metadata, numeric columns and fold ranges | Supported versions/types from the actual reader; malformed/incomplete blocks; huge file budget |
| TOML | Keep ordinary TOML language identity; add Heimdall definitions/completions | Role-sensitive schemas and DG-01–08; no global takeover of all TOML |
| Other cards | Reuse YAML/Tcl/XML; explore Herwig, MadGraph, Whizard and Rivet `.plot` dialects | Real cards for each shipped tool; `.in`/`.dat` associations scoped or opt-in |
| Embedded cards | Opt-in raw-string/fenced-block highlighting, targeted completions | Correct language routing and source ranges without touching unrelated strings |

A shared parser can feed diagnostics and metadata, but a Zed Tree-sitter grammar does not automatically install as a VS Code TextMate grammar. Generate/share test corpora and semantic vocabulary; choose the parser implementation later.

## VC-04 — Native language intelligence · supported

VS Code supports direct language providers and out-of-process LSP clients. An LSP is attractive for shared VS Code/Zed semantics; direct providers are cheaper for a small VS Code-only feature. The [language-server guide](https://code.visualstudio.com/api/language-extensions/language-server-extension-guide) describes that boundary.

Candidate native interactions: Problems diagnostics with related imports; schema/documentation hover; completion of keys/tool names/analyses/quantities/tags/paths; go-to-definition and references across imports; document/workspace symbols; quick fixes; folding; semantic tokens; CodeLens for Check/Plan; inlay hints for inherited values or point counts; safe rename with a preview. Source owners and semantic acceptance cases live once in [shared diagnostics](03_Shared_Diagnostics.md).

**Check:** the same edited-buffer corpus gets the expected ranges/results in native Problems/navigation; incomplete TOML remains usable; diagnostics cancel when stale; Taplo/Tombi/other TOML provider coexistence causes no duplicate or contradictory completion/formatting. Schema support is not equivalent to full native preflight.

## VC-05 — Tasks, debugging and environment · supported with domain limits

Task providers can discover/resolve workdir tasks and use `ProcessExecution`, `ShellExecution` or `CustomExecution`. Direct process arguments avoid shell interpretation; a shell task needs explicit quoting. [Task Provider guide](https://code.visualstudio.com/api/extension-guides/task-provider).

Useful task candidates: explicit Check, Plan, Show card origins, Run, Draw, Report, Watch/logs, and build a selected module. Show the work root, configuration, target stack and concrete command. Native checks inherit ED-10's effects. Starting runs, rebuilding hashed programs, deleting, archiving, synchronizing and changing machine state are distinct user actions with cost/confirmation appropriate to their effect. Opening a file or accepting a completion must not trigger them. Task cancellation and overseer stop are different lifecycle actions; closing the editor must not terminate a detached Run.

Reuse Python/C++ DAP adapters for user programs. A `DebugConfigurationProvider` can prepare a launch/attach scenario; custom DAP is justified only for a real runtime lacking one. [Debugger guide](https://code.visualstudio.com/api/extension-guides/debugger-extension). Preserve the selected executable, libraries, cwd, args and isolated output location. Never rebuild `App_Pythia`, `App_yd2rt` or an analysis plugin automatically to make debugging work. A debugger build changes identity and may change optimization/behavior.

Environment options: launch the editor from an already loaded trusted shell; explicit task/profile bootstrap through `gjallarhorn.sh`; or a per-workdir environment adapter. Terminal profiles, shell-execution events/links and scoped `environmentVariableCollection` are public APIs. Terminal mutation does not retroactively configure the extension host, LSP, debug adapter or an already-running terminal. [Environment collection API](https://code.visualstudio.com/api/references/vscode-api#EnvironmentVariableCollection).

Do not copy all of `process.env` into settings or agent context. Derive the allowed paths from [gjallarhorn](../../../gjallarhorn.sh) and [env loader](../../../env/heimdall_env.sh); source them only as a trusted explicit setup action. In particular `RIVET_ANALYSIS_PATH` is set by the Rivet tool per run, not globally by that loader. Build flags are owned by [rules.mk](../../../framework/make/rules.mk); even Make evaluation can regenerate `flags.mk`, so an include-path query must not casually run `make`.

**Check:** local/SSH sessions, two workdirs/stacks, spaces/metacharacters, absent binaries, existing terminals and editor restart. Debug a scratch user program with breakpoints and correct headers; verify no production binary/cache changed and no Run was launched by discovery.


Continue with [workbench, AI, runtime and packaging options](04a_VSCode_Workbench_AI.md).
