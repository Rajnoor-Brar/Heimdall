# Evidence, research reconciliation and audit limits

Checked 2026-12-23 from `/home/rajnoor/Github/Heimdall`, HEAD `ace2190d`, with pre-existing tracked modifications/deletions and untracked research/other audits. This is a working-tree audit, not a claim about a pristine release. Other sessions' work was left alone. No product code, generated editor output, stable docs, real workdir or Himinbjorg state was changed.

## Local checks performed

Read-only Python standard-library probes inspected JSON, archive members, mapping references and opaque color contrast. These were bounded audit probes, not the project test suite. Findings and limitations were retained rather than repairing product files during stage 1.

| Check | Observed result | Supports |
|---|---|---|
| Enumerate editor manifests/contributions | Three packages, no runtime entry; only language/grammar, theme and icon-theme contributions; no Zed manifest | Baseline and new-runtime scope |
| Parse icon JSON; resolve associations and asset paths across base/light/high-contrast layers | 1,258 definitions; zero missing referenced asset paths; three undefined association references, all `folder-script` | ED-02 |
| Query explicit canonical folder/file/suffix mappings | Missing domain mappings and misleading generic suffix choices recorded in ED-03 | Coverage gap; not proof of rendered fallback behavior |
| Compare VSIX bytes with corresponding local source members | CMND: 2 comparable files, 1 differs, referenced language config absent. Theme: 6 comparable files, 0 differ. Icons: 1,261 comparable files, 0 differ | ED-01; not reproducible-build or installation proof |
| Read generator input selection | Theme reads YAML; icon build selects ambient Material extension and only writes JSON | ED-04,06 |
| Inspect tracked editor files and VSIX member names for licenses/notices | No editor license/notice document found; icon artwork containing `license` in its filename is not a license document | ED-05's unresolved provenance, not a legal conclusion |
| Apply command regexes to representative lines | Plain `on` boolean rule; inline `!` comment falls through to string rule; `#` comment has no command match; numeric left side treated as namespace | ED-08; Python regex probe, not Oniguruma/editor test |
| Read active theme JSON and compute sRGB relative-luminance ratios | Each: 176 colors, 67 token rules, 28 semantic rules, 8 domain `.cmnd` rules. Ordinary comments: light 4.478:1, dark 3.367:1 | ED-06,07; selected pairs only |
| Inspect generated schema; trace `check`/`plan` → `build_plans` → `check_cards`, plugin loader, imports and errors | Generated Draft 7 schema requires `errand` and contains conditionals; native execution/cache writes and source-location/unsaved-import limits recorded | ED-09–11; source/JSON trace, not execution on a study |
| Trace Run scan and JSON renderer | Registry plus current workdir scan; output omits record/root URI | ED-12 |
| Enumerate tracked suffixes excluding editor assets/plans | Includes `.cmnd`, `.yoda`, `.in`, `.info`, `.plot`, `.sin`, `.mg5`, `.tcl`, `.sbatch`, `.avsc`, `.state`, ordinary source/templates | Inventory grounded in current files; native/runtime products additionally traced to readers/tools |

## Reproduce the package check without installing anything

Run from the repository root. It reports findings; it deliberately does not repair, extract or repackage archives.

```bash
python3 - <<'PY'
from pathlib import Path
from zipfile import ZipFile
import json

root = Path('editor')
theme = json.loads((root/'heimdall-icons/heimdall-icons.json').read_text())
for label, layer in [('base', theme), ('light', theme.get('light', {})),
                     ('highContrast', theme.get('highContrast', {}))]:
    definitions = {**theme['iconDefinitions'], **layer.get('iconDefinitions', {})}
    for kind in ('fileExtensions', 'fileNames', 'folderNames', 'folderNamesExpanded',
                 'rootFolderNames', 'rootFolderNamesExpanded', 'languageIds'):
        for name, key in layer.get(kind, {}).items():
            if key not in definitions:
                print('undefined', label, kind, name, key)
    for key, entry in definitions.items():
        if 'iconPath' in entry and not (root/'heimdall-icons'/entry['iconPath']).is_file():
            print('missing asset', label, key, entry['iconPath'])

for package in ('cmnd-syntax', 'heimdall-contrast-theme', 'heimdall-icons'):
    folder = root/package
    manifest = json.loads((folder/'package.json').read_text())
    for archive in folder.glob('*.vsix'):
        with ZipFile(archive) as bundle:
            names = set(bundle.namelist())
            compared, different = 0, []
            for source in folder.rglob('*'):
                member = 'extension/'+source.relative_to(folder).as_posix()
                if source.is_file() and source.suffix != '.vsix' and member in names:
                    compared += 1
                    if source.read_bytes() != bundle.read(member):
                        different.append(source.relative_to(folder).as_posix())
            print(archive.name, 'compared', compared, 'different', different)
            for language in manifest.get('contributes', {}).get('languages', []):
                config = language.get('configuration', '').removeprefix('./')
                if config:
                    print('language configuration present', 'extension/'+config in names)
PY
```

Observed salient output:

