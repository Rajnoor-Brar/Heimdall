# 05 · Content of the stats and report documents

Source: `Prompt.md` item 5. Stage 1, expanded for a design plan. No code changed.
Read: `plots-statistics`, `reports`, `settings-report`, `settings-plot` (`[stats]`, `[ranking]`), `live-grand-ranking`, `live-grand-ranking-choices`, `decisions-plots`, `decisions-reports`, Issues (I-136, I-152, I-153, I-156, I-157). Code checked where cited.

**Two things first.**
- **No report or summary could be looked at in this session.** This machine has no Himinbjorg and no stack, so nothing was built or rendered. Every item below that needs eyes on a page (the rendering bugs, the spacing) is a procedure to run on the lab PC, not a finding.
- **The words are not settled yet.** I-152 (crystallise the Grand Ranking) holds sixteen glossary terms waiting, and I-136 is the developer's first read of the summary. A prose rewrite before either would be rewritten again. Order: I-136's read, then this item's wording, then I-152.

---

## Stats

### 5a · Prose, vocabulary, labels

**Holds today.** The summary's text has three owners in code, by decision V281 ("presenters render the engine's record; they do not restate rules"): each metric's `note` and `why` in the registry (`stats/metrics.py`), each choice's note in the method record (`stats/ranking.py`), and the front matter (`bars._front`, `_worked`). A test fails if a setting moves a number the record does not name. So a rewrite edits those strings and must not add prose beside them.

**Found.**
1. **"vs median" would be wrong.** The column `× vs strata` (`bars.py:727`, `rankcmd.py:240`) is e^E, where E is the trimmed mean of a point's ln loss less **the mean** of its stratum (`live-grand-ranking`, Marginals). It is a ratio to a mean of logs, a geometric mean, not to a median. Renaming it "vs median" would mislabel the number. Confirmed against the live doc; the formula itself was not re-derived from `ranking.marginals`.
2. *What it means in plain words.* Take the points that are the same in every other varied quantity (the same generator, the same energy, …) and differ only in this one. The column says how many times larger or smaller this value's loss is than that group's typical loss. 0.8 means 20 % lower than its like-for-like group.
3. *I-153:* "tag" names three things in messages. The same sweep of words should not be done twice.

**Labels to change** (proposed; each defined where first used):

| Today | Problem | Proposed |
|---|---|---|
| `× vs strata` | "strata" is jargon | `× vs peers`, with "peers: the points equal in every other varied quantity" |
| `vs best` | against what, in which unit | `× vs best value` |
| `level` | level of what | `typical loss` |
| `n` | of what | `peer groups` |
| `trimmed` | reads as a verb | `dropped each end` |
| `unmatched` | unmatched what | `groups with no peer` |
| `≈ best` | a symbol for a test | `same as best (within 2 SE)` |
| `vetoed` | fine, once defined | keep, defined at the gates |
| `confounded` | jargon | `cannot be separated from <quantity>` |
| polarity glyphs ↓ ↑ →1 ○ | see 5e | add →0, and say the bound |

To sweep in the round, from the code: every header of the leaderboard, the category sections, the baseline and the head to head, and every sentence of the reading key.

**Done when.** Every term is defined once, at first use, and the definition is the glossary's. No header needs the reading key to be understood. The record's test still passes.

### 5b · Maths in display blocks, more room

**Holds today.** `summary.pdf` is drawn by matplotlib on A4 pages (`plot/figures/paper.py`, its docstring), with text measured as matplotlib draws it and maths as mathtext. The report is LaTeX (`report.py:1821`, its preamble), and typesets the same statistics a third time (V216).

**Found.** *Mathtext cannot set a display equation properly:* no alignment, no multi-line forms, no equation spacing. Line spacing and "breathing room" in `paper.py` are constants of a hand-made layout engine. So 5b, 5d (a clickable contents) and the density levels all push against the same wall: the summary's renderer. Decision Q5.1.

**Options.**
- **A (recommended): the summary's PDF is typeset by LaTeX,** with the renderer the report already has (`plot/figures/typeset.py`). Display maths, spacing, a linked contents and density all come from the document class. `paper.py` goes: two renderers (HTML, LaTeX) in place of three. Cost: every drawing with statistics runs pdflatex (seconds), and the summary's PNGs come from `pdftoppm`. Sheets and reports need both programs already.
- B: keep matplotlib; set equations as images made by LaTeX once and cached; add spacing constants. Keeps three renderers and adds a fourth path.
- C: keep matplotlib and mathtext, and only add space. Does not give display maths.

### 5c · Marginals: a table of key metrics, and trimming

