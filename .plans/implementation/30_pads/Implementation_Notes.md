# Implementation Notes

Each decision made off the plan: its date, step, why and where.

## 2026-12-02 · P5d.1 · pads in the mpl backend, every pad linear
`ratio.scale = "log"` stays the ratio pad's alone: a pad of `[[plot.pads]]` is always drawn linear. A difference or a pull has no log form, and a log ratio pad among linear pads would read as one scale. The ratio pad of `ratio.show` keeps its path unchanged, so a page without pads draws byte for byte as before. Where: `backend._pad`.

## 2026-12-02 · P5d.1 · default windows
A ratio pad's window is the ratio pad's own rule (`ratio.window`, `ratio.range` and `ratio.limits`). A difference's is symmetric about 0 around its curves and the reference's errors (±1 where all are 0). A pull's is symmetric and at least ±3 (`PULL_LEAST`): the usual 3 σ. Where: `backend._pad_window`, `engine/ratio.symmetric_window`.

## 2026-12-02 · P5d.1 · pads replace ratio.show's pad
With pads, `ratio.show` draws no ratio pad of its own. The plan says the old `ratio = true` is one ratio pad against the page's reference, so a page that wants both lists that pad. Without pads, `ratio.show` stays as it was.

## 2026-12-02 · P5d.1 · fill_between and drop
`fill_between` shades the main frame alone on a page with pads, and `axes.edge_labels = "drop"`'s cut of the joint applies to the ratio pad alone. Both can follow if asked; neither is in the plan's acceptance.

## 2026-12-02 · P5d.1 · a figure's own list, not a set's
`[plot.pads]` is a page key: [plot] and a figure set it, and a figure's list replaces [plot]'s. The schema marks it `type = "list"`, `items = "table"`; `plot_checks.check_pads` checks each entry's keys and values.

## 2026-12-02 · P5d.2 · overflow marks against the frame above
`_overflow_marks` takes `over`, the frame above a pad, so a mark past a pad's top sits within half the gap, as the marks under the main frame do with the ratio pad. Only a pad with its own `range` is marked: a window found from the values holds them all.
