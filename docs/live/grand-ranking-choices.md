---
id: live-grand-ranking-choices
summary: the Grand Ranking's smaller rules, chosen while building it: rank's JSON and terminal, migrate's reach, edge values, the summary's layout
affects: plots-statistics, reports
issue: I-151
---

**Now holds:** the rules below, beside [live-grand-ranking](grand-ranking.md), which owns the design. Each was chosen by the implementer and waits for the developer's yes (`.plans/Notes.md`).

**No longer holds:** `rank --json` failing on a number it has not, and `rank` failing on a terminal that is not UTF-8.

**Decisions:**
- **V287** `rank --json` writes every number that is not finite as null: a point with no scored page, a value with one stratum. It says `loss` wherever it said `score`, in a Run's row (`loss`, `best_loss`) and a marginal's `values[]` too. A vetoed point's and a lossless point's `rank` is null; the terminal prints "–" there. Gave up: NaN in JSON, which most readers refuse.
- **V288** On a terminal that is not UTF-8, `rank` prints ASCII forms: the polarity glyphs' (`[v]`, `[^]`, `[=1]`, `[o]`) and its other signs' (`x`, `+/-`, `~`, `-`); any sign left is replaced, never an error. Gave up: a crash on a log file's encoding.
- **V289** `heimdall score` keeps a hidden parser of its old options, so any old line stops with the refusal, not an argparse error; `explain score` is refused with `explain ranking`. The default report's folder is `stats/01_Leaderboard`.
- **V290** `migrate` rewrites `heimdall score` and `explain score` in a comment only: a string value can be hashed (a tool's `arguments`). A section's `stats` is rewritten under `[[report.section]]` only, since `[errand].stats` names sets. Every form of `[score]` the refusal names is rewritten: a header (quoted too), a dotted key, a set's own table.
- **V291** Edge values. `peak_bin_ratio` is NaN when no compared bin has a yield (an empty curve is `yield_sign`'s). A `one` metric's thresholds are on \|log₁₀ m\|, as the registry states them; an infinitely good value (q = −∞) costs 0. A trim of α = 0 trims nothing; any α > 0 trims at least one value of three or more when `trim_min = 0` (V308).
- **V292** A set whose pages have no measured bins has no default metric with a number, so its summary is the facts page alone; naming `chi2_ndf` in `[ranking].metrics` ranks it.
- **V293** A figure's weight is recorded with the source `figure`, named by its page; when a glob of `[ranking].weights` also matched, the note says the figure's weight won. The Pages stage lists only weights other than 1, then "every other page" with its count.
- **V294** A marginal's best row is "best" (`vs_best` 0, `same_as_best`); a value is indistinguishable at \|vs_best\| ≤ 2 SE. Its headline is "<quantity>: <best>, ×<ratio> against <next>, <n> peer groups", with the indistinguishable after; a quantity with no matched stratum is ordered by level and says so.
- **V295** The summary's front: the facts, the contents, the reading key, "How the numbers are made" (the title a report's method section has too), the notes. "Made by" is a line under its table, skipped by the contents and the web page's navigation. The PDF's cut row says how many more points the HTML and `rank --json` hold.
- **V296** The leaderboard's rank is a column, so the label is the point's name; a vetoed row has an empty rank under a band "vetoed". "Metric values" follows it: each point's median of each metric over its pages, the record's choice "values shown".
- **V297** `--head-to-head` on `plot` and `report` reaches the summary through the command, and the sidecar keeps it with the source `--head-to-head`, so a later `rank` still says where it came from. `rank --detail` adds a "Metric values" table to the terminal; a crossed table has no terminal form.
- **V298** `yield_sign`'s thresholds are (0, 1): a page with a non-positive yield costs bad, every such page alike; its size is `log_yield_ratio`'s, clamped at 1 % of the reference.
- **V305** A fifth polarity, Target Zero (`zero`, →0, `[=0]`): scored on |value|, its thresholds on |value| as given. `pull_autocorr` is Target Zero, thresholds unchanged (0.35, 0.8): a negative autocorrelation (pulls alternating sign bin to bin) costs as much as a positive one. A stored `statistics.csv` re-ranked by `rank` or a report uses this (V282), so an older Run whose pages had a negative `pull_autocorr` gets a larger loss than before and may move down; the values in the CSV do not change.
- **V306** A lower metric has a floor, 0 by default (`Metric.floor`), and is said by it: ↓0 `[v0]` "Lower the Better · floor 0", or ↓ `[v]` "Lower the Better · no floor" (`chi2_sigma`, a z). The names are the metric's own (`metrics.glyph`, `shown_name`, `phrase`): Higher the Better ↑, Target One →1, Target Zero →0, Descriptor ○. The reading key lists the six forms; a loss, a cost and a level keep ↓. The record's polarity line reads `<name>, <scale> scale`; the sidecar holds `phrase` and `polarity_name`.
- **V307** One orientation: the summary's per-metric order and its best cell use `Metric.oriented`, as the cost does; a Target Zero metric's order reads "closest to 0 first". A gate compares the value, never its orientation.
- **V308** `[ranking].trim_min` (a whole number, 5 by default): a marginal's trimmed means (its effect over strata, its level over points, its paired test over shared strata) trim nothing below that many values, and its "strata of" record says `not trimmed: <n> peer groups` (or `points`) `, fewer than trim_min = <m>`. `trim_min = 0` is the rule before it. Every marginal of 3 or 4 strata changes for every Run, a re-ranked older one too.
- **V309** Under each marginal, its **key metrics**: a row a value, a column a metric of the leaderboard's "Metric values" in that order, a cell the median over the value's points of each point's median over its pages (`ranking.key_metrics`, from the points' own values: no second ranking), shaded by cost as "Metric values" is. Its "Made by" is the record's: the metrics' lines and the Marginals stage's `key metrics` choice, "a plain level, not matched against peers as the marginal above is". It is in the summary's PDF and HTML and the report; `rank --detail` prints it under each marginal, and `rank --json` holds `key_metrics` (`{value: {metric: number|null}}`) and `key_metrics_made_by` in each marginal.
- **V310** A point's values (`Point.values`, "Metric values") are each scored, default and shown metric's median over its pages: a metric scored off the defaults has its number there too.

**Stable pages need:**
- [plots-statistics](../stable/guide/plots-statistics.md): V287, V288, V291–V298, V305–V310 where it describes `rank`, the summary and the metrics.
- [reports](../stable/guide/reports.md): V289's folder name; V297's `--head-to-head`.
- The decision notes V287–V298, V305–V310 into `stable/design/decisions/plots.md` with V276–V286.