**Found.**
1. **The trim is already configurable:** `[ranking].trim` (default 0.2) and `heimdall rank --trim`. What is not: the rule under it. `means.py:212` drops at least one value from each end whenever there are three or more. With three peer groups that keeps one of three; with four, two. On a small sweep the "trimmed mean" is the median of very little. This is probably the real complaint. Decision Q5.2.
2. *A key-metrics table* has a model: the leaderboard's "Metric values" (V296), a row a point, each cell the median of a metric over the point's pages.

**Proposed.**
- A second table per quantity, under its marginal: a row a value, a column per default and shown metric, each cell the median over the value's points of the point's own median. Shaded by cost. It is a plain level, not matched, and says so in its "Made by".
- `[ranking].trim_min = 5`: below that many peer groups, nothing is trimmed, and the record says so.

### 5d · A clickable table of contents

**Holds today.** The summary's contents hold page numbers, filled in after layout (`paper.py:472-565`). A matplotlib PDF has no internal links. The report's PDF loads `hyperref` (`report.py:1839`), so its contents should link already: to confirm on a built report.

**Follows from Q5.1.** Under A it is free. Under B or C it needs link annotations written into the PDF after matplotlib, either by a library (a new dependency, against V1) or by hand.

### 5e · "Lower is better": toward zero, or toward −∞

**Holds today.** A metric's polarity is `lower`, `higher`, `one` or `descriptor` (`metrics.py:120`). For `lower` the oriented value is the value itself (`metrics.py:144-153`), and the cost is 0 at or under `good`. So "lower" means toward −∞.

**Found.** Confirmed by reading. Most `lower` metrics cannot be negative (they are absolute values or sums of squares), so the question does not arise. Two default metrics are signed:

| Metric | Range | Best value | Today a very negative value |
|---|---|---|---|
| `pull_autocorr` (`metrics.py:407`) | −1 to 1 | 0: "near 0 for scatter" (its own note) | costs 0, the best. Pulls that alternate bin by bin, a sign of a binning or correlation defect, score as perfect |
| `chi2_sigma` (`metrics.py:338`) | any | arguable | costs 0. A curve far too close to its data for its errors (errors overstated, or a curve tuned to the data) scores as perfect |

**Proposed.**
- A fifth polarity, `zero`: closest to 0, scored on the absolute value. Glyph `→0`.
- Each `lower` metric declares whether it is bounded at 0. The header then reads `↓0` (lower, cannot go below 0) or `↓` (lower without end), so the reader never has to ask.
- `pull_autocorr` becomes `zero`. `chi2_sigma`: Decision Q5.3.
- A registry test: every `lower` metric says which it is, and a signed one has a note saying what negative means.

This changes losses: a re-ranked older table reads with today's polarity (V282), so Runs with a negative `pull_autocorr` get a higher loss than before. Said in the round's record.

---

## Report

### 5f · "How points are made"

