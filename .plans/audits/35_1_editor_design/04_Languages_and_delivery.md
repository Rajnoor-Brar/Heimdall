# Languages and delivery

Keep the first Zed scope small. The two highest-value checks for it are whether an error takes the user to the right line and whether a customised task survives setup. These findings overlap [I-81](../../Issues.md#L342).

## L1 · A card line can match contradictory rules

**P2 · confirmed by reading and in-memory probes.** [The grammar table](../../design_plans/35_editor/04_Look.md#L9) classifies punctuation-led lines as comments and block markers as invalid. [The severity table](../../design_plans/35_editor/01_Service.md#L74) lists only warnings and information for cards, while [the card section](../../design_plans/35_editor/01_Service.md#L109) also requires errors. [The parser](../../../framework/core/tools/cards.py#L153) checks refusals before dropping comments. [Merging](../../../framework/core/tools/cards.py#L281) handles repeatable commands before looking for duplicates.

**Evidence.** I called `cards.parse` then `cards.merge` in memory with [Pythia's rules](../../../framework/standard/tools/pythia/tool.toml#L10). All five fixture cards parsed and merged individually, yielding 42, 23, 23, 6 and 3 entries for `decay`, `ep`, `ep_validation`, `shower_lhe` and `qcd_pp`. These probes did not run Pythia.

| Input | Runner result | Recommended editor feedback inside a work dir |
|---|---|---|
| `/*` or `*/` | Refused on line 1 | Invalid marker and error |
| `! /*` or `! Beams:eA = 5` | Zero entries | Comment or disabled setting |
| `Beams:eA = 4 ! inline` | One entry with value `4` | Number followed by a comment |
| Two `23:onIfMatch` lines | Both kept | Particle commands, no duplicate error |
| Two `Beams:eA` lines | Refused with both locations | Mark the second and link the first |
| `include = local.cmnd` | Refused on line 1 | Error with the runner's hint |

**Closing check.** Add these examples to the proposed corpus. Confirm both scopes and diagnostic locations. Include a correction in the same buffer. A catalogue warning should remain distinguishable from a runner refusal.

## L2 · The package used for a comparison matters

**P2 · confirmed by archive inspection · [ED-01](../editor/01_Current_State.md).** I compared the three checked-in VSIX files with their local sources by reading ZIP members. The themes and icon mapping match byte for byte. The [CMND manifest](../../../editor/cmnd-syntax/package.json#L17) names a missing `extension/language-configuration.json` in the archive. The packaged grammar differs from [the local grammar](../../../editor/cmnd-syntax/syntaxes/cmnd.tmLanguage.json). A screenshot labelled only with the version could represent either grammar.

**Recommendation.** Record the exact package and grammar used for each capture. Verify the packed contribution paths before comparing colours. Preserve a baseline of today's appearance separately from a capture using the new grammar.

**Closing check.** In a clean extension host, toggle a comment, inspect scopes for disabled commands and trailing comments, and verify that every contribution matches the build input.

## L3 · Standalone YODA navigation needs an owner

**P2 · plausible delivery gap.** [The look](../../design_plans/35_editor/04_Look.md#L25) promises an outline by object path. [The viability decision](../../design_plans/35_editor/06_Viability.md#L12) includes standalone YODA. [Activation](../../design_plans/35_editor/02_VSCode.md#L16) names only cards and work dirs, and [the service](../../design_plans/35_editor/01_Service.md#L35) serves only cards outside a work dir. The design assigns the grammar but leaves the standalone outline unassigned.

**Recommendation.** Put path navigation with the language package if it can work independently. Keep opening a data file independent of machine binding. If the outline requires the companion, state that dependency explicitly.

**Closing check.** Open [the 12-block fixture](../../../tests/fixtures/work/datasets/jets_data.yoda) alone, without a work dir. Verify folding, all 12 outline entries and navigation to the correct block. Repeat without the companion. Check the documented package boundary and that no analysis or checker starts.

## L4 · Task ownership and phase order need reconciling

**P2 · confirmed by reading.** [Phase F](../../design_plans/35_editor/03_Zed.md#L11) promises a task file created once and clickable diagnostics. [Setup](../../../framework/core/offices/setup.py#L209) skips existing files, but [refresh](../../../framework/core/offices/setup.py#L416) includes changed template files for replacement after approval. The [template](../../../framework/standard/templates/work/.vscode/) currently contains only settings. Adding the tasks there without an exclusion would put user edits at risk.

[The phase order](../../design_plans/35_editor/05_Phases.md#L3) also says E and F may come first. E requires the packer assigned to C. F names the binding and location format assigned to A. Today [check](../../../framework/core/cli/check.py#L51) prints [the error's multi-line rendering](../../../framework/core/primitives/errors.py#L33). The local Zed snap manifest reports 1.33.0. Task import and link navigation remain untried.

**Recommendation.** Keep task creation outside wholesale refresh. Allow early palette and icon exploration. For acceptance, make the packer and the CLI location format explicit prerequisites or separate those checks from the early visual work.

**Closing check.** Start with an existing custom task, repeat setup and refresh on scratch, and compare its bytes. Verify a fresh fixture receives both tasks once. Open a deliberately broken import through the terminal in each editor and land on the offending line. Confirm the chosen phase order supplies every prerequisite.
