# 07 · Title slots and filled curves

Stage 2, design plan. Source: audit [04](../../Audit/04_Labels_Fills.md) and [09](../../Audit/09_Filled_Curves.md), answered 2026-11-13 (Q4.1–Q4.5). **Approval:** given 2026-11-14, with the implementation rounds' gate ([index](../../implementation/00_Index.md)).

Specs: [Functional](Functional.md) · [Design](Design.md) · [Implementation](Implementation.md).

Rebuilding Paint is plot-only and safe (invariants): no point reruns.

## Vetting

| Part | Useful | What the user meets | Cost | Verdict |
|---|---|---|---|---|
| 4b fill to zero, to the axis | high: a distribution read as an area | `fill = "zero"` on a look | S–M: Paint and mpl each draw a filled step, and the legend shows a box | build |
| 4b `fill_between` two curves | high: a scale or PDF envelope from two named curves | a page directive with two filters | M: two curves found per page, binning checked, drawn in the ratio pad too | build, after the fill |
| 4b alphas, one default in both backends | medium, and it **fixes a disagreement**: one band is 0.25 or 0.3 in Paint (`Draw.hh:278, 295`) and 0.2 in mpl (`mpl/backend.py:494, 524`) | existing pages change shade once | XS, but every page with a band changes | build, in a commit of its own |
| 4a seven title slots | medium | `[plot.titles]` with seven keys | M: Paint, mpl, schema, `migrate`, the old keys mapped on read | build as decided |

**Costs that stay, said plainly:**
- **4a's migration touches nearly every config.** `title` is the most common page key. After this, it is refused in a config, and `heimdall migrate` rewrites it to `titles.top_center`. A key the user types often gets longer. The developer chose this over keeping `title` beside the new slots (Q4.1). Older plot documents still draw, mapped on read.
- **"title" names two things already.** `[configuration.title]` (`run.toml:287`) is a configuration's own title, which reports show. `[plot.title]` (`run.toml:984`) is the page's. The migration rewrites only the page keys (`[plot]`, `[plot.sets.*]`, `[plot.figures.*]`), never a configuration's `title`. A test holds this.
- **Q4.4's default changes pages that already exist:** mpl's bands go from 0.2 to 0.25, and Paint's envelopes and merge bands from 0.3 to 0.25. mpl's 104 reference PNGs change. It is said in the commit, and nothing else changes in that commit.

## Decisions taken

| Id | Decision |
|---|---|
| Q4.1 | **`[plot.titles]`,** overridable by a set's and a figure's `titles`, key by key. **`title`, `title_left` and `title_right` are refused** in a config, naming the new key; `heimdall migrate` rewrites them; an older plot document is mapped on read |
| Q4.2 | **Three right slots along the main frame, and a fourth, `right_ratio`, beside the ratio pad.** Seven slots in all |
| Q4.3 | **The error band stays `curves.errors = "band"`**, apart from the fill. A curve may have both; each has its own alpha: `curves.band_alpha` and `curves.fill_alpha` |
| Q4.4 | **Both alphas default to 0.25 in both backends,** in a commit of its own |
| Q4.5 | **`fill = "zero"` on a log axis is refused,** naming `"axis"` |

## Decision log (this plan)

| Decision | Chosen | Why |
|---|---|---|
| The slots' stacking at the top | as Paint does today: the corner line (`top_left`, `top_right`) on the frame's edge, `top_center` above it (`Draw.hh:566-570, 699-705`) | no page that uses only today's keys changes |
| A right slot with an `out-right` legend | the slot outside the legend | the audit's assumption; it keeps the legend beside its curves |
| A right slot on a heat map | refused | its colour scale is on the right |
| A fill in the ratio pad | `fill_between` yes; `fill = "zero"` and `"axis"` no | a fill to zero would fill the pad |
| `fill_between`'s two curves on different binnings | refused at plan time, naming the first edge that differs | as a merge refuses |
| The size of the side slots | `text.side`, a new style key, 9 pt by default; honoured by mpl (added to `mpl/backend.toml`) | mpl refuses style keys it does not know |
| EPS with an alpha below 1 | a note in the key's doc, after a probe in the round | EPS has no transparency; what ROOT does is to be seen |
| Order | alphas (one commit) → fills → `fill_between` → slots | the alpha commit isolates the one change of existing pages |

## Not yet specified

- P1: what ROOT writes for an alpha below 1 in EPS (opaque, or nothing). A probe answers it in the step; the result becomes the key's note.

## Always / Never

- **Always:** a page that sets none of the new keys is byte for byte what it was (after the alpha commit); root and mpl agree on what is shaded; a fill changes no statistic.
- **Never:** a change of a configuration's own `title`; a new identity part.

## Phases

| Phase | Holds | Verified when | Blocked by | Size |
|---|---|---|---|---|
| P1 | `band_alpha`, `fill_alpha` at 0.25 in both backends | mpl's reference PNGs regenerated and the change said; Paint's band alpha read from the style | none | S |
| P2 | `fill = "zero" \| "axis"`, `fill_colour`, on looks and the style | one page of each in root and mpl, agreeing | P1 | M |
| P3 | `fill_between` | a page with a scale envelope from two named curves, in root and mpl, and in the ratio pad | P2 | M |
| P4 | `[plot.titles]`, seven slots; `migrate`; the old keys mapped on read | a page with all seven set shows each, in root and mpl; none is cut | none | M |

## Progress

| Phase | Status |
|---|---|
| P1–P4 | not started |