**Found.** No section of that name exists. The report has "How the numbers are made" (`report.METHOD_TITLE`, `report.py:1464`), "How points are ranked" (the method record's), and the Tools sections (what each tool was given: how a point was generated). Which is meant decides the work. Decision Q5.4.

### 5g · Rendering and formatting bugs

Not findable here. **Procedure for the round, on the lab PC:**
1. Build three reports into scratch: the fixture Run's, and the two the Grand Ranking benchmarked (B1, B4).
2. `pdftoppm -r 80` every page to PNG; read every page.
3. For each defect: the page, a crop before, the cause with its `file:line`, the fix, a crop after. One commit a defect, each with a test where the defect is in text (the `.tex`) and not only in pixels.
4. The same pass on `index.html` at a narrow and a wide window.

Classes to look for: overfull tables and text into the margin, a figure split from its caption, wrong column counts for odd panel numbers, a missing glyph in TeX Gyre Heros (→, ≈, ×, ±), underscores and `$` in names escaping, long point names in headers, an empty section left with its title, colour boxes behind text in `xcolor` tables.

### 5h · A missing figure falls back to mpl

**Holds today.** A section takes each page from the first backend that drew it (`root`, then `mpl`). What no backend drew, the report draws for itself with the source's own drawing code, into its cache.

**Found.** So "missing" can only mean: Paint failed on that page, or Paint is not there. The fallback is then: draw that page with mpl in the report's own drawing step.
1. *Heat maps are Paint's alone.* They stay missing, and the front page says so.
2. *Two looks in one report.* mpl keeps mkhtml's look. A panel drawn by fallback is marked on the front page and in `--list`, with why.
3. *Unknown: whether mpl can draw with no Paint at all.* The backends draw "with the ranges and voided bins Paint computed". If mpl needs Paint's ranges file, the fallback works only when Paint ran and failed late. To probe before designing.

---

## Both

### 5i · Density

**Asked.** Three to five levels, for stats and for report apart. A level sets the font size, the figure columns and the spacing.

**Holds today.** The report has `size` (9.5 pt, line 1.42×) and `columns` (2), each alone. The summary has no setting: its sizes are constants in `paper.py`, and its bar pages choose their own grid (`bars.grid`).

**Proposed.** `density`, one key in `[report]` and one for the summary. An explicit `size` or `columns` beside it wins.

| Level | Body | Figure columns | Line and gaps |
|---|---|---|---|
| `compact` | 8 pt | 3 | 1.25×, tight |
| `dense` | 9 pt | 3 | 1.35× |
| `normal` | 9.5 pt | 2 | 1.42× (today's) |
| `roomy` | 10.5 pt | 2 | 1.5× |
| `spacious` | 11.5 pt | 1 | 1.6×, wide |

The numbers are a first guess: to be tuned on a real report, by eye.

**Found.** *The summary has no table to put the key in.* `[stats]` says what is measured and `[ranking]` how it is ranked; neither is the document's look. A new `[summary]` table (density now; contents and section order later, which 1a's preset also needs). Decision Q5.5. Under Q5.1's option A the levels are one set of LaTeX lengths shared by both documents.

---

## Decisions for the gate

| Id | Question | Recommended (yes accepts it) |
|---|---|---|
| Q5.1 | The summary's PDF is typeset by LaTeX, as the report is, and `paper.py` goes? | Yes: it gives display maths, the linked contents and density at once |
| Q5.2 | The trimming wanted is a floor: nothing trimmed below five peer groups (`trim_min`)? | Yes |
| Q5.3 | `chi2_sigma` stays "lower without end": a curve too close to its data is not penalised, and its header says so? | Yes; `pull_autocorr` becomes closest to 0 |
| Q5.4 | "How points are made" is the section "How the numbers are made" with "How points are ranked"? | Yes; the other reading is the Tools sections |
| Q5.5 | The summary's look gets its own table, `[summary]`? | Yes |
| Q5.6 | `× vs strata` becomes `× vs peers`, not `vs median`? | Yes |
| Q5.7 | This item's wording waits for I-136's read and lands before I-152's crystallise? | Yes |

**Answered (2026-11-13).** **Q5.1: yes.** The summary's PDF is typeset by LaTeX with the report's renderer, and `paper.py` goes. So 5b (display maths), 5d (the linked contents) and 5i (density) are one piece of work, and item 6's profile should be taken with that in view: the summary's cost moves from matplotlib to pdflatex.

**Q5.2: as recommended.** `[ranking].trim_min = 5`: below five peer groups nothing is trimmed, and the record says so.

**Q5.3: changed.** The developer's names for a metric's polarity, used in every header and in the reading key:

| In the registry | Shown as | Means |
|---|---|---|
| `lower` | Lower the Better | toward −∞; the header adds "floor 0" for a metric that cannot be negative, "no floor" for one that can |
| `higher` | Higher the Better | toward +∞ |
| `one` | Target One | closest to 1 |
| `zero` (new) | Target Zero | closest to 0, scored on the absolute value |
| `descriptor` | Descriptor | shown, never scored |

`pull_autocorr` becomes Target Zero. `chi2_sigma` stays Lower the Better, no floor: a curve closer to its data than its errors allow is not penalised.

**Q5.4: as recommended.** "How points are made" is the method sections: "How the numbers are made" with "How points are ranked".

**Q5.5: changed.** The summary's look is under `[stats]`: `[stats.summary] density = "compact"`. The report's is `[report] density`.

**Q5.6: as recommended.** `× vs peers`, and "peer groups" for the count.

**Q5.7: changed.** The wording is proposed and specified now, in this design phase, on top of the live docs. That the Grand Ranking is not crystallised, and that I-136's read has not happened, are not reasons to wait; what they turn up is dealt with when it is built. The spec is its own file in this folder, written from the text of real summaries (the Runs copied on this machine) and the strings the code holds.

**Assumptions.** The record's test (V281) stays, so no rule is restated in prose. The report's contents already link. Density's numbers are tuned by eye in the round.

**Order.** Q5.1 decides 5b, 5d and 5i together, so it is first. 5e is alone and small. 5g needs the lab PC. 5a waits on Q5.7. Overlaps: I-136, I-152, I-153, I-156, I-157, I-44 (one HTML writer).
