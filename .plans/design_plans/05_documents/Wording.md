# 05 · Wording spec

Q5.7 asks for the wording now, written from a real summary's text and the strings the code holds. The "Today" column is quoted from a real study's `summary.html` (2026-11-14). The proposed text replaces those strings **in their owners**, as listed in [Design](Design.md) P5. The record's test (V281) holds: nothing here is prose beside the record. It is the record's own wording.

Terms are defined at first use, in this order: point, page, curve, reference, metric, threshold, cost, category, loss, peer group, marginal.

## 1 · The front matter · closed 05b 5.2

| Today | Proposed |
|---|---|
| `9 point(s) in 3 page cell(s), on 12 object(s): 36 page(s) measured.` | `9 points, each a run of the generator with one choice of settings. They are drawn on 36 pages: 12 observables (objects) in each of 3 page groups (cells). Every page was measured.` |
| `Compared against <data> 2012: 36 of the 36 page(s) have data.` | `Each curve is compared with the reference, <reference>, on all 36 pages.` (When only some have data: `on 30 of the 36 pages; the other 6 have no data and are not scored.`) |
| Contents: `How these numbers were made` | `How the numbers are made` (the report's title too, Q5.4) |

## 2 · The reading key · closed 05b 5.3

| Today | Proposed |
|---|---|
| `↓ lower is better · ↑ higher is better · →1 closest to 1 is better · ○ a descriptor, not scored.` | `↓0 Lower the Better, and never below 0 · ↓ Lower the Better, with no floor · ↑ Higher the Better · →1 Target One: closest to 1 · →0 Target Zero: closest to 0, either side · ○ Descriptor: shown, never scored.` |
| `Leaderboard darker is costlier: palest within good, darkest at bad, or at the table's worst when that is beyond` | `Shading: the darker a cell, the higher its cost. The palest is a value inside its good threshold; the darkest is a value at its bad threshold, or the table's worst value if that is further.` |
| (no line) | `Where each choice below comes from: (default) Heimdall's own default · (registry) the metric's definition · (config) your [ranking] table · (table) worked out from these rows.` |

## 3 · Headers · closed 05b 5.4

| Today | Problem | Proposed | Defined where it is first used |
|---|---|---|---|
| `point loss ↓` | fine once loss is defined | `loss ↓0` | loss: §4 |
| `worst page` | worst by what | `worst page (highest loss)` | |
| `page loss ↓` | | `its loss ↓0` | |
| `× vs strata ↓` | "strata" is jargon, and "vs median" would be wrong: it is e to a trimmed mean of log differences, a geometric ratio (audit 5a) | `× vs peers ↓` | peers: §5 |
| `± SE` | | `± standard error` | |
| `vs best ↓` | against what, in which unit | `× vs best value ↓` | |
| `level ↓` | level of what | `typical loss ↓0` | |
| `n` | of what | `peer groups` | |
| `trimmed` | reads as a verb | `set aside each end` | |
| `vetoed` | fine once defined | keep | gates: §4 |
| `unmatched` | unmatched what | `groups with no peer` | |
| `≈ best` | a symbol for a test | `same as best (within 2 SE)` | |
| `confounded` | jargon | `cannot be separated from <quantity>` | |
| `<category>: each point's cost ↓` | | `<category>: each point's cost ↓0` | |

## 4 · How the numbers are made (the method record) · closed 05b 5.5

Each row is one choice of the record. **Bold** is the paragraph's lead. A formula is set on its own line in the PDF (`formula`), and in its plain form in the HTML. The category and page formulas were checked against the code (`stats/ranking.py:346-347`). The point's is `over_pages = "rms"` through `means.power_mean` (`means.py:76, 471`). The implementer checks each other formula against its code before writing it.

| Choice | Today | Proposed prose | Formula |
|---|---|---|---|
| cost | `each metric oriented (lower: T(m), higher: −T(m), one: \|log10 m\|; T is log10 on a log scale), hinged on its thresholds to z = max(0, (q − q(g)) / (q(b) − q(g))) and compressed to c = log₂(1 + z): 0 within good, 1 at bad, 2 at z = 3. The metric's own thresholds, so a loss does not depend on the other curves.` | **Cost of a metric.** Each metric has two thresholds fixed in advance, *good* and *bad* (listed under Metrics). First its value m is turned into q, a number that is larger when worse: m itself for Lower the Better, −m for Higher the Better, \|log₁₀ m\| for Target One, \|m\| for Target Zero (on a log-scale metric, log₁₀ m in place of m). A value at *good* or better costs 0; at *bad* it costs 1; past *bad* the cost keeps growing, but more slowly: three times the distance from *good* to *bad* costs 2. The thresholds are the metric's own, so a curve's cost does not depend on the other curves on its page. | z = max(0, (q − q_good) / (q_bad − q_good)) ; c = log₂(1 + z) |
| gates | `off (default). no gate is applied: a bad page is penalised through its cost` | **Gates: off.** No page is rejected outright; a bad page counts through its cost alone. (When on: a page past a metric's gate *vetoes* its point, which then ranks after every point with no vetoed page.) | |
| rule | `passing points by loss; then points with no scored page; then the vetoed, fewer failed pages first, then by loss (default). no loss can buy a failed page back` | **Order of the leaderboard.** Points are ranked by loss, lowest first. After them come points with no page that could be scored; then vetoed points, those with fewer rejected pages first. A low loss never lifts a vetoed point above one that is not. | |
| ties | `equal to 3 significant figures share a rank (1, 2, 2, 4), tied points by name (default).` | **Ties.** Losses equal to three significant figures share a rank (1, 2, 2, 4), and are listed by name. | |
| mean in a category | `rms (default). the root mean square of its metrics' costs, metric weights counting` | **Cost of a category.** The root mean square (rms) of its metrics' costs, each metric weighted as `[ranking].weights` says (1 by default). The rms lets one bad metric show rather than be averaged away. | C = √( Σ wᵢ cᵢ² / Σ wᵢ ) |
| mean over categories | `rms (default). the root mean square over the categories with a cost, each equal: four metrics of one category weigh as one` | **Loss of a page.** The rms of its categories' costs, each category counting once: a category of four metrics weighs as much as a category of one. | L_page = √( mean of C² over the categories ) |
| over_pages | `rms (default). the mean of a point's page losses, page weights counting` | **Loss of a point.** The rms of its pages' losses, each page weighted (1 by default). This is the number the leaderboard ranks. | L = √( Σ w_page L_page² / Σ w_page ) |
| values shown | `median over a point's pages (default). each default and shown metric's value beside the loss: it explains the loss and is not in it` | **Metric values.** Beside each point's loss, each metric's median over its pages. They explain the loss; they are not part of it. | |
| marginals: order | `the matched effect E (default). E: the trimmed mean of ℓ(p) − ℓ̄(its stratum), over the slice's points whose stratum holds another value; the level M, the trimmed mean of ℓ over the slice, is shown beside and orders a quantity with no matched stratum` | **Marginals: what one value of a quantity does.** Take one value, say pdf = NNPDF23lo. Each of its points has *peers*: the points equal to it in every other varied quantity (here, the same jet_dr), which differ only in pdf. A point's *relative loss* is how far its log loss is from its peer group's mean. `× vs peers` is e raised to the trimmed mean of those relative losses: 0.8 means this value's points lose about 20 % less than their peers. `typical loss` is the trimmed mean of the value's own losses, unmatched; it orders a quantity whose values have no peers. | ℓ(p) = ln(δ + L(p)) ; E = trimmed mean over p of [ ℓ(p) − mean of ℓ over p's peer group ] ; shown: e^E |
| δ | `0.01 (default). a point's log loss is ln(δ + L): a ratio of losses, finite at 0` | **Why a log.** Losses are compared as ratios, so the log of the loss is averaged. δ = 0.01 keeps the log finite for a loss of 0. | |
| trim | `0.2 (default). α: g = ⌊α n⌋ values off each end, at least one at n ≥ 3, none at n ≤ 2; the error is Tukey and McLaughlin's` | **Trimming.** Of the n peer groups, the ⌊0.2 n⌋ highest and as many lowest are set aside before the mean, so one odd group cannot move it. Below `trim_min` = 5 groups nothing is set aside (02). The standard error is the trimmed mean's (Tukey and McLaughlin). | g = ⌊α n⌋ if n ≥ trim_min, else 0 |
| against the best | `paired (default). each value against the best over the strata both hold, its differences trimmed; ≈ best within 2 SE; one test a value, not corrected for multiplicity` | **Against the best value.** Each value is compared with the best one, peer group by peer group, over the groups both have. "Same as best" means within 2 standard errors. Each value is one test; with many values some will pass by chance. | |
| vetoed | `out (default). a vetoed point is in no slice and no stratum's mean; each row counts its own` | **Vetoed points** are left out of every marginal, and each row counts how many of its own were. | |
| strata of `<q>` | `jet_dr (table). MSHT20lo_as130: n 3, g 1, vetoed 0, unmatched 0; …` | **Peer groups of pdf:** points equal in jet_dr. MSHT20lo_as130: 3 groups, 1 set aside each end, 0 vetoed, 0 with no peer; … | |

## 5 · The marginal's table · closed 05b 5.6

One line under its title, before the table: `Each value against its peers: the points equal to it in every other varied quantity. Below 1 is better.`

## 6 · Metric lines · closed 05b 5.7

The registry's sentences are already plain ("Is the curve statistically compatible with the reference…"). Two changes apply to every metric:
- `chi2_sigma ↓ (lower is better).` becomes `chi2_sigma: Lower the Better, no floor.`, with the name, the polarity and the floor shown as in §2.
- `Scored from 2.5 (cost 0) to 6 (cost 1), compressed beyond: log₂(1 + excess)` becomes `Costs 0 at 2.5 or less, 1 at 6, and grows more slowly beyond (see Cost of a metric).`

`pull_autocorr`'s note gains: `Negative values are pulls that alternate sign from bin to bin: a sign of a binning or correlation defect, scored as Target Zero.`
