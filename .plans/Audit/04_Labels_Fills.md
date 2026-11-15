# 04 · Label placement and filled curves

Source: `Prompt.md` items 4 and 9 (item 9 repeats item 4's second bullet and adds two fill kinds; both are here). Stage 1, expanded for a design plan. No code changed.
Read: `plots-style`, `settings-style`, `settings-plot`, `plots-curves`, `plots-sets`, `plot-backends`, `plot-stage`. Code checked where cited: `src/Apps/Paint/Draw.hh`, `Page.hh`, `framework/plot/mpl/backend.py`.

Rebuilding Paint is plot-only and safe (invariants): no point reruns.

---

## 4a · Title and label slots

**Asked.** Slots Top-Left, Top-Center, Top-Right, Right-Up, Right-Middle, Right-Bottom. Text in a Right slot is turned 90° and reads top to bottom. Bottom and Left stay the axis labels'. The slots are in the plot TOML, for every backend.

**Holds today.** Three of the six exist, under other names:

| Slot | Today's key | Size key | Drawn by |
|---|---|---|---|
| Top-Left | `title_left` | `text.corner` | Paint (`Draw.hh:702`), mpl (`backend.py:588`) |
| Top-Center | `title` | `text.page_title` | both |
| Top-Right | `title_right` | `text.corner` | both |
| Right-Up, -Middle, -Bottom | none | none | none |

Each is a page key: `[plot]` sets it, a set and a figure override it, and a text may cite the points (`{cell}`, `{q:<quantity>}`). Paint grows the top margin when a title is set (`Draw.hh:566-570`).

**Found.**
1. *The right edge is already used twice.* A legend at `out-right` takes a column beside the frame (`Draw.hh:587-589`), and a heat map's scale is on the right. A Right slot with either needs a rule: the slot outside the legend, and refused on a heat map. Decision in assumptions; cheap to change.
2. *The right margin must grow,* as the top does, or the text is cut. `page.margins.right` is 0.032 of the page.
3. *With a ratio pad, what is "Bottom"?* The bottom of the main frame, or of the ratio's. Decision Q4.2.
4. *Two names for one slot.* Adding `top_left` beside `title_left` gives one fact two keys. The repo's way is one name, the old refused with the new, and `migrate`. Decision Q4.1.
5. *mpl alone refuses most style keys* (`plot-backends`). A new size key for the side slots must be added to what mpl honours (`mpl/backend.toml`), or an mpl-only config that sets it is refused.
6. A sheet takes no page keys, so it gets no slots. A `metric` figure and a heat map take page keys from their own figure alone.

**Proposed.**
```toml
[plot.titles]                 # every page; a set's and a figure's override, key by key
top_left     = "{cell}"
top_center   = "Photoproduction of jets"
top_right    = "$\sqrt{s}$ = 318 GeV"
right_up     = "Heimdall"
right_middle = ""
right_bottom = "{q:pdf}"

[plot.style.text]
side = 9.0                   # points: the three right slots (new; corner and page_title as today)
```
- Right slots: turned 270°, so the text runs downward; anchored at the top, the middle and the bottom of the frame's right edge; outside the tick labels of a right axis, and outside a legend placed `out-right`.
- The page document gains the six keys. Paint draws them (`TLatex` with a text angle). mpl draws them (`rotation = 270`), growing the page as it does for an outside legend.

**Done when.** A page with all six set shows each where named, in root and in mpl; the right three read top to bottom; no text is cut at the page's edge; a page that sets none is byte for byte what it was.

---

## 4b · Shaded and filled curves

**Asked (items 4 and 9).** Fill to zero; fill to the axis; fill between two curves; an error band from the bin uncertainty; alpha and colour configurable; every backend.

**Holds today.** Three things already shade:

| What | Key | Alpha in Paint | Alpha in mpl |
|---|---|---|---|
| A curve's own errors as a band | style `curves.errors = "band"` | 0.25, fixed (`Draw.hh:295`) | by mkhtml's `ErrorBand`, 0.2 fixed (`backend.py:494`) |
| An envelope over a curve axis | `[plot] band = ["scale"]` | 0.3, fixed (`Draw.hh:278`) | 0.2 |
| A merged curve's members | a set's `merge = { band = "minmax" \| "std" }` | 0.3 | 0.2 |

So the error band asked for exists, and nothing fills to zero, to the axis or between two named curves.

**Found.**
1. **The backends already disagree.** One band is drawn at 0.25 or 0.3 by Paint and 0.2 by mpl, and none can be set. Confirmed by reading. "Every backend draws the same page" does not hold for shading. A configurable alpha fixes it as a side effect, with one default for both.
2. *`curves.errors = "band"` is refused by mpl alone,* as every style key outside its short list is. "All backends, including mpl" means adding the new keys to that list.
3. *"Zero" and "axis" differ.* Zero is the line y = 0, which can be inside the frame. The axis is the frame's bottom. On a log axis zero is not on the page: proposed, `"zero"` on a log axis is refused at plan time, naming `"axis"`.
4. *Between two curves* needs two curves named, so it cannot be a curve's own look. It is a page's directive, with filters, as `reference` names a curve. The two must share a binning: refused naming the first edge that differs, as a merge does.
5. *EPS has no transparency.* `formats` may hold `eps`. An alpha below 1 there draws opaque or not at all. Plausible, not checked: to probe, and say in the key's note.
6. *Statistics.* A fill is drawn only. No number changes, and no row is added.
7. *The ratio pad.* An envelope is drawn there too (`Draw.hh:669`). A fill between two curves should be; a fill to zero or to the axis should not (it would fill the pad).
8. I-97 (weight variations as a band) is a fifth shading to come. The alpha and colour keys should be the ones it uses.

**Proposed.**
```toml
[plot.style.curves]                     # every curve of these pages
errors     = "band"                     # as today: bars | band | none
fill       = "none"                     # none | zero | axis          (new)
fill_alpha = 0.25                       # every fill and band, both backends (new)

[plot.looks.pdf]                        # one value's, everywhere (a curve's look gains three keys)
NNPDF23lo = { colour = "#0067A5", fill = "zero", fill_alpha = 0.15, fill_colour = "#99c2e0" }

[plot.sets.scales]                      # or a figure: between two curves of the page
fill_between = [
  { from = { scale = "up" }, to = { scale = "down" }, colour = "#888888", alpha = 0.2, label = "scale" },
]
```
- A fill's colour is its curve's unless `fill_colour` says. Fills are drawn first, lines over them, in curve order.
- A voided bin leaves a gap.
- The legend shows a filled box for a `fill_between` with a `label`, and the curve's line over a box for a filled curve.
- The same three keys are accepted wherever a look is: a quantity point's `style`, `[plot.looks]`, a set's curves filter.

**Done when.** One page each of: fill to zero, fill to axis, between two curves, error band, with a set alpha and colour, drawn by root and by mpl, and the two agree on what is shaded. A page that sets none is byte for byte what it was (mpl's 104 PNGs are the check that exists).

---

## Decisions for the gate

| Id | Question | Recommended (yes accepts it) |
|---|---|---|
| Q4.1 | The six slots are one table, `[plot.titles]`; `title`, `title_left` and `title_right` are refused with the new key, and `migrate` rewrites them? | Yes. The other way: keep the three old keys and add only `right_up`, `right_middle`, `right_bottom` beside them |
| Q4.2 | With a ratio pad, the right slots run along the main frame only? | Yes |
| Q4.3 | The error band stays `curves.errors = "band"`, with no second key for it? | Yes |
| Q4.4 | One alpha default for every band and fill in both backends, 0.25? | Yes; it changes mpl's existing bands from 0.2, and Paint's envelopes from 0.3 |
| Q4.5 | `fill = "zero"` on a log axis is refused, not turned into `"axis"`? | Yes |

**Answered (2026-11-13).** **Q4.1.** The table is `[plot.titles]`. The developer offered `plot.labels` or `plot.titles`; `labels` is a figure's key already (an overlay's and a compare figure's legend labels), and a figure takes every page key, so the two would meet at `[plot.figures.<f>]`. The slots vary per set and per figure, as any page key: `[plot.sets.<s>.titles]`, `[plot.figures.<f>.titles]`, key by key over `[plot.titles]`. `title`, `title_left` and `title_right` are refused naming `titles.top_center`, `top_left`, `top_right`, and `heimdall migrate` rewrites configs. An older Run's plot document still reads, mapped on read (as V282 did for `[score]`).

**Q4.2: changed.** The three right slots run along the main frame, and there is a fourth, `right_ratio`, beside the ratio pad (turned the same way, centred on the pad's height; unused on a page with no ratio pad). Seven slots in all.

**Q4.3.** The error band stays `curves.errors = "band"`, and is apart from the fill: a curve may have both, the band drawn over the fill. Both take transparency, each with its own key, so one shows through the other: `curves.band_alpha` (every band: errors, an envelope, a merge's) and `curves.fill_alpha`. This replaces the single `fill_alpha` proposed above.

**Q4.4, Q4.5: as recommended.** Both alphas default to 0.25 in both backends, in a commit of its own since existing pages change. `fill = "zero"` on a log axis is refused, naming `"axis"`.

**Assumptions.** A right slot with an `out-right` legend sits outside it. A right slot on a heat map is refused. Fills to zero or the axis are not drawn in the ratio pad. No fill changes a statistic.

**Order.** 4a and 4b are independent, and each is one Paint change with its mpl twin. Q4.4 changes existing pages, so it is its own commit. Overlaps: I-97, I-47 (Paint's line widths), I-48.
