# 03 · Sets and paging

Source: `Prompt.md` item 3. Stage 1, expanded for a design plan. No code changed.
Read: `plots-sets`, `plots`, `plots-figures`, `plots-curves`, `settings-plot`, `plot-stage`, `decisions-plots`. No code read beyond what those name: `sweep.py` (sets), `plotdoc.py` (the document's writer).

---

## 3a · One set, pages along part of a quantity

**Asked.** Today one set per beam energy. Wanted: one set where some axes are held (`pdf = "MSHT20lo_as130"`), one axis makes the pages (`beam1` = 18, 10, 9, 5 → `b1_18`, `b1_09`, …; also by `beam2` → `b2_130`, …), and the rest are the curves. The explicit form keeps working.

**Holds today.** A set's `pages` filter makes a cell per combination of its quantities' values; `curves` chooses the curves; a quantity the set names in neither, with several values, pages too; a quantity has one role in a set.

**The real obstacle.** `beam1` is not a quantity. The quantity is `energies`, whose tags are `"18x275"`, `"18x130"`. The wanted pages group a quantity's values by a part of them. Nothing in a set can say that today, which is why the file repeats a set per energy. So the design is about **an axis derived from a quantity**, not about a shorter spelling.

**Also missing, smaller:**
- *A filter that holds without paging.* `pages = { pdf = "X" }` today names the cell `X`. Holding `pdf` should neither page nor rename.
- *Pages along two axes in one set* ("also by beam2"). `curves` may be a list (a union); `pages` may not.

**Options.**

**A · Derived axes, declared once in `[plot.axes]`** (recommended)
```toml
[plot.axes.beam1]
from  = "energies"
match = '^(\d+)x'            # the part of the tag that is this axis's value
tag   = "b1_{:02d}"          # 18 → b1_18, 9 → b1_09
label = "$E_e$ = {} GeV"

[plot.axes.beam2]
from  = "energies"
match = 'x(\d+)$'
tag   = "b2_{}"

[plot.sets.by_beam]
where = { pdf = "MSHT20lo_as130" }           # held: no page, no name
pages = [{ beam1 = "all" }, { beam2 = "all" }]   # a list: the union of cells
# curves left out: every point of the cell, so the other beam
```
- A derived axis is used wherever a quantity is: `pages`, `curves`, `where`, `look`, `reference`, across sets.
- It is under `[plot]`, so it is in no identity by construction, and `--style-sync` carries it.
- It is evaluated from the members' tags when drawing, so `[members]` in a plot document does not change.
- A tag the pattern does not match is refused at plan time, naming it.
- Cost: a new concept, in the schema, the document and `--plan`'s listing. It is the only option that makes "by beam2" one more line.

**B · Named cells in a `pages` list**
```toml
[plot.sets.by_beam]
where = { pdf = "MSHT20lo_as130" }
pages = [
  { name = "b1_18", energies = "18x*" },
  { name = "b1_10", energies = "10x*" },
  { name = "b1_09", energies = "9x*"  },
  { name = "b1_05", energies = "5x*"  },
]
```
- No new concept: a `name` makes an entry one cell holding every value it matches, and those values are its curves.
- Cost: a line per page, by hand; `name` changes what an entry means (one cell, not a cell per value); a new energy needs a new line. "By beam2" doubles the list.

**C · A set written once and expanded** (`each = { b1 = ["18", "10", "9", "5"] }`, `curves = { energies = "{b1}x*" }`)
- Rejected. It makes N sets, not N pages of one set: N folders, N summaries, N leaderboards. The prompt asks for one set.

**Found.**
1. *Curve labels on such a page.* On `b1_18` each curve is an `energies` point, labelled `18x275`. The page already says 18, so the label wanted is 275. A derived axis's `label` gives that; option B cannot.
2. *Marginals.* A derived axis could be a marginal's quantity (`[ranking].by = "beam1"`), which is a real gain. But `energies` and `beam1` with `beam2` are one piece of information: counted together they make false strata. First round: derived axes are for paging and looks only, refused in `[ranking].by`. A later issue.
3. *The explicit form* (`[plot.sets.beam1_18]` as written today) needs no change under A or B.
4. `where` overlaps a one-valued `pages` filter. Today's behaviour stays; `where` is the form that does not name the cell.
5. I-41 retires `plot_points` in favour of sets. Derived axes should be designed with that in view: `totality`'s automatic choice of the curve axis may want them later.
6. A real study's config fails `heimdall check` on a set today (Notes). New set forms need their errors as clear as the old.

**Done when.** The prompt's four sets are one set of at most ten lines; `heimdall plot --plan` lists cells `b1_18`, `b1_10`, `b1_09`, `b1_05` (and the `b2_…` ones) with their curves; the pages drawn equal, file for file, the pages the four explicit sets draw today, except for their folder.

---

## 3b · One place for an option of every figure

**Asked.** `plot.figures.<figure>.<option>` for many figures, in one physical place. The inline form does it, but Heimdall rewrites a results `plot.toml` into a block per figure. Is a change worth it when the cost is scroll time?

**Holds today.** `[plot.figures] d01 = { objects = […], y_range = […] }` is read. The plot document's writer writes "as an errand file is written by hand" (V173), a table per figure.

**Options.**
1. **The writer keeps a short figure on one line** (recommended). A figure whose keys fit one line (say 100 columns) is written inline under `[plot.figures]`; a longer one gets its block. Only `plotdoc`'s writer changes. No new syntax, nothing to document but one sentence.
2. *A transposed table:* `[plot.per_figure.y_range]  d01 = [1e-3, 1e3]`, `d02 = [0, 1000]`. One place per option, as asked. But it is a second way to say one fact in one file: a precedence rule against the figure's own key, a second source for `--show-config`, more for `explain`, `migrate` and `--style-sync`'s diff.
3. *Globs:* `y_range_for = { "d0[1-4]-*" = [0, 1000] }`. A third inheritance layer between `[plot]` and a figure.

**Verdict.** Not worth 2 or 3. The stated pain is that the document is rewritten into blocks, and 1 removes exactly that for almost nothing. One limit to know: TOML 1.0, which Python's `tomllib` reads, keeps an inline table on one line, so a figure with many keys cannot be aggregated whatever is built.

**Done when.** A config with inline figures gives a plot document whose figures are still inline, and a document read and written back is unchanged.

---

## 3c · More paging and sets

Asked openly ("consider more advanced capabilities"). Ideas, ranked by what the docs suggest is missing. None designed here; each is fog until one is chosen.

| Idea | What it gives | Size |
|---|---|---|
| `pages` as a list (union of cells) | pages along two axes in one set; needed by 3a | small |
| `where` | hold a value without paging or naming | small |
| derived axes | 3a, and later marginals by a part of a quantity | medium |
| a set that `extends` another | a set written once, varied by a key or two | small |
| page order: `order = [...]` or by a quantity's value | pages in a chosen order in the index and reports | small |
| a curves keyword for "the rest" | name three curves, then all others in one look | small |
| pages zipped, not crossed | `pages = [["generator", "tune"]]`, as `vary` zips | medium |
| a page per group of objects | several objects on one page by rule, not a figure each | medium; overlaps `overlay` |
| a set's `split` by a quantity | at most N values of one axis a page, not N points | small |

**Recommended scope for a first round:** the list form of `pages`, `where`, and derived axes. The rest wait for a study that needs them.

---

## Decisions for the gate

| Id | Question | Recommended (yes accepts it) |
|---|---|---|
| Q3.1 | Derived axes in `[plot.axes]` (option A), with `where` and a list of `pages`? | Yes |
| Q3.2 | A derived axis is cut from the tag by a pattern, not from the value's components? | Yes: it works for any quantity, and a tag is what a document already keeps |
| Q3.3 | Derived axes are refused in `[ranking].by` for now? | Yes |
| Q3.4 | For option aggregation, only the writer changes (short figures stay inline)? | Yes |
| Q3.5 | Which of 3c's other ideas belong in this round? | None |

**Answered (2026-11-13).** **Q3.1: yes.** Derived axes in `[plot.axes]`, cut from a quantity's tags by a pattern, with `where` and a list of `pages`, as option A's example shows. **Q3.2 to Q3.5: as recommended.** The axis is cut by a pattern over the tag. A derived axis is refused in `[ranking].by` for now. For 3b, only the document's writer changes: a short figure stays on one line. No other paging idea is in the round.

**Assumptions.** `energies` is one quantity in the study meant, with tags of the form `<beam1>x<beam2>`. The explicit form is never refused. Statistics take derived cells as any cell.

**Order.** Q3.1 first; 3b is independent and a day's work. Overlaps: I-41, I-42 (figure classes as a table, `_pages` restructured: sets code moves under it), I-133.