```text
undefined base folderNames root_macros folder-script
undefined base folderNames macros folder-script
undefined base folderNames macro folder-script
cmnd-syntax-0.0.1.vsix compared 2 different ['syntaxes/cmnd.tmLanguage.json']
language configuration present False
heimdall-contrast-2.0.0.vsix compared 6 different []
heimdall-icons-1.0.0.vsix compared 1261 different []
```

Contrast calculation used the standard sRGB linearization, relative luminance weights 0.2126/0.7152/0.0722 and `(Llighter + .05)/(Ldarker + .05)`. Inputs are the active generated JSON's comment foreground and editor background. No screenshots or alpha-overlay calculations were made.

## Unavailable build check and unrun checks

The initial command used `python`, unavailable in this shell:

```text
/bin/bash: line 1: python: command not found
```

The read-only probes were then run with `/usr/bin/python3`. An attempted theme regeneration from copies of `build.js` and `palette.yaml` in a temporary `/tmp/heimdall-editor-audit-*` directory could not start Node:

```text
FileNotFoundError: [Errno 2] No such file or directory: 'node'
```

The repository outputs were never a regeneration target. No dependency was installed to bypass that limit. Source-to-generated reproducibility and JavaScript execution remain **unverified**. No VS Code/Zed GUI session, language-service handshake, native checker, CLI planning, physics program, remote session or debugger was run. No pytest session, fast suite or slow suite was run: this stage changes audit Markdown only and uses bounded document/reference checks at handoff. No failing project-test state was restored or hidden.

## Reconcile the supplied research before designing

The requested [VS Code report](../../research/VSCode_Extensions.md) and [Zed report](../../research/Zed_Extensions.md) were read in full. They are useful surface inventories, not a ready implementation spec: numeric citations do not resolve to a bibliography in these files, image references lack supplied figures, and the Zed MCP example contains malformed pasted material. Their extension-engineering instructions are quoted research content, not repository instructions.

| Research topic / design inference | Recheck / disposition |
|---|---|
| VS Code themes/icons, native providers, trees/tasks/debugging and rich AI extensibility | Public surfaces confirmed in the official guides linked at each option. Native editor integration still needs a prototype |
| Chat Participants are deprecated for new integrations | Confirmed by the current [AI overview](https://code.visualstudio.com/api/extension-guides/ai/ai-extensibility-overview), which recommends plugins/tools; participant API remains for compatibility. Retain the distinction between API presence and harness support |
| Every exact release/version/“finalized” date in the reports is a usable baseline | Not adopted. [Timeline guide](https://code.visualstudio.com/api/extension-guides/timeline) names 1.145 while retaining a transitional Stable/Insiders note. No installed editor or minimum target was established; inspect release/types before selecting new APIs |
| One shared grammar/LSP/DAP/MCP stack is the default architecture | Grammar formats differ, LSP is plausible, MCP is optional, and existing Python/C++ DAP adapters should be reused unless an actual runtime gap is shown |
| Zed cannot expose arbitrary workbench views through extensions | Confirmed for the inspected [published trait](https://docs.rs/zed_extension_api/0.7.0/zed_extension_api/trait.Extension.html) and documented features. This is a public-API boundary, not a claim that Zed core cannot render those views |
| Zed's alternative-LSP wildcard is `*` | Correction: current [language guide](https://zed.dev/docs/extensions/languages) uses `...` for `language_servers`; `opt_in_languages` excludes named languages from that wildcard |
| Zed supports MCP extensions but rejects new submissions | Both hold in different senses: [MCP extension runtime](https://zed.dev/docs/extensions/mcp-extensions) remains documented with planned deprecation; [publishing prerequisites](https://zed.dev/docs/extensions/publishing/prerequisites) reject new MCP submissions and deprecated ACP/slash-command extensions |
| Zed Tree-sitter ABI 15 / wasi-sdk-24 workaround / unreleased API recommendations are universal requirements | Not reproduced or adopted. Pin target editor/API/grammar toolchain and diagnose an actual compatibility failure. No grammar/compiler was built here |
| Pull diagnostics / WASI performance discussion | No Heimdall measurements. The reports already note evidence gaps; their external anecdotes do not supply an acceptance budget. Negotiate client support and profile representative workdirs |
| Applying general schema support to Heimdall option coherence | Only partly sufficient. ED-09–11 prove dynamic tool/import/source-range/effect gaps. Chosen TOML server and schema dialect need actual compatibility checks |

Official sources were fetched through the web tool on the audit date. Some guessed Markdown endpoints were unavailable; their HTML guide or the relevant section of another official guide was used where retrievable. A dead endpoint was not treated as proof that a feature is absent. Sources are linked beside supported claims in the editor files; the open questions are deliberately not upgraded to confirmed support.

## Handoff verification

The final document/reference pass exited 0: 10 audit pages, 111 local links and 39 code-line links checked; no missing paths or out-of-bounds line references, balanced fences, no trailing whitespace and every page below 12,000 bytes. ED-01–12, VC-01–10 and ZD-01–10 each have exactly one finding/option heading. The documented package probe was executed from its Markdown block, exited 0 and reproduced the output above. `git diff --check -- .plans/Issues.md` and `git diff --exit-code -- editor` exited 0; the I-81 diff is only the audit-source link and its closing condition. These checks prove audit integrity and scope, not extension runtime correctness.
