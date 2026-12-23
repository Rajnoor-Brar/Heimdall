# What `editor/` provides today

Stage 1 findings, checked 2026-12-23. All overlap I-81. P1 means an integration could unexpectedly execute or change study state; P2 impairs ordinary use or reliable distribution; P3 is polish or an optional capability. “Confirmed” specifies reading or a local probe; it does not mean tested in an editor.

## Baseline

| Package | Confirmed contribution | Boundary |
|---|---|---|
| `cmnd-syntax` 0.0.1 | `.cmnd` language, language configuration, TextMate grammar | No completion, hover, diagnostics or parser service |
| `heimdall-contrast` 2.0.0 | Light and dark color themes | Styles existing tokens; supplies no language intelligence |
| `heimdall-icons` 1.0.0 | File icon theme, Material-derived base and HEP overrides | Static name/type associations; no state awareness |

The three [manifests](../../../editor/) have no `main` or `browser` entry. There is no `extension.toml` under `editor/`. No runtime commands, tasks, debug integration, watchers or AI tools are implemented there. This is a useful declarative foundation; the requested workdir assistance would be new functionality.

## ED-01 — The `.cmnd` VSIX is stale and incomplete

**P2 · confirmed by archive inspection.** [package.json](../../../editor/cmnd-syntax/package.json) references `language-configuration.json`, but `cmnd-syntax-0.0.1.vsix` contains only its manifest and grammar as extension files. Its grammar also differs from the checked-out grammar: the archive lacks the newer boolean/numeric and disabled-command rules. Installing this archive cannot deliver the full source package.

**Closes when:** package without publishing; compare every contributed file against the archive, assert the configuration is present, and verify comment toggling and token scopes in an Extension Development Host. Merely keeping the same version string proves nothing.

## ED-02 — Three icon mappings reference no definition

**P2 · confirmed by JSON reference check.** `folderNames` maps `root_macros`, `macros` and `macro` to absent `folder-script`. All 1,258 defined icon paths exist, so missing assets and missing definitions are different findings. The source is [build.js:168](../../../editor/heimdall-icons/build.js#L168); changing generated JSON alone would lose the fix.

**Closes when:** every association resolves against base plus light/high-contrast definitions after regeneration, and all referenced assets exist in the VSIX.

## ED-03 — Domain coverage is uneven

**P2 · confirmed coverage gap, not a claim that generic icons are broken.** The generated theme has no explicit folder mappings for `records`, `sites`, `build-images`, `forge`, `runs` or `inbox`; no exact-name mappings for `heimdall.toml`, `machine.toml`, `tool.toml`, `datasets.toml`, `provenance.json`, `identity.json` or `.complete`. It emphasizes older singular subsystem names (`record`, `paint`, `monitor`, `probe`) over today's workdir names. `.in` currently maps to `deepsource`, `.dat` to `hex`, and `.plot`, `.info`, `.sin`, `.mg5`, `.sif` and `.avsc` have no explicit suffix mapping.

**Closes when:** the [domain inventory](02_Domain_Inventory.md) has a declared mapping or deliberate fallback per family, verified for collapsed/open folders, compound suffixes and exact names in both editors. Icon support must not be mistaken for language support.

## ED-04 — The icon generator depends on an ambient editor installation

**P2 · confirmed by reading.** [build.js:15](../../../editor/heimdall-icons/build.js#L15) selects the lexically last `pkief.material-icon-theme-*` directory in `~/.vscode/extensions`. No upstream version, source digest or lockfile is recorded beside it. The script merges definitions but does not copy the corresponding base SVG assets. Updating the installed upstream extension can therefore change the output or introduce references absent from the committed asset directory. Clean-machine rebuilding is unproven.

**Closes when:** a pinned, attributed input and explicit asset-copy/generation process reproduce the manifest and all assets in an isolated build without depending on an installed VS Code extension.

## ED-05 — Asset redistribution rights are unresolved

**P2 · plausible release blocker; no legal verdict.** I-81 already calls out Vecteezy licensing. [icon-bank](../../../editor/icon-bank/) includes Vecteezy, SVGRepo and upstream project branding; the package declares MIT, but the inspected editor files contain no attribution inventory or license document establishing rights for each source. A filename containing `license` is itself an icon, not a notice. The icon VSIX has those icon files but no license/notice document.

**Closes when:** identify which assets ship versus remain reference material, record provenance and applicable license/attribution obligations, replace unresolved assets, and inspect both archives. Do this before any public distribution. Original minimal HEP glyphs are an option, not an approved art direction.

## ED-06 — Theme metadata contradicts its source

**P3 · confirmed by reading.** The [manifest description](../../../editor/heimdall-contrast-theme/package.json) says `palette.toml`; [build.js:631](../../../editor/heimdall-contrast-theme/build.js#L631) reads `palette.yaml`. The two active generated themes each have 176 workbench colors, 67 TextMate rules and 28 semantic rules, including eight `.cmnd` scope rules. There is no ROOT- or YODA-specific rule. `themes/heimdall-contrast.json` is not referenced by the manifest or current generator.

**Closes when:** metadata names the actual source, active outputs reproduce from that source, and the unreferenced legacy file is deliberately retained or removed. No palette values were changed in this audit.

## ED-07 — “High contrast” lacks a measured acceptance target

**P2 · confirmed calculation, limited to selected opaque text/background pairs.** Ordinary comments are `#777777` on white: **4.478:1**. Dark comments are `#676E95` on `#1E1E1E`: **3.367:1**. Both miss a proposed 4.5:1 normal-text floor. This does not establish whole-theme accessibility, and a named light/dark theme is not an explicit VS Code high-contrast variant. The normal-text floor comes from [WCAG contrast guidance](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html).

**Closes when:** agree contrast targets; measure syntax, diagnostics, selections, inactive text and ANSI foregrounds against their actual backgrounds, including alpha compositing; inspect focus, color-vision distinctions and user high-contrast settings. Long scientific cards need readable comments too.

## ED-08 — The card grammar and the runner recognize different text

**P2 · confirmed by regex inspection/probes, not by a TextMate runtime.** [The grammar](../../../editor/cmnd-syntax/syntaxes/cmnd.tmLanguage.json) recognizes `!` comments and alphanumeric `Namespace:Setting` assignments. `HardQCD:all = on` matches its boolean rule, but adding ` ! enabled` makes the whole value use the string fallback. A `#` comment has no comment rule. Numeric left sides receive namespace styling rather than a particle role.

[Pythia's tool metadata](../../../framework/standard/tools/pythia/tool.toml#L10) and [App_PythiaCheck.cc:32](../../../src/App_PythiaCheck.cc#L32) treat non-alphanumeric-leading lines as comments; the runner also strips trailing `!` comments. The grammar has no C++ string injection, snippets, settings catalogue or semantic knowledge. An underscore-containing name fails its command regex; whether a particular such name is accepted by an installed Pythia must be checked separately.

**Closes when:** corpus tests cover comments, trailing comments, particle commands, lists, booleans and numeric forms against the actual card reader, then inspect scopes under Heimdall and another theme. Distinguish generic particle IDs from settings whose integer values happen to be PDG codes. Broader [language options](04_VSCode.md) remain proposals.

## What was not proven

Archive/source comparisons passed for the six comparable theme files and 1,261 comparable icon files; this is not an install or rendering test. Theme regeneration was blocked by unavailable `node`. No package was installed, built, published or modified. See the exact [evidence and limits](07_Evidence.md).
