---
id: decisions-statistics
summary: why the statistics and the ranking work as they do: what is measured, the summary, the loss, gates, marginals, the method record
---

# Decisions: statistics and ranking

The full account of the older ones is at tag `docs/pre-rebuild`, in `docs/07_Record.md`.

- **V160** Page statistics: Paint computes them on what it draws. Superseded by V547, V592.
- **V162** `statistics.csv` as bar graphs. Superseded by V593.
- **V168** Statistics as a command of their own, linked to each drawing.
- **V174** The summary is a document: a ranking and a table per statistic.
- **V175** The area ratio, the ratio's mean and its area about one.
- **V176** The standings: what is best on the most pages. Replaced by V251's scores.
- **V177** Head to head: a win rate (replaced by V251, no wins counted) that counts every place, since V176's points depended on a page's curve count.
- **V196** Statistics on A4: summary pages had been sized to content, up to 37.5 in wide.
- **V197** The summary reorganised: the top five, rows under their cells, notes once up front.
- **V198** Page cells against curves, per scored statistic.
- **V199** `summary.html`: the same document as one page.
- **V205** A bar far beyond the rest is cut; no value off its panel.
- **V251** Points are scored, not placed: costs by thresholds, RMS over purposes and pages. Replaces V176's places and V177's win rate. A statistic over pages is `[score].mean`, RMS by default. Superseded by V276–V279: a loss, compressed costs, categories.
- **V252** `[score]` is its own table beside `[stats]`: `[stats]` says what is measured, `[score]` how it is scored. A set's `score` lays over it. Superseded by V282: the table is `[ranking]`.
- **V253** The score engine takes rows and returns scores, importing numpy and the stats modules only, so the summary, report and CLI present what it returns. The chi-square tail is coded there to keep scipy out. Superseded by V281: the engine is `stats/ranking.py` and returns its method record.
- **V254** Thresholds come from draws of a true curve as noisy as its reference (`worst` 7 and 25, `tail` 2.5 and 6, `poisson` 3.5 and 9), to be tuned on real studies.
- **V255** Paint writes the `measured` bins inline in stats.json, 17 digits, for Python to compute from. The totals keep 10 digits, so Python's sums agree to 1e-9. Only Paint was rebuilt.
- **V256** `statistics.csv` is format 2 with a `statistics.json` sidecar; a csv without one reads as format 1. A `run` column only in tables of Runs together, and no new column for a merged curve's members.
- **V262** `heimdall u-res stats` is retired: `plot --stats-only` measures, `heimdall u-res rank` reads (once `heimdall score`). A figure's `weight` is read since V293. Superseded by V409: `heimdall u-res stats` is a command again, of the stats stage.
- **V276** A gate, when on, comes before the loss: no good page buys a failed one back. Opt-in since V286.
- **V277** Costs are compressed, c = log₂(1 + z): 0 and 1 stay at good and bad, and one wild metric cannot dominate a loss. Gave up: a cost proportional to the excess beyond bad.
- **V278** Nine curated metrics and the two integrity ones by default, a pair a category where the benchmarks earned it. `chi2_ndf` is not a default. Gave up: one metric a category.
- **V279** A marginal is ordered by its matched effect, a trimmed mean of ln loss against each stratum, with the level beside it: matching removes a stratum's difficulty, including the imbalance gates create. Gave up: the plain mean of a slice.
- **V280** The leaderboard is flat when every cell has the same objects against the same reference (judged by the `reference` label), else banded by cell. Gave up: always comparing within a cell.
- **V281** The engine returns a method record, and presenters render it rather than restate rules. A test holds the record complete. Gave up: hand-written notes beside each table.
- **V282** Old names are refused in a user's files, naming the new, and mapped on read in records. `migrate` rewrites configs and recipes only: rewriting a record changes its digest. Gave up: silently accepting old names.
- **V283** Long leaderboards: the PDF holds the first 25 and every vetoed point, and the HTML and `--json` hold all. Per-metric detail is opt-in, as ordinary sections. Gave up: a complete PDF table, a collapsing HTML element.
- **V284** Ties share a rank when their losses agree to three significant figures, ordered by name. Gave up: ranks that differ in the fourth digit.
- **V285** A command's flag over a key (`--by`, `--baseline`, `--trim`, `--head-to-head`, `--detail`) is a source `--<flag>` in the record, and a flag given to `plot` is kept in the sidecar with it. Gave up: flags that leave no trace.
- **V286** No gate by default: the integrity metrics are costs, so a point ranks by how bad it is, and `gates = true` brings the veto back. Gave up: a veto that hides how far apart two broken points are.
- **V287** `rank --json` writes a number that is not finite as null, a vetoed or lossless point's `rank` too (the terminal prints "–"), and says `loss` wherever it said `score`. Gave up: NaN in JSON, which most readers refuse.
- **V288** On a terminal that is not UTF-8, `rank` prints ASCII forms: the polarity glyphs' (`[v]`, `[^]`, `[=1]`, `[o]`) and its other signs' (`x`, `+/-`, `~`, `-`); any sign left is replaced, never an error. Gave up: a crash on a log file's encoding.
- **V289** `heimdall score` keeps a hidden parser of its old options, so any old line stops with the refusal, not an argparse error; `explain score` is refused with `explain ranking`. The default report's folder is `stats/01_Leaderboard`.
- **V290** `migrate` rewrites `heimdall score` in a comment only, since a string value can be hashed; a section's `stats` only under `[[report.section]]`, since `[errand].stats` names sets; and every form of `[score]` the refusal names.
- **V291** Edges: `peak_bin_ratio` is NaN when no compared bin has a yield; a Target One metric's thresholds are on \|log₁₀ m\|; an infinitely good value costs 0; α = 0 trims nothing.
- **V292** A set whose pages have no measured bins has no default metric with a number, so its summary is the facts page alone; naming `chi2_ndf` in `[ranking].metrics` ranks it.
- **V293** A figure's weight is recorded with the source `figure`, named by its page; when a glob of `[ranking].weights` also matched, the note says the figure's weight won. The Pages stage lists only weights other than 1, then "every other page" with its count.
- **V294** A marginal's best row is "best"; a value within 2 SE of it is the same as best. Its headline names the best, its ratio to the next and the peer groups; a quantity with no matched stratum is ordered by level and says so.
- **V295** The summary's front: the facts, the contents, the reading key, "How the numbers are made" (a report's title too), the notes. "Made by" sits under its table, outside the contents. The PDF's cut row says how many more points the HTML and `--json` hold.
- **V296** The leaderboard's rank is a column, so the label is the point's name; a vetoed row has an empty rank under a band "vetoed". "Metric values" follows it: each point's median of each metric over its pages, the record's choice "values shown".
- **V297** `--head-to-head` on `plot` and `report` reaches the summary through the command, and the sidecar keeps it with the source `--head-to-head`, so a later `rank` still says where it came from. `rank --detail` adds a "Metric values" table to the terminal; a crossed table has no terminal form.
- **V298** `yield_sign`'s thresholds are (0, 1): a page with a non-positive yield costs bad, every such page alike; its size is `log_yield_ratio`'s, clamped at 1 % of the reference.
- **V305** A fifth polarity, Target Zero (→0, `[=0]`), scored on \|value\|. `pull_autocorr` is Target Zero: an alternating pull costs as a correlated one. An older Run re-ranked uses it, so its loss may grow; its CSV does not change.
- **V306** A lower metric has a floor, 0 by default (`Metric.floor`), and is said by it: ↓0 `[v0]`, or ↓ `[v]` with no floor (a z). Each polarity has its own name (Higher the Better, Target One, …); a loss, a cost and a level keep ↓.
- **V307** One orientation: the summary's per-metric order and its best cell use `Metric.oriented`, as the cost does; a Target Zero metric's order reads "closest to 0 first". A gate compares the value, never its orientation.
- **V308** `[ranking].trim_min` (5): a marginal's trimmed means trim nothing below that many values, and its record says so. `trim_min = 0` is the rule before it, so a marginal of 3 or 4 strata changes for every Run, a re-ranked older one too.
- **V309** Under each marginal its key metrics: a row a value, a cell the median of its points' metric values, a plain level from the points' own values, no second ranking. In the summary, the report, `rank --detail` and `rank --json`.
- **V310** A point's values (`Point.values`, "Metric values") are each scored, default and shown metric's median over its pages: a metric scored off the defaults has its number there too.
- **V353** The stamp hashes what Paint measured (`stats.json`), not the YODAs or the page configs: style alone never measures again, and numbers that changed always do.
- **V354** `--stats-only` and `--restat` measure whatever the stamp says; `--restat` is a mode (`NOT_PREFERENCES`), never a preference. Under V409, `heimdall u-res stats --restat`; no `--stats-only`.
- **V355** `--restat` with `--no-stats` is refused, as `--stats-only` with `--no-stats` is. Under V411, `--restat` is refused when the job's stages have no `stats`.
- **V409** `heimdall u-res stats` is a command again, of the stats stage alone; a set's numbers are measured again only when its inputs changed or `--restat` says so (the old `plot --stats-only` measured every set every time).
- **V437** A point past bad in integrity leaves the marginals by default, counted as broken, and the headline and record say so. Gates stay opt-in: the leaderboard is right without them, and only the marginals' means needed protecting.
- **V438** A reversed thresholds pair is refused, not warned about: no study means a pair the wrong way round, and a warning scrolls past a cost that turns the ranking upside down.
- **V477** A metric has one source, `stats/`' registry from the measured bins; the engine's totals are measurements beside them (the two agreed within 1e-9). Gave up: ratios on a page with totals and no bins.

The later ones, of stat sets and views: [stat sets](stat-sets.md).
- **V599** The summary is a preset of the documents engine, results first, the method last; its findings are computed from the analyses' tables, never restated. Gave up: a summary laid out in code (`QUESTIONS`), its sentences written beside the numbers they read.
- **V602** The explorer re-weighs categories and observables over the recorded category costs by the chain's own means, held to Python by a parity test; a chain it cannot follow is shown as recorded. Gave up: a page re-running the chain from its metrics, and a page re-gating its points.
