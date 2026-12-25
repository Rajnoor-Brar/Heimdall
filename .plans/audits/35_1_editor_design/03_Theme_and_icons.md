# Readability and icons

The proposed changes to the named light syntax colours all clear the [design's 4.5:1 threshold](../../design_plans/35_editor/04_Look.md#L37). I would keep the near-black operators. The gap is in the roles the table leaves implicit. These findings overlap [I-81](../../Issues.md#L342).

## T1 · Dark punctuation falls below the target on the current line

**P2 · confirmed by calculation · extends [ED-07](../editor/01_Current_State.md).** I read the two theme files named in the [manifest](../../../editor/heimdall-contrast-theme/package.json) and checked every distinct explicit TextMate foreground against the editor and current-line backgrounds. Five of 15 light and four of 16 dark colours fail at least one pair before changes. The seven explicit replacements all pass. The dark error replacement is unspecified. One more dark foreground needs attention.

| Text role | Existing colour | Lower ratio | Candidate | Lower ratio |
|---|---|---:|---|---:|
| Light comments | `#777777` | 4.04 | `#6F6F6F` | 4.53 |
| Light operators | `#E28512` | 2.49 | `#333333` | 11.39 |
| Light preprocessor | `#D75C1E` | 3.48 | `#B84F1A` | 4.54 |
| Light strings | `#E60026` | 4.31 | `#DE0025` | 4.58 |
| Light types | `#D71868` | 4.48 | `#D51867` | 4.55 |
| Dark comments | `#676E95` | 2.80 | `#8C92B0` | 4.53 |
| Dark documentation tags | `#7070A0` | 2.98 | `#9090B5` | 4.52 |
| Dark invalid text | `#E53935` | 3.28 | `#EC6B68` suggested | 4.54 |
| Dark punctuation | `#888888` | 3.91 | `#939393` suggested | 4.52 |

[Semicolons, commas and colons](../../../editor/heimdall-contrast-theme/themes/heimdall-contrast-dark.json#L614) use `#888888`. On the plain background the ratio is 4.70. The [current line](../../../editor/heimdall-contrast-theme/themes/heimdall-contrast-dark.json#L9) exposes the failure. The [generator](../../../editor/heimdall-contrast-theme/build.js#L474) shares this role with other surfaces. The [invalid colour](../../../editor/heimdall-contrast-theme/build.js#L588) also feeds the [error status background](../../../editor/heimdall-contrast-theme/build.js#L162).

**Recommendation.** Give syntax punctuation and invalid text their own roles. The two suggestions above change lightness while keeping hue and saturation fixed before rounding to whole RGB channels. Retain the invalid underline. Avoid changing a background or a chart as a side effect.

**Closing check.** Resolve every generated text role against both grounds without rounding before the comparison. Applying the proposed substitutions in memory also clears all 11 distinct explicit semantic foregrounds in each theme. Verify the generated result and inspect a comma, an invalid setting and an ordinary string on adjacent lines with and without selection.

## T2 · Text appears on more than two backgrounds

**P2 · confirmed token ratios, rendered effect unverified.** The proposed rule covers two editor grounds. A file name, a line number and a selection each have a different one. Some low-contrast roles are already due for repair. The missing piece is a check against the background each actually uses.

| Pair in the current themes | Light | Dark |
|---|---:|---:|
| Sidebar text on sidebar | 15.96 | 7.98 |
| Ignored file on sidebar | 4.11 | 2.05 |
| Inactive line number on editor | 2.32 | 1.71 |
| Proposed comment on a selected span, modelled | 2.88 | 2.24 |

**Method.** I used the [light](../../../editor/heimdall-contrast-theme/themes/heimdall-contrast-light.json#L5) and [dark](../../../editor/heimdall-contrast-theme/themes/heimdall-contrast-dark.json#L5) JSON. Linearise sRGB channels and weight them by 0.2126, 0.7152 and 0.0722. Divide the lighter luminance plus 0.05 by the darker plus 0.05. For selection only, blend the configured alpha over the editor in sRGB first, rounding to `#AAC6EE` and `#326075`. This assumes unchanged glyph colours. An editor override could change the result.

**Recommendation.** Keep the ordinary sidebar pair. Check file decorations against the sidebar and selected text against the composited background. Try an explicit selected foreground if the host retains syntax colours and loses readability.

**Closing check.** Compare actual selected, focused, inactive and error states in light, dark and high contrast. Include the caret on a comma and an ignored file beside an untracked file. Test focus with the keyboard.

## T3 · A complete asset archive can still have unresolved icons

**P2 · confirmed by archive and JSON inspection · [ED-02 and ED-03](../editor/01_Current_State.md).** All 1,258 icon paths exist locally and in the VSIX. Yet [three aliases](../../../editor/heimdall-icons/build.js#L168) point to the absent definition `folder-script`. The [mapping](../../../editor/heimdall-icons/heimdall-icons.json) has no explicit `records` or `cards` folder entry. `results` has a closed mapping and no explicit expanded one. Actual fallback artwork is unknown.

**Recommendation.** Prioritise recognition of `configs`, `records`, `results` and `cards` at 16 pixels. Keep a folder's identifying mark when it opens. Use the planned corner mark for compressed histograms only if it survives at that size.

**Closing check.** Resolve each name through its definition to its packaged asset. Then compare open and closed folders and the three YODA suffixes in each editor. Include a monochrome inspection to catch distinctions lost without hue.
