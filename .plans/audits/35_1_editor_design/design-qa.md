# Design 35 · Visual QA

final result: blocked

## Findings

A like-for-like visual comparison requires two missing artifacts. The [sidebar sketch](../../design_plans/35_editor/02_VSCode.md#L21) and [appearance specification](../../design_plans/35_editor/04_Look.md) describe intent. Neither gives a rendered reference. The [plan status](../../design_plans/35_editor/00_Plan.md#L3) says the companion has yet to be built.

I checked the plan folder, the editor audit, saved Product Design context, the editor scratch folder and the checkout. The three [current packages](../../../editor/) contribute syntax, colours and icons. Their manifests have no companion entry point. I found no corresponding VS Code sidebar, `framework/core/editor/` service or Zed package to capture.

| Evidence | Status |
|---|---|
| Source visual path and pixels | Unavailable |
| Implementation screenshot path and pixels | Unavailable |
| Window, sidebar width, CSS size, scale factor and density normalisation | Unmeasured |
| Matching state and full-view comparison | No capture pair |
| Focused regions | Pending. The gutter, tree labels, status item and 16-pixel icons need close inspection. |
| Iteration history | No comparison, visual fix or recapture performed |

The [source findings](00_Index.md) stand separately. A priority there describes a risk in the proposal or a measured property of an existing package. No visual mismatch has been graded.

## Required comparisons

| Surface | What remains to be checked |
|---|---|
| Typography | Compare family, fallback, weight, size, line height, spacing, antialiasing and truncation in the tree, editor and status item. |
| Spacing and layout | Compare indentation, row heights, alignment and space for the state when actions appear. Check a narrow tree and increased zoom. |
| Colours | [Token measurements](03_Theme_and_icons.md) are available. Verify rendered contrast, selection, focus, diagnostic marks and high contrast. |
| Assets | Verify actual file and folder drawings, visual weight, sharpness, light and dark variants and the compressed-file mark at native size. |
| Copy | Compare command names, progress, error locations, recovery text, pending edits and the accessible name of each action. |

## Suggested capture sequence

Every step below awaits a runnable extension. Use only a scratch fixture. The [fixture errand](../../../tests/fixtures/work/configs/Demo/jets.toml#L19) has 13 configurations. Its four PDF choices and four energies give the 16 combinations in the sidebar sketch. Counts were checked against the fixture TOML and [the sweep logic](../../../framework/core/errand/sweep.py#L91).

1. **Open the fixture.** Capture the trusted sidebar with `Demo/jets` expanded and `energy_pdf` selected. Repeat with keyboard focus, hover and a narrow sidebar.
2. **Correct a mistake.** Capture a typo, incomplete TOML and the repaired version. Include the diagnostic, status item and a related import.
3. **Send a command.** Edit only a dependent file. Capture the unsaved-input choice and the proposed terminal line. Stop before launching a Run.
4. **Follow progress.** Use synthetic records for queued, submitted, live, failure and retry. Capture the hidden-tree status item and the failure notice beside its log target.
5. **Compare the look.** Match today's and proposed themes on the same card, TOML, YODA outline and folder tree. Repeat in light and dark. Check the VS Code high-contrast fallback separately.
6. **Check Zed.** Capture the same file set, task picker and navigation to a diagnostic. Its scope excludes the VS Code sidebar.

## Open question

What should serve as the visual reference for the new sidebar? I recommend a developer-approved view of step 1. For the theme change, keep today's matching capture as the baseline and record which differences are intentional.

## Comparison checklist

- Record the editor and extension versions, font settings, theme, zoom, viewport, sidebar width, image dimensions and density for each pair.
- Compare both captures together at equal scale, then compare matching crops where labels and marks are small. Record findings, fixes and a new pair for any revision.
- Test keyboard navigation, focus retention, spoken labels, terminal effects and Remote-SSH separately. Screenshots cannot establish these behaviours.

## Follow-up polish

Defer polish judgements until the first comparison. In particular, inspect long names with actions visible before changing the spacing.
