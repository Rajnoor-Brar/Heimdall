# Native diagnostics and language intelligence

The strongest common opportunity is help while authoring a workdir: identify a wrong import, misspelt key, missing card or incoherent chain before spending a run. Syntax coloring, schema validation and native physics validation are separate layers. The editor must state which layer actually ran.

## ED-09 — An editor schema exists but is not integrated by these packages

**P2 · confirmed by reading · overlaps I-81, I-265.** [schema.json_schema:571](../../../framework/core/errand/schema.py#L571) generates [run.schema.json](../../../framework/schemas/run.schema.json) from the schema and shipped tool metadata. It already carries types, required keys, tool-specific properties and look settings. None of the three editor manifests configures a TOML server or this schema. This is an integration gap, not a missing schema generator.

The schema requires `[errand]`; [config_imports._form](../../../framework/core/errand/config_imports.py#L26) accepts partial imported files and presets without it. `_folder_options` uses shipped tool folders, whereas [tool_roots](../../../framework/core/primitives/paths.py#L582) resolves workdir, machine and shipped overrides. A static schema can therefore be wrong for a partial file or locally overridden shipped tool. `_look_json` also uses value types rather than every accepted-value enum; I-265 already tracks this.

**Closes when:** role-specific associations validate a full errand, partial import, preset, work marker, tool declaration and drawing/report independently; local tool overrides do not produce false errors. Generate schema changes at their owner. Compare the generated schema before claiming freshness; this audit did not regenerate it.

Do not use VS Code `jsonValidation` as if it automatically validates TOML. TOML schema support belongs to the selected TOML language server. Taplo documents local schema paths and include/exclude rules, while its [schema documentation](https://taplo.tamasfe.dev/configuration/developing-schemas.html) describes Draft 4 support. Heimdall emits Draft 7 `if`/`then` clauses, so schema dialect/conditional behavior needs an executable compatibility check, not an assumption.

## ED-10 — “Nothing written” is contradicted by the planning path

**P1 · confirmed by reading; not executed on a study · overlaps I-81.** [check.cmd_check](../../../framework/core/cli/check.py#L30) and [run.plan](../../../framework/core/cli/run.py#L182) describe checking/planning as writing nothing. Both reach [planning.build_plans:48](../../../framework/core/tools/planning.py#L48), which calls `tools_check.check_cards`. [tools_check:117](../../../framework/core/tools/tools_check.py#L117) chooses a disk cache; lines 133–143 create a card, execute the native checker and, when cache retention is enabled, write cached results. Without retention it still executes a checker using temporary storage. Missing checkers can produce a note and leave validation incomplete.

Planning also reaches [tool rendering](../../../framework/core/tools/tools_argv.py#L128), and [plugins.load](../../../framework/core/primitives/plugins.py#L20) executes Python modules loaded by path. Custom tool folders are an execution boundary. `check` can use multiple worker processes and plans potentially large point sets ([check.py:76](../../../framework/core/cli/check.py#L76)); it is not a cheap edit listener.

**Closes when:** instrument a scratch workdir and prove the chosen automatic validator writes only its own allowed storage, starts no native tool or project plugin, and returns bounded results on a large sweep. Separately document and test the effects of explicit native checking. No implementation or existing contract was changed here.

## ED-11 — Human errors lack a diagnostic protocol and source ranges

**P2 · confirmed by reading · overlaps I-81.** [HeimdallError](../../../framework/core/primitives/errors.py#L31) has `message`, `where`, `hint`; CLI checking prints human text and catches the first relevant error per loaded/planned configuration. It has no stable diagnostic code, document version, structured related locations or text range. Imports already retain a `writers` map; [card Entry](../../../framework/core/tools/cards.py#L28) carries origin/line information, and [App_PythiaCheck](../../../src/App_PythiaCheck.cc#L11) emits rejected card line numbers. These are useful existing seams, not a complete LSP service.

**Closes when:** a validator returns stable codes, severity, URI/range, message, hint, related source locations and checked document version; unsaved buffers and imported files resolve correctly. Until then a CLI task can show output, but a regex cannot reliably manufacture exact Problems locations from every error.

## ED-12 — Run-list JSON needs a scoped contract for a workdir UI

**P2 · confirmed by reading · overlaps I-81, I-75.** [watcher.runs](../../../framework/core/watcher/runs.py#L1) scans registered workdirs as well as the current one. [runs.py:270](../../../framework/core/cli/runs.py#L270) emits `run`, `attempt`, `state`, `at`, optional cause/mark, without the work-root or record URI. A bare A/E/R string is not a safe persistent identity across several workdirs. Existing `show --json` is also not uniformly a passive read: its errand path plans configurations ([show.py:116](../../../framework/core/cli/show.py#L116)).

**Closes when:** two scratch workdirs with the same A/E/R have distinct stable handles, the displayed root matches every action target, and a passive listing cannot invoke planning. Prefer a versioned adapter over scraping console tables or relying on one process-global environment.

## DG — Candidate diagnostic catalogue

**All rows: P3 wanted capabilities; feasibility confirmed at the named code seam, full editor behavior unbuilt.** Each row's check closes the corresponding scope question. Use errors for demonstrated invalidity, warnings for likely mistakes and information for an overridden/unchecked value. Environment absence is not proof that the input file is invalid.

| ID / rule family | Owner to reuse | Check for a future specification |
|---|---|---|
| DG-01 Parse and schema | [config.py](../../../framework/core/errand/config.py), [schema.walk](../../../framework/core/errand/schema.py#L303) | Misspelt/retired key, wrong type, incomplete edit and valid unknown tool options; report local ranges without destroying completion |
| DG-02 Inclusion/imports | [config_imports.py:182](../../../framework/core/errand/config_imports.py#L182) and `:304` | Missing/nested/cyclic imports, `only`, `drop`, presets, variables, cross-assignment rebasing and source precedence; go to the supplying file/key |
| DG-03 Paths and dependencies | [paths.resolve](../../../framework/core/primitives/paths.py#L743), [tools_cards.executable_of](../../../framework/core/tools/tools_cards.py#L159) | Missing card/master/dataset/module/analysis; placeholders and `path:` handled like the runner; no filesystem changes or external command execution for cheap path checks |
| DG-04 Configurations and quantities | [config_chain](../../../framework/core/errand/config_chain.py), [quantities](../../../framework/core/errand/quantities.py), [sweep](../../../framework/core/errand/sweep.py) | Inheritance cycle, missing fixed tag, unused/unconsumed quantity, target mismatch and combinatorial explosion; a budgeted preview rather than materialize every point |
| DG-05 Chain/option coherence | [tools.py](../../../framework/core/tools/tools.py#L425), [quantities](../../../framework/core/errand/quantities.py), [tool folders](../../../framework/core/tools/tools_folders.py) | Undeclared Rivet option; incompatible file/FIFO/group, missing producer/consumer and conflicting output; use resolved local tool metadata, not a separate rule list |
| DG-06 Card semantics | [cards.py](../../../framework/core/tools/cards.py), [tools_check.py](../../../framework/core/tools/tools_check.py), each `tool.toml` | Duplicate commuting setting, legal repeatable particle command, order-sensitive Herwig/Tcl, runner-owned value, winning/overridden source; explicit native check distinguishes syntax acceptance from initialization/physics validity |
| DG-07 Plots/reports/data | [plot_checks](../../../framework/plots/plot_checks.py), [config_check](../../../framework/core/errand/config_check.py), [report_sources](../../../framework/reports/report_sources.py) | Unknown object/map/reference, inconsistent set/figure, report inclusion and label syntax; do not call a full painter on edits |
| DG-08 Workdir/machine compatibility | [work_meta](../../../framework/core/primitives/paths.py#L132), [tool_roots](../../../framework/core/primitives/paths.py#L582), [environment loader](../../../gjallarhorn.sh) | Framework expectation mismatch, wrong root, missing package/data; display exact checked environment and “not checked” when unavailable |
| DG-09 C++ inclusion and Python imports | [rules.mk](../../../framework/make/rules.mk), [env loader](../../../env/heimdall_env.sh) | Clangd resolves Module/Kit/Rivet/ROOT/Pythia headers using real flags; Python uses the selected environment. Compilation and linting remain with existing language services |
| DG-10 Data structure | [hepfiles.py](../../../framework/core/primitives/hepfiles.py) plus native format readers | YODA block/path/column issues and partial records produce bounded diagnostics; large/binary/compressed/FIFO files do not block opening the project |

“Inclusion checking” consequently has three different user meanings: configuration imports, referenced cards/data/modules, and native C++/Python dependencies. All three are in scope; a TOML key validator covers only part of the first.

## Candidate service boundary

A shared domain service or LSP is a proposal: consume in-memory document overlays, retain a lossless TOML syntax tree for ranges, track an import/dependency graph, and expose schema/semantic queries. Reuse runner readers behind an adapter only after separating execution effects. `config.load(text=...)` accepts one edited root text ([config.py:77](../../../framework/core/errand/config.py#L77)); imports still read disk, so it does not solve multi-buffer editing by itself.

Keep the service outside the editor host and isolate state per `(authority, work root, framework revision, stack/tool selection)`. Invalidate cached imports, tool metadata and environment selections explicitly; current Python code has process caches. Publish diagnostics only for the current document version, cancel superseded work, cap scans/point expansion, and label last checked/stale/unavailable states.

LSP is a useful portability boundary, not a guarantee that every client supports every feature. Negotiate completion, hover, definition, references, rename, symbols, folding, semantic tokens, inlay hints, document links, code actions and push/pull diagnostics independently. A whole-workspace rename across cards/imports needs a source-map and preview; raw text replacement is insufficient. The editor-specific routes and limitations are in [VS Code](04_VSCode.md) and [Zed](05_Zed.md).
